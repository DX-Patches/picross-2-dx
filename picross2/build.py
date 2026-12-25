#!/usr/bin/env python3
"""Build Picross 2 DX (EN) from picross2-en.gb: Picross 2 (Japan) with Zed's translation (tools/translate.py).

Emits into project-data/picross2/build/:
  - picross2-dx.gbc  (512 KB MBC1+RAM+BAT, CGB-only)
  - picross2-dx.ips  (DX patch against picross2-en.gb so Zed's Picross2.ips is kept separate)
  - picross2-dx.bps  (DX patch against picross2-en.gb, round-trip verified)
The P2_ variables that change what it builds and where are in BUILDING.md.
"""

import hashlib
import os
import struct
import subprocess
import sys
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, 'tools', 'dx'))
sys.path.insert(0, os.path.join(ROOT, 'design'))

import pal as dxpal
from rombuild import fix_checksums, rle, db
import patchfmt
import sources as S
import lockout as lockout_mod
import palettes as P
import title as T
import portrait as PT
import figures as FG
import walk as WK
import signs as SG
import datasel as DS
import quick as Q

LIDS = 0x502C0  # the tile of Mario's half-shut lids on STAGE CLEAR!!, in the original ROM
FOOT = 0x759A0  # and of Wario's tapping foot in his How to Play
MOUTH = 0x48830  # and of Mario's open mouth in his How to Play

# the wording and spacing of the other DX notices
LOCKOUT_LINES = [
    "PICROSS II DX",
    "",
    "",
    "THIS GAME ONLY PLAYS",
    "",
    "ON A GAME BOY COLOR.",
]


def pal_wait(label):
    """A routine that waits until 8 palette bytes are safe to write: VBlank before its last line, or the start of an
    HBlank (the tail of one is too short for them all); at once with the LCD off."""
    return [
        f'{label}:',
        '    ldh a, [rLCDC]',
        '    add a',
        '    ret nc',
        '    ldh a, [rLY]',
        '    cp 144',
        '    ret nc',
        '.drawing:',
        '    ldh a, [rSTAT]',
        '    cpl',
        '    and 3',
        '    jr nz, .drawing',
        '.hblank:',
        '    ldh a, [rSTAT]',
        '    and 3',
        '    ret z',
        '    jr .hblank',
    ]


def pal_bytes(pal4):
    return struct.pack('<4H', *(dxpal.rgb555(((c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF)) for c in pal4))


BUILD  = os.environ.get('P2_BUILD_DIR', os.path.join(REPO, 'project-data', 'picross2', 'build'))
GEN    = os.path.join(BUILD, 'gen')

TITLE_OPTION = os.environ.get("P2_TITLE_BG", "parchment")
# The top of the screen holds `slots`; the split handler reloads palettes partway down (see
# title.schedule()). A swap takes two HBlanks, so its slot must be unused on the line between;
# a half reloads two colors in one HBlank. Entries need two lines between them.
TITLE_SPECS = {
    "unlocked": {
        # the painted title, with all 13 entries the lists have room for: a search over palettes and lines, scored by
        # title.py's own fit_lines and residual_sprites, found these
        "slots": ["bg,paper,royal,ink", "bg,red,paper,ink", "bg,brown,yellow,tan",
                  "skinshade,gtan,ink,skin", "bg,tan,skinshade,ink", "ink,skin,yellow,brown",
                  "skinshade,red,shadow,bg", "skin,skinshade,ink,bg"],
        "swaps": [(6, 97, "bg,purple,yellow,ink"), (2, 105, "skinshade,ink,yellow,purple"),
                  (5, 113, "skin,ink,tan,skinshade"), (4, 118, "tan,ink,gtan,white"),
                  (0, 126, "white,ink,bg,purple")],
        "halves": [(1, 62, "bg,red,white,ink"), (2, 81, "white,ink,yellow,tan"),
                  (5, 83, "ink,skin,skinshade,white"), (0, 86, "skinshade,white,royal,ink"),
                  (0, 89, "ink,skin,royal,ink"), (0, 110, "ink,skin,yellow,skinshade"),
                  (1, 116, "bg,gtan,white,ink"), (2, 122, "white,ink,yellow,purple")],
    },
    "locked": {
        # the unlocked title's palettes, so the logo and Mario share its tiles; slot 6 keeps the
        # sky and Wario's shadow and takes ink where his shadow's outline starts
        "slots": ["bg,paper,royal,ink", "bg,red,paper,ink", "bg,brown,yellow,tan",
                  "skinshade,gtan,ink,skin", "bg,tan,skinshade,ink", "ink,skin,yellow,brown",
                  "skinshade,red,shadow,bg", "skin,skinshade,ink,bg"],
        "swaps": [(2, 105, "skinshade,ink,yellow,purple"), (5, 113, "skin,ink,tan,skinshade"),
                  (4, 118, "tan,ink,gtan,white"), (0, 126, "white,ink,bg,purple")],
        "halves": [(1, 62, "bg,red,white,ink"), (2, 81, "white,ink,yellow,tan"),
                  (5, 83, "ink,skin,skinshade,white"), (0, 86, "skinshade,white,royal,ink"),
                  (0, 89, "ink,skin,royal,ink"), (6, 97, "ink,red,shadow,bg"),
                  (0, 110, "ink,skin,yellow,skinshade"), (1, 116, "bg,gtan,white,ink"),
                  (2, 122, "white,ink,yellow,purple")],
    },
}
TITLE_RESTORE = (0, 1, 2, 4, 5, 6, 7)  # slots a list changes; VBlank puts them back


def remap_pal_rgb(pal4, reg):
    """Apply DMG register shade remapping ((reg >> (2*i)) & 3) to a 4-color RGB tuple."""
    return tuple(pal4[(reg >> (2 * i)) & 3] for i in range(4))


def fade_rgb(rgb, step):
    """5 fade steps:
      0 = full color
      1 = 33% toward white
      2 = 67% toward white
      3 = pure white (#F8F8F8)
      4 = 55% darkened (dim/dark)
    """
    r = (rgb >> 16) & 0xFF
    g = (rgb >> 8) & 0xFF
    b = rgb & 0xFF
    if step == 0:
        return rgb
    elif step == 1:
        r = r + (0xF8 - r) // 3
        g = g + (0xF8 - g) // 3
        b = b + (0xF8 - b) // 3
    elif step == 2:
        r = r + ((0xF8 - r) * 2) // 3
        g = g + ((0xF8 - g) * 2) // 3
        b = b + ((0xF8 - b) * 2) // 3
    elif step == 3:
        return 0xF8F8F8
    elif step == 4:
        r = (r * 45) // 100
        g = (g * 45) // 100
        b = (b * 45) // 100

    return (r << 16) | (g << 8) | b


def fade_pal(pal4, step):
    """A palette's 8 bytes at a fade step."""
    return pal_bytes([fade_rgb(c, step) for c in pal4])


def unshade(pal4, reg):
    """The palette of tiles that hold its own indices, in the order that the engine's mapping by `reg` turns back."""
    shaded = [0] * 4
    for raw in range(4):
        shaded[(reg >> (2 * raw)) & 3] = pal4[raw]
    return tuple(shaded)


def set_obj(tid, slots):
    """OBJ palettes into a theme by their sprites' own values: {slot: (raw 1's color, raw 2's, raw 3's)}."""
    obj = list(P.THEMES[tid]['obj'])
    for slot, rgb in slots.items():
        reg = P.THEMES[tid]['regs'][1 if slot < 4 else 2]
        shaded = [rgb[0]] * 4
        for raw in range(1, 4):
            shaded[(reg >> (2 * raw)) & 3] = rgb[raw - 1]
        obj[slot] = tuple(shaded)
    P.THEMES[tid]['obj'] = obj


def build_theme_fade_block(theme):
    """Build 5 * 128 = 640 bytes of precomputed CGB BG+OBJ palettes for one theme."""
    bgp, obp0, obp1 = theme['regs']
    out = bytearray()
    for step in range(5):
        for p in theme['bg']:
            out += fade_pal(remap_pal_rgb(p, bgp), step)
        for idx, p in enumerate(theme['obj']):
            reg = obp0 if idx < 4 else obp1
            out += fade_pal(remap_pal_rgb(p, reg), step)

    assert len(out) == 640
    return bytes(out)


FIGURE_TILE = 0xB0  # the figures' sprites' tiles that fit in no gap of their block (VRAM bank 1, free on those screens)
MOUTH_PAL = 6
PORTRAIT_BG = (4, 1, 5, 6, 7)  # BG slot of each portrait palette; the helmet's (first) is BG4


def portrait_package():
    """Mario's portrait palettes into the Easy Picross (7) and How to Play (1) themes, and its
    cells' attributes for their maps (rows 0-4, map columns 1-6)."""
    pk = PT.build()
    for tid in (7, 1):
        bg = list(P.THEMES[tid]['bg'])
        bgp = P.THEMES[tid]['regs'][0]
        for i, pal in enumerate(pk['pals']):
            bg[PORTRAIT_BG[i]] = unshade(pal, bgp)
        P.THEMES[tid]['bg'] = bg
        # the eyelid sprites: skin, the face's dark-gray brown, ink; and the overlay sprites (OBJ 2-3)
        set_obj(tid, {5: [PT.C[n] for n in ('skin', 'brown', 'ink')],
                      **{slot: [PT.C[n] for n in names] for slot, names in PT.OVERLAYS.items()}})

    # How to Play's open mouth, with his chin around it
    set_obj(1, {MOUTH_PAL: (PT.C['skin'], P.THEMES[1]['obj'][0][2], PT.C['ink'])})
    attrs = {}
    for r in range(5):
        for c in range(6):
            attrs[r, c + 1] = 0x08 | PORTRAIT_BG[pk['cell_pal'][r, c]]
    return pk, attrs


# STAGE CLEAR!! (Mario's, Wario's) and Wario's How to Play show a big figure drawn in the
# background; each gets recolored bank-1 tiles and palettes in BG slots 2-7 of its theme. How to
# Play gets theme 23 (a copy of 17), the clears use 18's and 17's palettes under records 24/25.
FIGURE_THEMES = {'mario_clear': 18, 'wario_clear': 17, 'wario_howto': 23}
FIGURE_RECORDS = {23: ('wario_howto', 23), 24: ('mario_clear', 18), 25: ('wario_clear', 17)}
# Records that use another theme's palettes: Wario's Game Select (4: theme 2 holds both sides), 27 (theme 21's), DATA
# SELECT (26: theme 2's) and CONFIG (28: theme 18's). The last two copy their attributes to the $9C00 map (win_attr
# $FF): the game draws CONFIG with the time limit off as a second copy there and shows that map when the option is off
PAL_ALIAS = {4: 2, 26: 2, 27: 21, 28: 18}


# A figure screen's sprites take OBJ 5-6. The credits fill those of themes 17 and 18, so the clears' two palettes wait
# in How to Play's theme, from the slot given here, for WriteCharObj.
FIGURE_OBJ = 5
CLEAR_SLOT = {'mario_clear': 1, 'wario_clear': 3}
FIGURE_SLOT = {'mario_clear': (6,), 'wario_clear': (5,), 'wario_howto': (6, 5)}   # those the figure's sprites take
# tiles of the game's own sprites there in FIGURE_OBJ: Wario's tapping foot (STAGE CLEAR!!, How to Play), Mario's lids
FIGURE_TILES = (0x9C, 0xDA, 0xAC, 0xAD, 0xAE, 0xAF)


def figure_package():
    """Per figure: its cells' attributes, its tiles as one block (first address, bytes), its sprites as (map x, y, tile,
    attributes), and the tiles of those that found no gap in the block."""
    P.THEMES[23] = {k: (list(v) if isinstance(v, list) else v) for k, v in P.THEMES[17].items()}
    out, over = {}, {}
    for name, tid in FIGURE_THEMES.items():
        bgp = P.THEMES[tid]['regs'][0]
        bg = list(P.THEMES[tid]['bg'])
        scene = [bg[1][(bgp >> (2 * raw)) & 3] for raw in range(4)]
        pals, attrs, tiles, sprites, over[name] = FG.build(name, scene)
        for i, pal in enumerate(pals):
            bg[2 + i] = unshade(pal, bgp)
        P.THEMES[tid]['bg'] = bg
        tiles, first = dict(tiles), min(a for a, _ in tiles)
        block = b''.join(tiles.get(a, bytes(16)) for a in range(first, max(tiles) + 16, 16))
        gaps = [a for a in range(first, first + len(block), 16) if a not in tiles]
        block, anchors, extra = bytearray(block), [], []
        for r, c, data, pal in sprites:
            if gaps:
                a = gaps.pop(0)
                block[a - first:a - first + 16] = data
            else:
                a = 0x8000 + (FIGURE_TILE + len(extra)) * 16
                assert not first <= a < first + len(block), name
                extra.append(data)
            anchors.append((c * 8 + 8, r * 8 + 16, (a - 0x8000) // 16, 0x08 | FIGURE_SLOT[name][pal]))

        out[name] = (attrs, (first, bytes(block)), anchors, b''.join(extra))

    light, dark, black = (FG.C[n] for n in ('light', 'dark', 'black'))
    set_obj(23, {1: (light, dark, black), 2: over['mario_clear'][0], 3: over['wario_clear'][0],
                 6: over['wario_howto'][0], 5: over['wario_howto'][1]})

    # his thumb's sprites paint the paper around it
    P.THEMES[23]['obj'][0] = (P.THEMES[23]['bg'][1][0], *P.THEMES[23]['obj'][0][1:])
    return out


def title_package():
    pkg = T.build_package(T.load_snaps(), TITLE_OPTION, TITLE_SPECS)
    for tid, variant in ((0, 'locked'), (22, 'unlocked')):
        P.THEMES[tid]['regs'] = (0xE4, 0xE4, 0xE4)
        P.THEMES[tid]['bg'] = [tuple(p) for p in pkg['variants'][variant]['spec']['slots']]
        P.THEMES[tid]['obj'] = [tuple([c[0]] + list(c)) for c in pkg['obj']]
    return pkg


# M-cycles a swap's interrupt takes, interrupt to reti (a color pair, or a whole palette over two lines), and what DX
# adds to the game's split at line 47 that arms them, as measured in PyBoy. In mGBA the fade steps after START match
# the original's frames while a frame repays 393-408 rounds (locked) or 400-415 (unlocked); trims aim at 400, 408
SWAP_COST = {1: 245, 2: 363}
SPLIT_COST = 152
REPAY_TRIM = {'locked': -19, 'unlocked': -15}


def title_swap_tables(pkg):
    """Per variant (locked, unlocked) and fade step: the split handler's list (count, then LYC =
    line - 1, BCPS, 8 bytes per entry; BCPS bit 6 = 4 bytes only)."""
    n = max(len(v['spec']['swaps']) + len(v['spec']['halves']) for v in pkg['variants'].values())
    lists = bytearray()
    repay = {}
    for name in ('locked', 'unlocked'):
        spec = pkg['variants'][name]['spec']
        cur = {slot: list(spec['slots'][slot]) for slot in range(8)}
        entries = []
        events = [(line, slot, new, False) for slot, line, new in spec['swaps']]
        events += [(line, slot, new, True) for slot, line, new in spec['halves']]
        for line, slot, new, half in sorted(events):
            assert not entries or line >= entries[-1][0] + entries[-1][3] + 1, f"line {line} too close"
            # the frame before the fade after START, the game holds the interrupts over about lines
            # 64 to 76; an entry there may come late, and the next one's line must still be ahead
            assert not entries or not 58 <= entries[-1][0] <= 78 or line >= 80, f"line {line} after a late one"
            if half:
                diff = [i for i in range(4) if cur[slot][i] != new[i]]
                h = diff[0] // 2
                assert all(i // 2 == h for i in diff), f"slot {slot} line {line}: not one half"
                entries.append((line, 0xC0 | slot * 8 + h * 4, new[h * 2:h * 2 + 2], 1))
            else:
                entries.append((line, 0x80 | slot * 8, new, 2))
            cur[slot] = list(new)

        # VBlank puts the swapped slots back from the theme's fade table (RestoreTopPalFar)
        assert all(slot in TITLE_RESTORE for _, slot, _, _ in events)
        # a frame's swaps and split, in rounds of the game's delay loop (10 M-cycles), for the
        # split to take off the loop's count (TitleSplitEngine)
        repay[name] = round((SPLIT_COST + sum(SWAP_COST[p] for *_, p in entries)) / 10) - REPAY_TRIM[name]
        for step in range(5):
            lists.append(len(entries))
            for line, bcps, cols, _ in entries:
                cols = tuple(fade_rgb(c, step) for c in cols)
                lists += bytes((line - 1, bcps)) + pal_bytes(cols + (0,) * (4 - len(cols)))
            lists += bytes(10 * (n - len(entries)))

    return bytes(lists), n, repay


def quick_data(desks, wario):
    """Quick Picross (src/quick.asm): the sprites over Wario's portrait and both players' sprite palettes, and the
    tiles of those and of the figures at the desk."""
    with open(os.path.join(GEN, 'quick_data.inc'), 'w') as fp:
        fp.write('WarioSprites:\n' + db(bytes(b for i, (x, y, slot) in enumerate(wario['sprites'])
                                             for b in (y + 16, x + 16, Q.FACE_TILE + i, 0x08 | slot))) + '\n')
        for tid, name in ((20, 'W'), (19, 'M')):
            table = Q.sprite_table(desks[tid])
            put_off = Q.PUT_OFF['wario' if name == 'W' else 'mario']
            layers = {t: 0x08 | slot | (Q.PUT_OFF_BIT if t in put_off else 0)
                      for t, (slot, _) in desks[tid]['layers'].items()}
            page = [layers.get(Q.DESK_FIRST + i, 0) for i in range(32)] + [table[t] for t in range(Q.TILES)]
            fp.write(f'SprQuick{name}:\n{db(bytes(page))}\n    ASSERT @ - SprQuick{name} == SPR_QUICK_SIZE\n')

    qd = ['INCLUDE "common.inc"']
    for name, at, bank, (_, _, tiles) in zip(('Rest', 'Timeup', 'Clear'), ('$7F00', '$7A40', '$7F50'),
                                             ('DX_MWALK_BANK', 'DX_FACE_BANK', 'DX_FACE2_BANK'), wario['faces']):
        qd += [
            f'SECTION "face tiles {name}", ROMX[{at}], BANK[{bank}]',
            f'FaceTiles{name}::', db(tiles),
        ]
    qd += [
        '    ASSERT @ <= $8000',
        'SECTION "wario bottom", ROMX[$7F00], BANK[DX_DESK_BANK]',
        'WarioBottom::', db(wario['bottom']),
        'SECTION "desk tiles", ROMX[$7C00], BANK[DX_DESK_BANK]',
    ]
    for tid, side in ((19, 'mario'), (20, 'wario')):
        qd.append(f'DeskTiles{side[0].upper()}::')
        layers = {t: tile for t, (_, tile) in desks[tid]['layers'].items()}
        collar, = {face[2][Q.COLLAR * 16:][:16] for face in wario['faces']}     # (the same in all three)
        moved = Q.moved_tiles(side, collar)
        assert not layers.keys() & moved.keys()
        tiles = {t: tile for t, (_, tile) in desks[tid]['tiles'].items()}
        if side == 'wario':
            behind = Q.hammer_behind()
            assert not tiles.keys() & behind.keys()
            tiles.update(behind)

        for tiles in (tiles, {**layers, **moved}):
            for row in (0x30, 0x40):
                qd.append(db(b''.join(tiles.get(row + i, bytes(16)) for i in Q.DESK_TILES[side])))

    qd.append('    ASSERT @ <= $8000')
    with open(os.path.join(GEN, 'lady_lists.inc'), 'w') as fp:
        fp.write('LadyLists:\n' + db(lady_lists()) + '\n')

    lady = Q.lady()
    rest, tablet, arms = (b''.join(t) for t in lady['tiles'])
    qd += [
        'SECTION "lady tiles", ROMX[$7040], BANK[DX_LADY_BANK]',
        'LadyTiles0::', db(rest),
        'LadyTiles1::', db(tablet[32:]),
        '    ASSERT @ <= $7200',
        'SECTION "lady tiles, arms folded", ROMX[$7D60], BANK[DX_LADY_BANK]',
        'LadyTiles2::', db(arms[32:]),
        '    ASSERT @ <= $7E00',
        'SECTION "lady places", ROMX[$7FDC], BANK[DX_QUICK_BANK]',
        'LadyPlaces::', db(b''.join(lady['places'])),
        '    ASSERT @ <= $8000',
        'SECTION "hammer behind", ROMX[$7BF0], BANK[DX_QUICK_BANK]',
        'HammerBehind::', db(bytes(b for t in range(0x58, 0x5E) for b in Q.HAMMER_BEHIND.get(t, (0, 0)))),
    ]

    poses = desks[20]['cells']      # (there's no pose 2)
    still = poses[0][:len(Q.WARIO_STILL)]
    qd += [
        'SECTION "wario cells", ROMX[$6CA0], BANK[DX_LADY_BANK]',
        'WarioCells::', db(b''.join(still)),
    ]
    for pose in sorted(poses):
        if pose == 4:
            qd += ['    ASSERT @ <= $6E00', 'SECTION "wario cells, a mistake", ROMX[$71A0], BANK[DX_LADY_BANK]']
        qd += ['WarioPose2::'] * (pose == 0) + [f'WarioPose{pose}::', db(b''.join(poses[pose][len(still):]))]
    qd.append('    ASSERT @ <= $7200')

    rom = S.translated()
    assert not any(rom[Q.LADY_NONE:][:16 * 10])
    # the padding after eight of the game's maps
    for bank, addr in ((0x10, 0x6C34), (0x10, 0x7034), (0x10, 0x7C34), (0x13, 0x5634),
                       (0x17, 0x7A34), (0x1C, 0x6234), (0x1C, 0x6634), (0x1C, 0x7234)):
        assert len(set(rom[bank * 0x4000 + addr % 0x4000:][:0x400 - 0x234])) == 1

    with open(os.path.join(GEN, 'quick_tiles.asm'), 'w') as fp:
        fp.write('\n'.join(qd) + '\n')


def desk_cells(tid, colors):
    """BG 3 did what BG 0 does on both sides' Quick Picross, so it's free for the map cells behind a figure (colors by
    raw value)."""
    bgp = P.THEMES[tid]['regs'][0]
    bg = list(P.THEMES[tid]['bg'])
    assert bg[Q.LADY_BG] == bg[0]
    bg[Q.LADY_BG] = unshade(colors, bgp)
    P.THEMES[tid]['bg'] = bg


def lady_last():
    """The last line any of her colors change after."""
    return max(Q.LADY_Y + down + changes[-1][0] for (down, *_), changes in zip(Q.LADY_POSES, Q.LADY_CHANGES))


def lady_lists():
    """For each fade step (but the white one) and pose, as src/quick.asm LadyPaint reads them: three times the line a
    change comes after and two of OBJ 1's colors, BG 3's third color for the last change, the ones that go back at the
    top, and where the second change's go."""
    assert (Q.LADY_BG, Q.LADY_OBJ, Q.LADY_CELL.index(Q.LADY_LOW[0])) == (3, 1, 2)
    out = bytearray()
    for step in (0, 1, 2, 4):       # (3 is white)
        cols = lambda *names: pal_bytes([fade_rgb(Q.LADY_C[n], step) for n in names]
                                        + [0] * (4 - len(names)))[:2 * len(names)]
        for (down, *_), changes in zip(Q.LADY_POSES, Q.LADY_CHANGES):
            assert changes[0][1] == changes[2][1] == 0
            for last, _, one, two in changes:
                out += bytes([Q.LADY_Y + down + last]) + cols(one, two)
            out += cols(Q.LADY_LOW[1]) + cols(*Q.LADY_PALS[Q.LADY_OBJ]) + cols(Q.LADY_LOW[0])
            out.append(0x80 | (Q.LADY_OBJ * 8 + 2 + 2 * changes[1][1]))
    return bytes(out)


def lady_palettes():
    """Room for the lady at Mario's desk (quick.py): OBJ 1 is free once the red pile and the darker lanes' digits share
    OBJ 4. On Wario's side those two trade places, as the code treats both alike."""
    desk_cells(19, [Q.LADY_C[n] for n in Q.LADY_CELL])
    raws = lambda tid, slot: [P.THEMES[tid]['obj'][slot][(P.THEMES[tid]['regs'][1 if slot < 4 else 2] >> (2 * raw)) & 3]
                              for raw in (1, 2, 3)]
    for tid, side in ((19, 'mario'), (20, 'wario')):
        dark, red = raws(tid, 1), raws(tid, 4)
        assert dark[2] == red[2], tid
        set_obj(tid, {4: (dark[0], red[1], red[2]),
                      1: [Q.LADY_C[n] for n in Q.LADY_PALS[Q.LADY_OBJ]]} if side == 'mario'
                else {4: dark, 1: red})


def step_pals(pals):
    """db lines: each background palette at the five fade steps."""
    return [db(fade_pal(remap_pal_rgb(p, 0xE1), step)) for p in pals for step in range(5)]


def write_pal(reg, wait):
    """Code: 8 bytes from HL into the background palette at BCPS `reg` (hex), after the routine `wait`."""
    return [
        '    call ' + wait,
        '    ld a, $' + reg,
        '    ldh [rBCPS], a',
        '    REPT 8',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
    ]


# Easy, Mario's and Wario's puzzles: the pause menu's arrow takes OBJ 6 (ColorOAM knows it by its slot)
ARROW_THEMES = (7, 8, 9)
ARROW_PAL = 6


def write_gen_files():
    os.makedirs(GEN, exist_ok=True)
    # the EXIT signs, the tablets' top faces, the comic page and the sphinx chamber (signs.py):
    # into the stage themes before their tables are written
    en_rom = S.translated()
    sign_rooms = SG.solve(en_rom)
    SG.apply_themes(sign_rooms)

    pkg = title_package()
    portrait, portrait_attrs = portrait_package()
    P.quick_theme(19)
    P.quick_theme(20)

    # Wario's Quick Picross portrait has the five portrait slots to itself
    quick_wario = Q.wario()
    bg = list(P.THEMES[20]['bg'])
    bgp = P.THEMES[20]['regs'][0]
    for i, pal in enumerate(quick_wario['pals']):
        bg[PORTRAIT_BG[i]] = unshade(pal, bgp)

    P.THEMES[20]['bg'] = bg

    for tid in (2, 3):
        # Game Select's sprites ignore the figures' OBJ 2-3 (6-7)
        obj = list(P.THEMES[tid]['obj'])
        obj[2] = obj[3] = obj[1]
        obj[6] = obj[7] = obj[5]
        P.THEMES[tid]['obj'] = obj

    figures = figure_package()

    # Wario's walking sprites: recolored tiles in VRAM bank 1 and OBJ 1-7 on his map (theme 6;
    # his rooms get them from WriteCharObj), pixel values indexing the palettes directly
    walk_tiles, walk_layers, walk_table, walk_ovl, walk_rgb = WK.build_wario()
    set_obj(6, dict(enumerate(walk_rgb, 1)))

    # Wario in his staff credits (theme 17, screens $1E-$22): OBJ 1-3 and 5-7 (4 is STAGE CLEAR!!'s), and Mario in his
    # (theme 18, screens $19-$1D): the same slots, each his helmet and clothes or his face (MARIO_OBJ's colors for raw
    # 1, 2, 3)
    cred = WK.build_cred()
    mario_rgb = {g: (p[0], p[1], p[3]) for g, p in (("h", P.MARIO_OBJ[0]), ("f", P.MARIO_OBJ[1]))}
    mario_slots = {s: mario_rgb[g] for s, g in cred['groups'].items()}
    mario_slots[cred['star']] = (*mario_slots[cred['star']][:2], P.THEMES[18]['obj'][0][0])
    set_obj(17, cred['rgb'])
    set_obj(18, mario_slots)

    # Quick Picross's figures at the desk, and Mario's lids over his portrait there
    desks = {tid: Q.desk(side) for tid, side in ((19, 'mario'), (20, 'wario'))}
    for tid, desk in desks.items():
        set_obj(tid, desk['pals'])
    set_obj(19, {Q.LID_PAL: [PT.C[n] for n in ('skin', 'brown', 'ink')]})
    lady_palettes()
    assert Q.WARIO_BG == Q.LADY_BG
    desk_cells(20, [Q.DESK_C[n] for n in Q.WARIO_CELL])

    # the study room globe's sprites (palettes.build_globe)
    set_obj(10, {P.GLOBE_PAL: P.GLOBE_OBJ})

    # the menus' arrow (the pause menu, "With Hint?") draws the box's fill around it in its raw 2, so there raw 2 is
    # the box's color (BG0's), not the hammer's red
    for tid in ARROW_THEMES:
        obj = list(P.THEMES[tid]['obj'])
        o = obj[0]
        assert obj[4] == o, tid
        obj[ARROW_PAL] = (o[0], o[1], P.THEMES[tid]['bg'][0][2], o[3])
        P.THEMES[tid]['obj'] = obj

    lists, nswaps, repay = title_swap_tables(pkg)
    with open(os.path.join(GEN, 'banks.inc'), 'w') as fp:
        fp.write(f"DEF NUM_THEMES EQU {len(P.THEMES)}\n")
        fp.write(f"DEF TITLE_SWAP_LIST EQU {1 + 10 * nswaps}\n")
        fp.write(f"DEF TITLE_REPAY_LOCKED EQU {repay['locked']}\n")
        fp.write(f"DEF TITLE_REPAY_UNLOCKED EQU {repay['unlocked']}\n")
        fp.write(f"DEF OVERLAY_FIRST EQU {T.OVERLAY_FIRST}\n")
        fp.write("DEF TITLE_OAM EQU $C000 + 4 * OVERLAY_FIRST\n")
        fp.write("DEF OVERLAY_BYTES EQU 4 * (40 - OVERLAY_FIRST)\n")
        fp.write(f"DEF ARROW_PAL EQU {ARROW_PAL}\n"
                 f"DEF FIGURE_TILE EQU ${FIGURE_TILE:02X}\n")
        ovl = portrait['overlays']
        n = len(ovl['tiles']) // 16
        fp.write(f"DEF OVL_TILE EQU ${PT.OVL_TILE:02X}\n"
                 f"DEF OVL_SPLIT EQU {ovl['split']}\n")
        fp.write(f"DEF OVL_TILES_A EQU {min(n, 32)}\n"
                 f"DEF OVL_TILES_B EQU {max(0, n - 32)}\n")
        fp.write(f"DEF WARIO_SPRITES EQU {len(Q.SPRITES)}\n"
                 f"DEF WARIO_NOSE EQU {Q.SPRITES_NOSE}\n"
                 f"DEF WARIO_COLLAR EQU {Q.SPRITES_COLLAR}\n")
        assert Q.COLLAR == Q.SPRITES_NOSE + Q.SPRITES_COLLAR - 1
        fp.write(f"DEF COLLAR_Y EQU {Q.SPRITES[Q.COLLAR][1] + 16 + Q.COLLAR_DOWN}\n"
                 f"DEF COLLAR_TILE EQU {Q.COLLAR_AT + Q.LAYER}\n"
                 f"DEF HAMMER_TILE EQU {Q.HAMMER_TILE}\n"
                 f"DEF HAMMER_LOW EQU {Q.HAMMER_AT + Q.LAYER}\n"
                 f"DEF CHISEL_TILE EQU {Q.CHISEL_TILE}\n"
                 f"DEF HAMMER_DOWN EQU {Q.HAMMER_DOWN}\n"
                 f"DEF FIST_TILE EQU {Q.FIST_TILE}\n"
                 f"DEF FIST_ROW EQU {Q.FIST_ROW}\n"
                 f"DEF THROW_TILE EQU {Q.THROW_TILE}\n")
        fp.write(f"DEF LADY_TILE EQU {Q.LADY_TILE}\n"
                 f"DEF LADY_NONE EQU {Q.LADY_NONE % 0x4000 + 0x4000}\n"
                 f"DEF LADY_TOP EQU {Q.LADY_Y + 16}\n"
                 f"DEF LADY_LAST EQU {lady_last()}\n"
                 f"DEF WARIO_POSE EQU {Q.WARIO_POSE}\n"
                 f"DEF WARIO_POSES EQU {max(desks[20]['cells']) + 1}\n"
                 f"DEF WARIO_ARM_ATTR EQU {Q.OBP1 | 0x08 | desks[20]['tiles'][Q.WARIO_POSE + 1][0]}\n"
                 f"DEF CORNER_TILE EQU {Q.CORNER_TILE}\n"
                 f"DEF CORNER_COPY EQU {Q.CORNER_AT + Q.LAYER}\n"
                 f"DEF CORNER_ATTR EQU {Q.OBP1 | 0x08 | Q.RED_PAL['wario']}\n"
                 f"DEF LADY_FIRST EQU {Q.LADY_FIRST[0]}\n"
                 f"DEF LADY_FIRST2 EQU {Q.LADY_FIRST[1]}\n")
        fp.write(f"DEF LANE_ATTR EQU {Q.LANE_ATTR}\n"
                 f"DEF LID_ATTR EQU {Q.LID_ATTR}\n")
        for side in ('mario', 'wario'):
            fp.write(f"DEF DESK_ROW_{side[0].upper()} EQU {len(Q.DESK_TILES[side])}\n")

    with open(os.path.join(GEN, 'lockout_data.inc'), 'w') as fp:
        fp.write(lockout_mod.data(LOCKOUT_LINES))

    lockout_inc = os.path.join(REPO, 'tools', 'dx', 'lockout.inc')
    with open(os.path.join(GEN, 'lockout_wrap.asm'), 'w') as fp:
        fp.write('INCLUDE "common.inc"\n')
        fp.write('SECTION "dx lockout", ROMX[$64D0], BANK[DX_LOCKOUT_BANK]\n')
        fp.write('EXPORT Lockout\n')
        fp.write(f'INCLUDE "{lockout_inc}"\n')

    # the palette bank: the upload and every theme's five fade steps, 640 bytes a theme
    pal_asm = [
        'INCLUDE "common.inc"',
        'SECTION "pal blaster", ROMX[$4000], BANK[DX_PAL_BANK]',
        '; Hardware-safe unrolled 128-byte CGB palette upload (waits STAT bit 1 == 0 per 8B palette).',
        '; In: HL = ptr to 128B (64B BG + 64B OBJ) in DX_PAL_BANK.',
        'WritePal128Fast::',
        '    ; early in VBlank (lines 144-149) palette RAM is free for all 128 bytes: no waits',
        '    ldh a, [rLY]',
        '    sub 144',
        '    cp 6',
        '    jp nc, .careful',
        '    ld a, $80',
        '    ldh [rBCPS], a',
        '    ldh [rOCPS], a',
        '    ld c, LOW(rBCPD)',
        '    REPT 64',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
        '    ld c, LOW(rOCPD)',
        '    REPT 8',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
        '    ldh a, [hCharObj]           ; (Wario in a stage room has OBJ 1-7 of his own: WriteCharObj)',
        '    cp 2',
        '    ret z',
        '    REPT 56',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
        '    ret',
        '.careful:',
        '    ld a, $80',
        '    ldh [rBCPS], a',
        '    ld c, LOW(rBCPD)',
        '    call .pals',
        '    ld a, $80',
        '    ldh [rOCPS], a',
        '    ld c, LOW(rOCPD)',
        '.pals:',
        '    ld b, 8',
        '.pal:',
        '    ldh a, [rSTAT]',
        '    and 2',
        '    jr nz, .pal',
        '    REPT 8',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
        '    dec b',
        '    jr nz, .pal',
        '    ret',
        *pal_wait('PalWait'),
        '    ASSERT @ <= $416E',
        '',
        'SECTION "pal tables", ROMX[$4200], BANK[DX_PAL_BANK]',
    ]
    for tid in range(len(P.THEMES)):
        blk = build_theme_fade_block(P.THEMES[tid])
        pal_asm.append(f'PalTheme_{tid}::')
        pal_asm.append(db(blk))

    # what hCharObj puts over a theme's sprite palettes: 1 walking Mario's OBJ 1-3 (under OBP0 $D1), 2 walking Wario's
    # OBJ 1-7 (his tiles hold the palettes' own indices), 64 on the clears' two from theme 23 (CLEAR_SLOT)
    pal_asm += [
        '',
        'SECTION "char obj", ROMX[$7E00], BANK[DX_PAL_BANK]',
        'WriteCharObj::',
        '    ld a, [wDxStep]',
        '    ld e, a',
        '    ld d, 0',
        '    ldh a, [hCharObj]',
        '    dec a',
        '    jr nz, .wario',
        '    ld hl, CharObjMario',
        '    ld b, 3',
        '    jr .step',
        '.clear:',
        '    ld a, e                     ; 128 bytes a step',
        '    rrca',
        '    ld d, a',
        '    and $80',
        '    ld e, a',
        '    res 7, d',
        '    ldh a, [hCharObj]           ; (the first slot, from a step\'s start)',
        '    add e',
        '    ld e, a',
        '    ld hl, PalTheme_23',
        '    add hl, de',
        '    ld b, 2',
        f'    ld a, {0x80 | 8 * FIGURE_OBJ}',
        '    ldh [rOCPS], a',
        '    jr .pal',
        '.wario:',
        '    dec a',
        '    jr nz, .clear',
        '    ld hl, CharObjWario',
        '    ld b, 7',
        '.step:',
        '    ld c, b',
        '.mul:',
        '    REPT 8',
        '        add hl, de',
        '    ENDR',
        '    dec c',
        '    jr nz, .mul',
        '    ld a, $88',
        '    ldh [rOCPS], a',
        '.pal:',
        '    call PalWait',
        '    REPT 8',
        '        ld a, [hl+]',
        '        ldh [rOCPD], a',
        '    ENDR',
        '    dec b',
        '    jr nz, .pal',
        '    ret',
        'CharObjMario:',
    ]
    for step in range(5):
        for p in P.MARIO_OBJ:
            pal_asm.append(db(fade_pal(remap_pal_rgb(p, 0xD1), step)))
    pal_asm.append('CharObjWario:')
    for step in range(5):
        for p in walk_rgb:
            pal_asm.append(db(fade_pal((p[0], *p), step)))
    pal_asm.append('    ASSERT @ <= $8000')
    # Wario's rooms 1-7: their own BG0 (the stage LUT's scene) over the theme's
    pal_asm += [
        '',
        'SECTION "room pals", ROMX[$7800], BANK[DX_ROOM_BANK]',
        'WriteRoomPals::',
        '    ldh a, [hCharObj]',
        '    cp 2',
        '    ret nz',
        '    ld a, [wDxTheme]',
        '    cp 14',
        '    jr z, .room',
        '    cp 15',
        '    ret nz',
        '.room:',
        '    ld a, [wRoom]',
        '    cp 7',
        '    ret nc',
        '    ld e, a',
        '    add a',
        '    add a',
        '    add e',
        '    ld e, a',
        '    ld a, [wDxStep]',
        '    add e',
        '    ld l, a',
        '    ld h, 0',
        '    add hl, hl',
        '    add hl, hl',
        '    add hl, hl',
        '    ld de, RoomPals',
        '    add hl, de',
        '    ld c, LOW(rBCPD)',
        '    call RoomPalWait',
        '    ld a, $80',
        '    ldh [rBCPS], a',
        '    REPT 8',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
        '    ret',
        *pal_wait('RoomPalWait'),
        'RoomPals:',
    ]
    pal_asm += step_pals([pal for _, pal in P.WARIO_ROOMS])

    # DATA SELECT's faces: BG 2-5, the digits (OBJ 0) with the boxes' own black, and the faces' sprites (OBJ 1-2). Its
    # fades only go to white, whose step (3) needs nothing of its own
    black = P.THEMES[2]['bg'][1][3]
    face_bg, face_obj = DS.palettes(black)
    pal_asm += [
        'WriteDataSel::',
        '    ld a, [wDxStep]',
        '    cp 3',
        '    ret nc',
        '    ld e, a                     ; 56 bytes a step',
        '    swap a',
        '    rrca',
        '    ld d, a',
        '    ld a, e',
        '    swap a',
        '    add a',
        '    add a',
        '    sub d',
        '    ld e, a',
        '    ld d, 0',
        '    ld hl, DataSelPals',
        '    add hl, de',
        '    ld a, $90',
        '    ldh [rBCPS], a',
        '    ld bc, (4 << 8) | LOW(rBCPD)',
        '    call .pals',
        '    ld a, $80',
        '    ldh [rOCPS], a',
        '    ld bc, (3 << 8) | LOW(rOCPD)',
        '.pals:',
        '    call RoomPalWait',
        '    REPT 8',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
        '    dec b',
        '    jr nz, .pals',
        '    ret',
        'DataSelPals:',
    ]
    digits = remap_pal_rgb((*P.THEMES[2]['obj'][0][:3], black), P.THEMES[2]['regs'][1])
    for step in range(3):
        for pal in (*face_bg, digits, *face_obj):
            pal_asm.append(db(fade_pal(pal, step)))
    pal_asm.append('    ASSERT @ <= $7A80')

    # the EXIT sign's BG5 in Wario's rooms 1-5 and 7 (theme 15; SLOT in signs.py), each its own
    wario_signs = [sign_rooms[('wario', i)]['pal'] for i in (0, 1, 2, 3, 4, 6)]
    pal_asm += (
        [
            '',
            'SECTION "sign pals", ROMX[$7EA0], BANK[DX_SIGN_BANK]',
            'WriteSignPals::',
            '    ldh a, [hCharObj]',
            '    cp 2',
            '    ret nz',
            '    ld a, [wDxTheme]',
            '    cp 15',
            '    ret nz',
            '    ld a, [wRoom]',
            '    cp 7',
            '    ret nc',
            '    cp 6',
            '    jr c, .room',
            '    dec a',
            '.room:',
            '    ld e, a',
            '    add a',
            '    add a',
            '    add e',
            '    ld e, a',
            '    ld a, [wDxStep]',
            '    add e',
            '    ld l, a',
            '    ld h, 0',
            '    add hl, hl',
            '    add hl, hl',
            '    add hl, hl',
            '    ld de, SignPals',
            '    add hl, de',
            '    ld c, LOW(rBCPD)',
        ]
        + write_pal('A8', 'SignPalWait')
        + ['    ret', *pal_wait('SignPalWait'), 'SignPals:']
    )
    pal_asm += step_pals(wario_signs)
    pal_asm.append('    ASSERT @ <= $8000')
    # theme 16: Wario's beach (room 8) its own BG5 for the sign; Mario's sphinx chamber its picture
    # in gold (BG1) and the picture's top face light gold (BG7)
    pal_asm += (
        [
            '',
            'SECTION "chamber pals", ROMX[$7EE0], BANK[DX_CHAMBER_BANK]',
            'WriteChamberPals::',
            '    ld a, [wDxTheme]',
            '    cp 16',
            '    ret nz',
            '    ld a, [wDxStep]',
            '    add a',
            '    add a',
            '    add a',
            '    ld l, a',
            '    ld h, 0',
            '    ld c, LOW(rBCPD)',
            '    ldh a, [hCharObj]',
            '    cp 2',
            '    jr z, .beach',
            '    dec a',
            '    ret nz',
            '    ld a, [$CDC5]',
            '    cp 12',
            '    ret nz',
            '    push hl',
            '    ld de, ChamberPals',
            '    add hl, de',
        ]
        + write_pal('88', 'ChamberPalWait')
        + [
            '    pop hl',
            '    ld de, ChamberPals + 40',
            '    add hl, de',
        ]
        + write_pal('B8', 'ChamberPalWait')
        + [
            '    ret',
            '.beach:',
            '    ld a, [wRoom]',
            '    cp 7',
            '    ret nz',
            '    ld de, BeachPals',
            '    add hl, de',
        ]
        + write_pal('A8', 'ChamberPalWait')
        + ['    ret', *pal_wait('ChamberPalWait'), 'ChamberPals:']
        + step_pals(SG.chamber_pals())
        + ['BeachPals:']
        + step_pals([sign_rooms[('wario', 7)]['pal']])
        + ['    ASSERT @ <= $8000']
    )

    # the redrawn signs (signs.py), and three of the game's sprite tiles: Mario's lids and Wario's foot let the picture
    # through where it has the color they lack (two pixels of white, three of purple), and Mario's tongue is all red
    lids = en_rom[LIDS:LIDS + 16]
    assert lids == bytes.fromhex('00636394f7f737351715030300000000')
    foot = en_rom[FOOT:FOOT + 16]
    assert foot == bytes.fromhex('ff01fe1bf61ff21ff11ff11ffa0fff07')
    mouth = en_rom[MOUTH:MOUTH + 16]
    assert mouth == bytes.fromhex('fcfcbcfc84ccc47cfe3afc0400000000')
    patches = SG.patches(en_rom, sign_rooms) + [
        (LIDS, lids[:6] + b'\x35' + lids[7:8] + b'\x15' + lids[9:]),
        (FOOT, foot[:3] + b'\x1a' + foot[4:5] + b'\x1e' + foot[6:7] + b'\x1e' + foot[8:]),
        (MOUTH, mouth[:5] + b'\xfc' + mouth[6:]),
    ]
    for a, data in patches:
        bank, addr = a // 0x4000, 0x4000 + a % 0x4000
        pal_asm += [
            '',
            f'SECTION "sign tile {bank:02X}:{addr:04X}", ROMX[${addr:04X}], BANK[${bank:02X}]',
            db(data),
        ]
    with open(os.path.join(GEN, 'pal_bank.asm'), 'w') as fp:
        fp.write('\n'.join(pal_asm) + '\n')

    easy_room_tiles, globe_sprites, globe_anchors = P.build_globe()

    attr_maps = {
        'howto':          P.build_howto_attr_map(),
        'gamesel':        P.build_gamesel_both_attr_map('mario'),
        'gamesel_wario':  P.build_gamesel_both_attr_map('wario'),
        'datasel':        P.build_datasel_attr_map(),
        'overworld':      P.build_overworld_attr_map(),
        'gameplay':       P.build_gameplay_attr_map(),
        **{f'gameplay_{s:02X}': g for s, g in P.build_gameplay_30x30_attr_maps().items()},
        'quick':          P.build_quick_attr_map(),
        'savemsg':        P._grid(0),
        'quick_w':        P.build_quick_attr_map(),
        'ending':         P.build_ending_attr_map(),
        'intro':          P.build_intro_attr_map(),
    }

    # the portrait's cells read their recolored tiles from VRAM bank 1 (see portrait.asm); How to
    # Play shows other tiles in its top-right corner and frame, in the helmet palette unmapped
    for (r, c), a in portrait_attrs.items():
        attr_maps['gameplay'][r][c] = a
        attr_maps['quick'][r][c] = a
        attr_maps['quick_w'][r][c] = a
    for (r, c), i in quick_wario['cell_pal'].items():
        attr_maps['quick_w'][r][c + 1] = 0x08 | PORTRAIT_BG[i]
    for (r, c), i in portrait['howto']['cell_pal'].items():
        attr_maps['howto'][r][c + 1] = 0x08 | PORTRAIT_BG[i]
    for r, c in ((0, 6), (1, 6), (0, 0), (1, 0), (2, 0), (3, 0), (4, 0)):
        attr_maps['howto'][r][c] = PORTRAIT_BG[0]

    # Quick Picross: BG 3 is the lady's or Wario's, in the cells behind them (from VRAM bank 1), and BG 0 has its colors
    wario_cells = [(Q.WARIO_ROW + r, Q.WARIO_COL + c) for r, c in Q.WARIO_CELLS]
    for name, cells in (('quick', Q.LADY_CELLS), ('quick_w', wario_cells)):
        attr_maps[name] = [[0 if a == Q.LADY_BG else a for a in row] for row in attr_maps[name]]
        for r, c in cells:
            attr_maps[name][r][c] = 0x08 | Q.LADY_BG

    # Quick Picross's portrait box has a backdrop tile ($AE) at its top-right corner, not $83
    attr_maps['quick'][0][6] = attr_maps['quick_w'][0][6] = PORTRAIT_BG[0]
    DS.attrs(attr_maps['datasel'])
    for name, (attrs, *_) in figures.items():
        g = P.build_textbox_attr_map()
        for (r, c), a in attrs.items():
            g[r][c] = a
        attr_maps[name] = g

    theme_cfg = {
        0:  ('SprTitle',   None,        None,                  None),
        1:  ('SprPuzzle',  None,        'Attr_howto',          None),
        2:  ('SprGameSel', None,        'Attr_gamesel',        None),
        3:  ('SprGameSel', None,        'Attr_gamesel',        None),
        4:  ('SprGameSel', None,        'Attr_gamesel_wario',  None),
        5:  ('SprTitle',   None,        'Attr_overworld',      None),
        6:  ('SprTitle',   None,        'Attr_overworld',      None),
        7:  ('SprPuzzle',  None,        'Attr_gameplay',       None),
        8:  ('SprPuzzle',  None,        'Attr_gameplay_08',    None),
        9:  ('SprPuzzle',  None,        'Attr_gameplay_08',    None),
        10: ('SprTitle',   'LutEasyRm', None,                  'EasyRoomTiles'),
        11: ('SprTitle',   'wRoomLut',  None,                  None),
        12: ('SprTitle',   'wRoomLut',  None,                  None),
        13: ('SprTitle',   'wRoomLut',  None,                  None),
        14: ('SprTitle',   'wRoomLut',  None,                  None),
        15: ('SprTitle',   'wRoomLut',  None,                  None),
        16: ('SprTitle',   'wRoomLut',  None,                  None),
        17: ('SprEnding',  None,        'Attr_ending',         None),
        18: ('SprEnding',  None,        'Attr_ending',         None),
        19: ('SprGameSel', None,        'Attr_quick',          None),
        20: ('SprGameSel', None,        'Attr_quick_w',        None),
        21: ('SprPuzzle',  None,        'Attr_intro',          None),
        22: ('SprTitle',   None,        None,                  None),
    }

    for tid, (name, _) in FIGURE_RECORDS.items():
        theme_cfg[tid] = ('SprPuzzle', None, f'Attr_{name}', f'Tiles_{name}')
    theme_cfg[26] = ('SprGameSel', None, 'Attr_datasel', 'Tiles_datasel')
    # the pause menu's "game saved" message ($13): the intro's colors without its banded rows
    theme_cfg[27] = ('SprPuzzle', None, 'Attr_savemsg', None)
    theme_cfg[28] = ('SprEnding', None, 'Attr_ending', None)
    records = sorted(set(range(len(P.THEMES))) | set(FIGURE_RECORDS) | set(PAL_ALIAS))
    assert records == list(range(len(records)))

    sd = ['; Auto-generated by picross2/build.py', 'ThemeTable:']
    for tid in records:
        sd.append(f'    dw ThemeRec_{tid}')
    sd.append('')

    for tid in records:
        spr, lut, attr, tiles = theme_cfg[tid]
        pal_tid = FIGURE_RECORDS[tid][1] if tid in FIGURE_RECORDS else PAL_ALIAS.get(tid, tid)
        win_attr = 0xFF if tid in (26, 28) else P.THEMES[pal_tid]['win_attr']
        sd.append(f'ThemeRec_{tid}:')
        sd.append(f'    dw PalTheme_{pal_tid}')
        sd.append(f'    db HIGH({spr})')
        sd.append(f'    db {"HIGH(" + lut + ")" if lut else "0"}')
        sd.append(f'    db {win_attr}')
        sd.append(f'    dw {tiles if tiles else "0"}')
        sd.append(f'    dw {attr if attr else "0"}')

    for name, grid in attr_maps.items():
        flat = bytes(cell for row in grid for cell in row)
        assert len(flat) == 32 * 18
        enc = rle(flat)
        sd.append(f'\nAttr_{name}:')
        sd.append(db(enc))

    sd.append('\nAttrGameplay:  ; 30x30 puzzles, screens $08-$0B')
    sd.append('    dw Attr_gameplay_08, Attr_gameplay_09, Attr_gameplay_0A, Attr_gameplay_0B')

    # the figures' tiles live in bank 3 as one block each (the gaps between the figure's own hold its sprites');
    # a count of $FF tells ApplyScreen to copy such a block: bank, source, destination, length
    for name, (_, (first, block), _, _) in figures.items():
        sd.append(f'\nTiles_{name}:')
        sd.append(f'    db $FF, BANK(Figure_{name})')
        sd.append(f'    dw Figure_{name}, ${first:04x}, {len(block)}')
    faces, face_sprites, face_anchors = DS.build(en_rom)
    sd.append('\nTiles_datasel:')
    sd.append('    db $FF, BANK(DataSelFaces)')
    sd.append(f'    dw DataSelFaces, $9200, {len(faces)}')

    # the figures' and the faces' own sprites, by record from 23 (WalkSetup .figure): the list, hCharObj, the tiles that
    # go to FIGURE_TILE on (bank, address, how many), and the lists
    assert DS.SPRITE_TILE == FIGURE_TILE
    extras = {name: extra for name, (*_, extra) in figures.items()}
    char_obj = {name: 64 + 8 * slot for name, slot in CLEAR_SLOT.items()}
    sd.append('\nFigureSprites:')
    for tid in sorted(FIGURE_RECORDS):
        name = FIGURE_RECORDS[tid][0]
        n = len(extras[name]) // 16
        sd.append(f'    dw Anchors_{name}\n    db {char_obj.get(name, 0)}')
        sd.append(f'    db BANK(Sprites_{name})\n    dw Sprites_{name}\n    db {n}' if n else '    ds 4')

    sd.append(f'    dw Anchors_datasel\n    db DATASEL_OBJ, BANK(DataSelSprites)\n    dw DataSelSprites\n'
              f'    db {len(face_sprites) // 16}')
    for name, anchors in [(name, a) for name, (_, _, a, _) in figures.items()] + [('datasel', face_anchors)]:
        sd.append(f'Anchors_{name}:\n' + db(bytes([len(anchors)] + [b for a in anchors for b in a])))

    # Game Select's columns 0-7, rows 0-17, in Mario's then Wario's layout (see GsSides)
    with open(os.path.join(GEN, 'gamesel_cols.inc'), 'w') as fp:
        for name in ('gamesel', 'gamesel_wario'):
            fp.write(db(bytes(attr_maps[name][r][c] for r in range(18) for c in range(8))) + '\n')

    sd.append('\nEasyRoomTiles:')
    sd.append(f'    db {len(easy_room_tiles)}')
    for addr, raw16 in easy_room_tiles:
        sd.append(f'    dw ${addr:04x}')
        sd.append(db(raw16))

    # Page-aligned 256B OAM tables & Tile-ID LUTs at $7B00..$7FFF in Bank $14 (the stage rooms' LUT
    # is built in WRAM, rooms.asm)
    sd.append('\nSECTION "dx aligned tables", ROMX[$7B00], BANK[DX_ENGINE_BANK]')
    sd.append('SprEnding:')
    sd.append(db(P.build_ending_spr_table()))
    sd.append('SprPuzzle:')
    sd.append(db(P.build_puzzle_spr_table()))
    sd.append('SprGameSel:')
    sd.append(db(P.build_gamesel_spr_table()))
    sd.append('LutEasyRm:')
    sd.append(db(P.build_easy_room_lut()))
    sd.append('SprTitle:')
    sd.append(db(T.sprite_table()))

    # (bank $14 is full: the title's swap lists, 1310 bytes, sit after Wario's room palettes)
    sd.append('\nSECTION "title swap lists", ROMX[$7A80], BANK[DX_ROOM_BANK]')
    sd.append('TitleSwapLists:')
    sd.append(db(lists))
    sd.append('    ASSERT @ <= $8000')

    sd.append('\nSECTION "figure tiles", ROMX[$7700], BANK[DX_PICTURE_BANK]')
    for name, (_, (_, block), _, _) in figures.items():
        sd.append(f'Figure_{name}:')
        sd.append(db(block))

    sd.append('\nSECTION "mario clear sprites", ROMX[$7EF0], BANK[$01]')
    sd.append('Sprites_mario_clear:\n' + db(extras['mario_clear']) + '\n    ASSERT @ <= $8000')

    sd.append('\nSECTION "wario clear sprites", ROMX[$7F60], BANK[DX_WALK_BANK]')
    sd.append('Sprites_wario_clear:\n' + db(extras['wario_clear']) + '\n    ASSERT @ <= $8000')

    sd.append('\nSECTION "data select faces", ROMX[$7F10], BANK[DX_TITLE_MAP_BANK]')
    sd.append('DataSelFaces:\n' + db(faces) + '\nDataSelSprites:\n' + db(face_sprites) + '\n    ASSERT @ <= $8000')

    # two-layer sprites (layers.asm, bank $13): Wario's walking screens take SprTitle with his
    # tiles from VRAM bank 1, and the attributes of the tiles' second layers (tile + $84); his
    # recolored tiles go in bank $08's free end
    ld = ['INCLUDE "common.inc"', 'SECTION "layer tables", ROMX[$7900], BANK[DX_LAYER_BANK]']
    spr = bytearray(T.sprite_table())
    for tile, v in walk_table.items():
        spr[tile] = v
    assert not any(spr[t] & 0x08 for t in range(WK.LAYER, 0x100))
    ld += ['SprWalkW::', db(bytes(spr))]

    ovl = bytearray(256)
    mario_tiles, mario_layers, mario_table, mario_ovl = WK.build_mario()

    # each screen's own entries, and every sprite tile the screen shows (sprite censuses): screen bars, map markers, the
    # treasure chambers' cursor round the big puzzle's pieces ($50-$58 as it blinks, Mario's and Wario's alike)
    markers = {0x2F, 0x4E, 0x60, 0x6A, 0x6E} | set(range(0x50, 0x59))
    figure = set(range(0x2F)) | set(range(WK.WAVE, WK.WAVE + WK.WAVE_TILES))
    owners = [(WK.WALK_OVL, walk_ovl, figure | markers), (WK.MARIO_OVL, mario_ovl, figure | markers)]
    for add, entries, _ in owners:
        for tile, v in entries.items():
            assert not ovl[(tile + add) & 0xFF]
            ovl[(tile + add) & 0xFF] = v
    for add, entries, shown in owners:
        assert not any(ovl[(t + add) & 0xFF] for t in shown if t not in entries), "a sprite finds another's layer"
    ld += ['OvlAttr::', db(bytes(ovl))]
    # the figure screens' own sprites, and DATA SELECT's: OBP1 makes these entries OBJ 4 | this
    spr = bytearray(P.build_gamesel_spr_table())
    for tile in FIGURE_TILES:
        spr[tile] = FIGURE_OBJ & 3
    ld += [
        '',
        'SECTION "layer table figures", ROMX[$7B00], BANK[DX_LAYER_BANK]',
        'SprFigure::', db(bytes(spr)),
    ]
    quick_data(desks, quick_wario)

    # the brothers' staff credits: their tiles from VRAM bank 1, the scenes' objects in OBJ 0 as SprEnding. No sprite
    # there is past $7F, so the upper half holds the second and third layers' attributes, at the layer's own tile.
    spr = bytearray(P.build_ending_spr_table())
    assert all(t in cred['table'] for t in range(0x50, 0x80) if spr[t]), "a credits tile without colors"
    for tile, v in cred['table'].items():
        spr[tile] = v
    assert not any(spr[0x80:])
    for tile, v in cred['overlay'].items():
        assert tile >= 0x80 and not spr[tile]
        spr[tile] = v

    # (the objects: Mario's mummy, Wario's chaser, stars and signs)
    objects = set(range(0x06)) | set(range(0x0A, 0x0F)) | set(range(0x10, 0x16)) | set(range(0x1A, 0x1F)) | \
        {0x5D, 0x5E, 0x6E, 0x7F}
    assert not any(spr[t] or spr[t + WK.LAYER] for t in objects), "a credits object with a brother's colors"
    ld += [
        '',
        'SECTION "layer table credits", ROMX[$7D00], BANK[DX_LAYER_BANK]',
        'SprCredW::', db(bytes(spr)),
    ]
    ld += [
        '',
        'SECTION "credits tiles", ROMX[$7800], BANK[DX_CRED_BANK]',
        'CredTilesW::', db(WK.tile_block(cred['wario'], 0x50, 0x30)),
        'CredLayersW::', db(WK.tile_block(cred['wario'], 0xD0, 0x30)),
        '    ASSERT @ <= $8000',
    ]
    ld += [
        '',
        'SECTION "mario credits tiles", ROMX[$7C00], BANK[DX_MCRED_BANK]',
        'CredTilesM::', db(WK.tile_block(cred['mario'], 0x50, 0x30)),
        'SurpriseTiles::', db(b''.join(WK.tile_block(cred['mario'], t, 4) for t in (0x06, 0x16, 0x86, 0x96))),
        '    ASSERT @ <= $8000',
    ]
    ld += [
        '',
        'SECTION "mario credits layers", ROMX[$7D00], BANK[DX_MCRED2_BANK]',
        'CredLayersM::', db(WK.tile_block(cred['mario'], 0xD0, 0x30)),
        '    ASSERT @ <= $8000',
    ]

    # (Wario's third layers: two tiles from $AB, six from $B4. Mario's are blank)
    third = [t + WK.CRED_LAYERS[1] for t in cred['table'] if cred['overlay'].get(t + WK.LAYER, 0) & WK.CRED_MORE]
    assert set(third) <= {0xAB, 0xAC, *range(0xB4, 0xBA)}, third
    assert not any(any(cred['mario'].get(t, b'')) for t in third)

    # Wario's END card: its letters in black alone, and the wall's tile that stands there before them
    wall, letters = WK.end_card()
    ld += [
        '',
        'SECTION "credits extras", ROMX[$7F00], BANK[DX_MWALK2_BANK]',
        'CredThirdW::', db(WK.tile_block(cred['wario'], 0xAB, 2) + WK.tile_block(cred['wario'], 0xB4, 6)),
        'EndLetters::', db(letters),
        'EndWall::', db(wall),
        'EndAttrs::', db(bytes(0x09 if c in WK.END_COLUMNS else 0x01 for c in range(16))),
        'GlobeTiles::', db(globe_sprites),
        '    ASSERT @ <= $8000',
    ]

    # Mario's walking screens (his map, rooms and the study room): SprTitle with his tiles from VRAM
    # bank 1
    spr = bytearray(T.sprite_table())
    for tile, v in mario_table.items():
        spr[tile] = v
    ld += [
        '',
        'SECTION "layer table mario", ROMX[$7E00], BANK[DX_LAYER_BANK]',
        'SprTitleL::', db(bytes(spr)),
        'Anchors::', db(bytes([len(globe_anchors)] + [b for a in globe_anchors for b in a])),
        '    ASSERT @ <= $8000',
    ]
    walk, wave = slice(0, 0x300), slice(WK.WAVE * 16, (WK.WAVE + WK.WAVE_TILES) * 16)
    wave_layers = slice(wave.start + 16, wave.stop)     # (the wave's first tile has no second layer)
    assert WK.WAVE not in walk_ovl and WK.WAVE not in mario_ovl
    ld += [
        '',
        'SECTION "walk tiles", ROMX[$7960], BANK[DX_WALK_BANK]',
        'WalkTilesW::', db(walk_tiles[walk]),
        'WalkLayersW::', db(walk_layers[walk]),
        '    ASSERT @ <= $8000',
    ]
    ld += [
        '',
        'SECTION "mario walk tiles", ROMX[$7C00], BANK[DX_MWALK_BANK]',
        'WalkTilesM::', db(mario_tiles[walk]),
        '    ASSERT @ <= $8000',
    ]
    ld += [
        '',
        'SECTION "mario walk layers", ROMX[$7C00], BANK[DX_MWALK2_BANK]',
        'WalkLayersM::', db(mario_layers[walk]),
        '    ASSERT @ <= $8000',
    ]
    ld += [
        '',
        'SECTION "wave tiles", ROMX[$7E80], BANK[DX_WAVE_BANK]',
        'WaveTilesW::', db(walk_tiles[wave]),
        'WaveLayersW::', db(walk_layers[wave_layers]),
        'WaveLayersM::', db(mario_layers[wave_layers][:-16]),
        '    ASSERT @ <= $8000',
    ]
    assert WK.WAVE + WK.WAVE_TILES - 1 not in mario_ovl
    ld += [
        '',
        'SECTION "mario wave tiles", ROMX[$7F60], BANK[DX_DESK_BANK]',
        'WaveTilesM::', db(mario_tiles[wave]),
        '    ASSERT @ <= $8000',
    ]
    with open(os.path.join(GEN, 'layers_data.asm'), 'w') as fp:
        fp.write('\n'.join(ld) + '\n')

    with open(os.path.join(GEN, 'screen_data.inc'), 'w') as fp:
        fp.write('\n'.join(sd) + '\n')

    # the stage rooms' own cells (rooms.asm): the shared LUT as runs, then each room's cells
    stage_lut = P.build_stage_room_lut()
    runs = []
    for v in stage_lut:
        if runs and runs[-1][1] == v and runs[-1][0] < 255:
            runs[-1][0] += 1
        else:
            runs.append([1, v])

    assert bytes(b for n, v in runs for b in [v] * n) == stage_lut
    rd = ['StageLutRuns:', db(bytes(b for run in runs for b in run))]
    cells = SG.room_cells(sign_rooms)
    rd.append('RoomCells:')
    for side in ('mario', 'wario'):
        for room in range(10):
            rd.append(f'    dw RoomCells_{side}{room}' if (side, room) in cells else '    dw 0')
    for (side, room), cl in cells.items():
        assert 0 < len(cl) < 256 and all(stage_lut[t] != a for t, a in cl)
        cell_runs = []
        for t, a in sorted(cl):
            if cell_runs and cell_runs[-1][0] + cell_runs[-1][1] == t and cell_runs[-1][2] == a:
                cell_runs[-1][1] += 1
            else:
                cell_runs.append([t, 1, a])
        rd.append(f'RoomCells_{side}{room}:')
        rd.append(db(bytes([len(cell_runs)] + [b for run in cell_runs for b in run])))

    with open(os.path.join(GEN, 'rooms_data.inc'), 'w') as fp:
        fp.write('\n'.join(rd) + '\n')

    with open(os.path.join(GEN, 'portrait_data.asm'), 'w') as fp:
        fp.write('INCLUDE "common.inc"\n')
        fp.write('SECTION "portrait data", ROMX[$7400], BANK[DX_PORTRAIT_BANK]\n')
        fp.write('PortraitMasks::\n' + db(portrait['masks']) + '\n')
        fp.write('PortraitGeneric::\n' + db(portrait['generic']) + '\n')

        # the pictures the game copies into the portrait, by source bank and address. A header: blocks, destination,
        # kind (0 the resting face's masks fit, 2 zones of their own), the recolored copy (16-aligned for the DMA),
        # and each tile's hash

        # (skip: bytes of the game's copy before the picture's own tiles begin)
        pictures = [p + (0, 0) for p in PT.recolor_pictures(en_rom, portrait['masks'])]
        pictures += [p + (2, 0) for p in PT.recolor_other(en_rom, portrait)]
        pictures += [(b, a, len(data), 0x8830 + skip, data, 2, skip)
                     for (b, a), (skip, data, _) in zip(PT.QUICK_OTHERS, quick_wario['faces'][1:])]
        fp.write('PortraitSources::\n')
        for i, (bank, addr, length, dest, _, _, _) in enumerate(pictures):
            fp.write(f'    db ${bank:02X}\n    dw ${addr:04X}, Picture{i}\n')
        fp.write('    db 0\n')
        fp.write('SECTION "portrait headers", ROMX[$7F40], BANK[DX_PORTRAIT_BANK]\n')
        for i, (bank, addr, length, dest, data, kind, skip) in enumerate(pictures):
            assert length % 16 == 0 and dest % 16 == 0
            src = en_rom[bank * 0x4000 + addr - 0x4000 + skip:][:length]
            first = max(0, 0x8830 - dest) // 16      # the scan's slots start at tile $83
            out = bytearray([(dest - 0x8800) // 16 + first, length // 16 - first])
            if (bank, addr) in PT.QUICK_OTHERS:     # (the scan leaves his upper four rows alone)
                out = bytearray([3, 23])

            # (a picture with zones of its own is held, not hashed: PictureHashes)
            for t in range(first * 16, length if kind != 2 else first * 16, 16):
                out += bytes(PT.tile_hash(src[t:t + 16]))
            fp.write(f'Picture{i}:\n    db {length // 16}\n    dw ${dest:04X}\n    db {kind}\n'
                     f'    dw PictureData{i}\nPicture{i}Slots::\n' + db(bytes(out)) + '\n')

        # Wario's Quick Picross portrait, put in when the screen is set up (no copy to look up)
        fp.write('PictureWario::\n    db 23\n    dw $8830\n    db 2\n    dw PictureDataWario\n'
                 + db(bytes([3, 23])) + '\n')
        fp.write('    ASSERT @ <= $8000\n')
        fp.write('SECTION "portrait pictures", ROMX[$7560], BANK[DX_PICDATA_BANK]\n')
        for i, (_, _, _, _, data, _, _) in enumerate(pictures):
            fp.write(f'    ALIGN 4\nPictureData{i}:\n' + db(data) + '\n')

        # (the engine tells his two later pictures apart by the page)
        timeup, clear = len(pictures) - 2, len(pictures) - 1
        fp.write(f'EXPORT DEF WARIO_TIMEUP EQU PictureData{timeup}\n'
                 f'    ASSERT HIGH(PictureData{timeup}) != HIGH(PictureData{clear})\n')
        fp.write('    ALIGN 4\nPictureDataWario::\n' + db(quick_wario['faces'][0][1]) + '\n')
        fp.write('SECTION "portrait wario row", ROMX[$7FC0], BANK[DX_PORTRAIT_BANK]\n')
        fp.write('PortraitWarioRow::\n' + db(quick_wario['row']) + '\n')

        # the portraits the screens start with (the resting face; How to Play's), recolored as
        # PortraitTile does it and with each tile's hash: a screen's setup puts these in for the
        # tiles that hold them (StubPortTile) instead of recoloring them
        starts = {}
        for name, face in (('Rest', PT.RESTING), ('Howto', PT.HOWTO)):
            tiles = PT.portrait_vram(*face)[0x30:]
            color, hashes = bytearray(tiles), bytearray()
            for i in range(0, len(tiles), 2):
                color[i], color[i + 1] = PT.remap_row(portrait['masks'], i, tiles[i], tiles[i + 1])
            if name == 'Howto':
                for slot, data in portrait['howto']['tiles'].items():
                    color[(slot - 0x83) * 16:(slot - 0x82) * 16] = data
            for t in range(0, len(tiles), 16):
                hashes += bytes(PT.tile_hash(tiles[t:t + 16]))

            # a tile that both faces hold comes from the resting face's table
            assert name == 'Rest' or all(color[8 * t:8 * t + 16] == starts['Rest'][0][8 * t:8 * t + 16]
                                         for t in range(0, len(hashes), 2)
                                         if hashes[t:t + 2] == starts['Rest'][1][t:t + 2])
            starts[name] = (bytes(color), bytes(hashes))

        # and their overlay sprites (OvlStart): each slot's wOvlCache value, as OvlRefresh finds it
        ovl_start = {}
        for name, (_, hashes) in starts.items():
            out = bytearray()
            for s_ in range(0x84, 0xA0):
                key = tuple(hashes[2 * (s_ - 0x83):2 * (s_ - 0x83) + 2])
                tile = next((t for d_, e_, t in portrait['overlays']['records'].get(s_, []) if (d_, e_) == key), 0)
                out.append(tile - (PT.OVL_TILE - 1) if tile else 0)
            ovl_start[name] = bytes(out)

        fp.write('SECTION "portrait starts", ROMX[$7450], BANK[DX_REST_BANK]\n')
        fp.write('PortraitRestColor::\n' + db(starts['Rest'][0])
                 + '\nPortraitRestHash::\n' + db(starts['Rest'][1])
                 + '\nPortraitHowtoHash::\n' + db(starts['Howto'][1])
                 + '\nPortraitRestOvl::\n' + db(ovl_start['Rest'])
                 + '\nPortraitHowtoOvl::\n' + db(ovl_start['Howto']) + '\n')
        fp.write('SECTION "portrait howto", ROMX[$7E30], BANK[DX_REST_BANK]\n')
        fp.write('PortraitHowtoColor::\n' + db(starts['Howto'][0]) + '\n')

    # the portrait's overlay sprites (overlay.asm): each slot's records by hash and the pictures
    # with zones of their own and their sprites, after its code; the sprites' tiles
    ovl = portrait['overlays']
    od = []

    # (overlay.asm works each slot's cell out from rows of 5, 5, 6, 6 and 6 tiles)
    assert [PT.SLOTS[r][:5 if r < 2 else 6] for r in range(5)] == [
        list(range(a, a + n)) for a, n in ((0x84, 5), (0x89, 5), (0x8E, 6), (0x94, 6), (0x9A, 6))]
    blob, index = bytearray(), bytearray()
    for s_ in range(0x84, 0xA0):
        recs = ovl['records'].get(s_, [])
        index.append(len(blob))
        blob += bytes([len(recs)] + [b for rec in recs for b in rec])
    assert len(blob) < 256
    od += ['OvlIndex::', db(bytes(index)), 'OvlRecords::', db(bytes(blob))]
    pics = [(i, ovl['lists'][(b, a, n, d)]) for i, (b, a, n, d, _, kind, _) in enumerate(pictures)
            if (b, a, n, d) in ovl['lists']]
    with open(os.path.join(GEN, 'overlay_tables.inc'), 'w') as fp:
        fp.write('\n'.join(od) + '\n')
    od = ['OvlPictures::', f'    db {len(pics)}']
    for i, _ in pics:
        od.append(f'    dw Picture{i}Slots, OvlList{i}')
    for i, tiles in pics:       # (as the cache has them, from slot $84)
        od += [f'OvlList{i}:', db(bytes(t - (PT.OVL_TILE - 1) if t else 0 for t in tiles[1:]))]
    with open(os.path.join(GEN, 'overlay_pictures.inc'), 'w') as fp:
        fp.write('\n'.join(od) + '\n')
    od = ['INCLUDE "common.inc"', 'INCLUDE "banks.inc"']
    od += [
        '',
        'SECTION "overlay tiles", ROMX[$7E00], BANK[DX_OVLT_BANK]',
        'OvlTilesA::', db(ovl['tiles'][:32 * 16]),
        '    ASSERT @ <= $8000',
    ]
    od += [
        '',
        'SECTION "overlay tiles 2", ROMX[$7E00], BANK[DX_OVLT2_BANK]',
        'OvlTilesB::', db(ovl['tiles'][32 * 16:] or b'\0'),
        '    ASSERT @ <= $8000',
    ]
    with open(os.path.join(GEN, 'overlay_data.asm'), 'w') as fp:
        fp.write('\n'.join(od) + '\n')
    with open(os.path.join(GEN, 'title_data.asm'), 'w') as fp:
        fp.write('INCLUDE "common.inc"\n')
        fp.write('SECTION "title tiles", ROMX[$6680], BANK[DX_TITLE_BANK]\n')
        fp.write('TitleTiles::\n' + db(pkg['tiles']) + '\nTitleTilesEnd::\n')
        # the title's overlay sprites, copied into the shadow OAM by TitleSetup (engine.asm)
        fp.write('SECTION "title overlays", ROMX[$7E80], BANK[DX_TITLE_BANK]\n')
        fp.write('OverlaysLocked::\n' + db(pkg['oam']['locked']) + '\n')
        fp.write('OverlaysUnlocked::\n' + db(pkg['oam']['unlocked']) + '\n    ASSERT @ <= $8000\n')
        fp.write('SECTION "title maps", ROMX[$6FC0], BANK[DX_TITLE_MAP_BANK]\n')
        for v in ('Locked', 'Unlocked'):
            fp.write(f'TitleMap{v}::\n' + db(pkg['maps'][v.lower()]) + '\n')
            fp.write(f'TitleAttr{v}::\n' + db(pkg['attrs'][v.lower()]) + '\n')


HAMMER_LIST = 20


def check_sprite_lists(en, rom):
    """The game's sprite lists (bank 9: pointers at $62C5, each list 4-byte entries up to $FF, drawn
    by $33F1 with no other end) must end where the original's do: the last one's $FF at $7D68 is
    right before free space."""
    bank = 9 * 0x4000
    count = 0
    for i in range(0x200):
        p = en[bank + 0x22C5 + 2 * i] | en[bank + 0x22C6 + 2 * i] << 8
        if not 0x4000 <= p < 0x8000:
            break
        j = bank + p - 0x4000
        while en[j] != 0xFF:
            j += 4
        assert rom[bank + 0x22C5 + 2 * i:bank + 0x22C7 + 2 * i] == en[bank + 0x22C5 + 2 * i:bank + 0x22C7 + 2 * i]
        old, new = en[bank + p - 0x4000:j + 1], rom[bank + p - 0x4000:j + 1]
        if i == HAMMER_LIST:    # (the same sprites in another order: hooks.asm)
            old, new = (sorted(b[k:k + 4] for k in range(0, len(b), 4)) for b in (old, new))
        assert new == old, f"sprite list {i} (${p:04X}) changed"
        count += 1

    assert count == 248, count


def main():
    en_bytes = S.translated()
    assert len(en_bytes) == 524288, f"Expected 512KB EN ROM, got {len(en_bytes)}"

    write_gen_files()

    src_dir = os.path.join(ROOT, 'src')
    objs = []
    for asm in [
        os.path.join(src_dir, 'hooks.asm'),
        os.path.join(src_dir, 'engine.asm'),
        os.path.join(GEN, 'pal_bank.asm'),
        os.path.join(GEN, 'lockout_wrap.asm'),
        os.path.join(GEN, 'title_data.asm'),
        os.path.join(src_dir, 'portrait.asm'),
        os.path.join(GEN, 'portrait_data.asm'),
        os.path.join(src_dir, 'layers.asm'),
        os.path.join(GEN, 'layers_data.asm'),
        os.path.join(src_dir, 'overlay.asm'),
        os.path.join(src_dir, 'quick.asm'),
        os.path.join(GEN, 'quick_tiles.asm'),
        os.path.join(GEN, 'overlay_data.asm'),
        os.path.join(src_dir, 'rooms.asm'),
        os.path.join(src_dir, 'gamesel.asm'),
    ]:
        obj = os.path.join(GEN, os.path.basename(asm).replace('.asm', '.o'))
        cmd = ['rgbasm', '-I', src_dir, '-I', GEN, '-o', obj, asm]
        subprocess.run(cmd, check=True)
        objs.append(obj)

    out_gbc = os.path.join(BUILD, 'picross2-dx.gbc')
    map_file = os.path.join(GEN, 'picross2-dx.map')
    sym_file = os.path.join(GEN, 'picross2-dx.sym')
    cmd = ['rgblink', '-O', S.EN_ROM, '-m', map_file, '-n', sym_file, '-o', out_gbc] + objs
    subprocess.run(cmd, check=True)

    rom = bytearray(open(out_gbc, 'rb').read())
    assert len(rom) == 524288
    check_sprite_lists(en_bytes, rom)
    fix_checksums(rom)
    open(out_gbc, 'wb').write(rom)
    rom_bytes = bytes(rom)

    # Emit IPS & BPS patches against picross2-en.gb (respecting Zed's Picross2.ips license)
    out_ips = os.path.join(BUILD, 'picross2-dx.ips')
    out_bps = os.path.join(BUILD, 'picross2-dx.bps')
    ips_bytes = patchfmt.ips(en_bytes, rom_bytes)
    bps_bytes = patchfmt.bps(en_bytes, rom_bytes)
    open(out_ips, 'wb').write(ips_bytes)
    open(out_bps, 'wb').write(bps_bytes)

    assert patchfmt.apply_ips(en_bytes, ips_bytes) == rom_bytes, "IPS round-trip failed!"
    assert patchfmt.apply_bps(en_bytes, bps_bytes) == rom_bytes, "BPS round-trip failed!"

    crc = zlib.crc32(rom_bytes) & 0xFFFFFFFF
    sha = hashlib.sha1(rom_bytes).hexdigest()
    print(f"Built {out_gbc}: {len(rom_bytes)} B, CRC32={crc:08X}, SHA1={sha}")
    print(f"  IPS (vs picross2-en.gb): {len(ips_bytes)} B (round-trip OK)")
    print(f"  BPS (vs picross2-en.gb): {len(bps_bytes)} B (round-trip OK)")


if __name__ == '__main__':
    main()
