"""The stage rooms' EXIT signs, the tablets' top faces, the comic page and the sphinx chamber.

An EXIT sign is its board ($0D-$0F, BG4, SIGN_BOARD) plus up to three tiles of the room's own
scenery set: the post above and below the board and the arrow tip beside it. Those tiles also hold
the scene around the sign (grass speckles, brick lines, a wall), in the same four raw values as the
post, so one palette can't give the post walnut and keep the scene's darkest-but-one colors. So each
room's sign tiles are drawn again from the original ROM: the post and the tip (a fixed shape, below)
take walnut and the dark brown, the scene's pixels keep their own colors, and the room's four sign
colors are picked from what it needs (past four, the cheapest pair is merged, by pixel count times
color distance). The new tiles go over the original ones in the ROM (the room's tiles $80-$FF are
copied from there as they are).

The tablets' top face (the row of all-white tiles over a tablet, with one edge column) takes a light
shade of the tablet's own color, in BG7, through the room's own cells.
"""

import palettes as P
import tiles as TL

# where each room's tiles $80-$FF come from in the original ROM (a straight copy, 128 tiles)
BASE = {
    ('mario', 0): 0x28000, ('mario', 1): 0x28600, ('mario', 2): 0x28A00, ('mario', 3): 0x29200,
    ('mario', 4): 0x29700, ('mario', 5): 0x29D00, ('mario', 6): 0x2A500, ('mario', 7): 0x2AB00,
    ('mario', 8): 0x2B200, ('mario', 9): 0x2B800,
    ('wario', 0): 0x2C000, ('wario', 1): 0x2C800, ('wario', 2): 0x2D000, ('wario', 3): 0x2D400,
    ('wario', 4): 0x2DC00, ('wario', 5): 0x2E400, ('wario', 6): 0x2EC00, ('wario', 7): 0x2F300,
    ('wario', 8): 0x2F900, ('wario', 9): 0x2FD00,
}

# the theme each room is drawn in
THEME = {('mario', 0): 11, ('mario', 5): 11, ('mario', 1): 12, ('wario', 8): 12,
         ('mario', 2): 13, ('mario', 4): 13, ('wario', 5): 14,
         ('mario', 3): 15, ('wario', 9): 15,
         ('mario', 6): 16, ('mario', 7): 16, ('mario', 8): 16, ('mario', 9): 16, ('wario', 7): 16}
for _i in (0, 1, 2, 3, 4, 6):
    THEME[('wario', _i)] = 15

# each sign's tiles: (tile, shape, the palette of the scene around it: 0 the scene, 2 the floor)
SIGNS = {
    ('mario', 0): [(0xDB, 'top', 2), (0xDF, 'tipR', 2), (0xDC, 'bot', 2)],
    ('mario', 1): [(0x85, 'tipL', 0)],
    ('mario', 2): [(0xFC, 'top', 0), (0xFD, 'tipL', 0), (0xFB, 'bot', 0)],
    ('mario', 3): [(0xCE, 'top', 0), (0xCD, 'tipL', 0), (0xCF, 'bot', 0)],
    ('mario', 4): [(0xDB, 'top', 0), (0xDF, 'tipL', 0), (0xDA, 'bot', 0)],
    ('mario', 5): [(0xE6, 'top', 0), (0xEF, 'tipL', 0), (0xE5, 'bot', 0)],
    ('mario', 6): [(0xDC, 'top', 0), (0xDF, 'tipL', 0), (0xDD, 'bot', 0)],
    ('mario', 7): [(0xEC, 'top', 0), (0xEF, 'tipR', 0), (0xED, 'bot', 0)],
    ('mario', 8): [(0xDC, 'top', 0), (0xDF, 'tipR', 0), (0xDD, 'bot', 0)],
    ('mario', 9): [(0xCF, 'tipR', 0)],
    ('wario', 0): [(0xFF, 'tipR', 0)],
    ('wario', 1): [(0xFF, 'tipL', 0)],
    ('wario', 2): [(0xBF, 'tipL', 0)],
    ('wario', 3): [(0xFF, 'tipR', 0)],
    ('wario', 4): [(0xFF, 'tipR', 0)],
    ('wario', 5): [(0xFF, 'tipR', 0)],
    ('wario', 6): [(0xEF, 'tipR', 0)],
    ('wario', 7): [(0xD5, 'top', 0), (0xD4, 'tipR', 0), (0xD6, 'bot', 0)],
    ('wario', 8): [(0xB6, 'top', 0), (0xBF, 'tipL', 0), (0xB7, 'bot', 0)],
    ('wario', 9): [(0xA5, 'top', 0), (0xAF, 'tipL', 0), (0xA6, 'bot', 0)],
}

# the sign's palette slot in each room: its own in themes 11-15 (Wario's rooms 1-7 share theme 15's
# BG5, which SignPals writes for each of them), the shared one in theme 16
SLOT = {('mario', 5): 5, ('mario', 0): 6, ('wario', 8): 5, ('mario', 1): 6,
        ('mario', 2): 5, ('mario', 4): 6, ('wario', 5): 5, ('mario', 3): 6, ('wario', 9): 3}
for _i in (0, 1, 2, 3, 4, 6):
    SLOT[('wario', _i)] = 5
SLOT[('wario', 7)] = 5          # theme 16's BG5, written over for his beach (BeachChamberPals)
SHARED16 = 5

WALNUT, DARK = P.SIGN_BOARD[2], P.SIGN_BOARD[3]

# the arrow tip pointing right (the board on its left); the left one is its mirror
_TIP = [{0}, {0, 1}, {0, 1, 2}, {0, 1, 2, 3}, {0, 1, 2, 3}, {0, 1, 2}, {0, 1}, {0}]


def _mask(px, shape):
    m = [[False] * 8 for _ in range(8)]
    if shape in ('tipR', 'tipL'):
        for y in range(8):
            for x in _TIP[y]:
                m[y][x if shape == 'tipR' else 7 - x] = True
        return m

    if shape == 'top':      # the post's top: its cap on row 3, then 4 wide ([3,1,1,3] on row 4)
        x0 = next(x for x in range(5) if px[4][x:x + 4] == [3, 1, 1, 3])
        rows = {3: (x0 + 1, x0 + 2)}
        rows.update({y: range(x0, x0 + 4) for y in range(4, 8)})
    else:                   # the post under the board: 4 wide ([3,2,2,3] on row 1), its foot on row 7
        x0 = next(x for x in range(5) if px[1][x:x + 4] == [3, 2, 2, 3])
        rows = {y: range(x0, x0 + 4) for y in range(7)}
        rows[7] = (x0 + 1, x0 + 2)

    for y, xs in rows.items():
        for x in xs:
            m[y][x] = True
    return m


def _rgb(c):
    return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


def _dist(a, b):
    return sum((p - q) ** 2 for p, q in zip(_rgb(a), _rgb(b))) ** 0.5


def _hw(logical):
    """Logical [white, light, dark, black] -> the colors raw 0-3 show (BGP $E1)."""
    return [logical[1], logical[0], logical[2], logical[3]]


def _logical(hw):
    return (hw[1], hw[0], hw[2], hw[3])


def scene_pal(key, which):
    """The room's own scene (0) or floor (2) palette, logical order."""
    side, room = key
    if side == 'wario' and room < 7:
        return P.WARIO_ROOMS[room][1]
    return P.THEMES[THEME[key]]['bg'][which]


def _wanted(key, rom):
    """Every pixel of the room's sign tiles: (tile, y, x, the color it should show)."""
    out = []
    for t, shape, which in SIGNS[key]:
        a = BASE[key] + (t - 0x80) * 16
        px = TL.decode(rom[a:a + 16])
        m = _mask(px, shape)
        hw = _hw(scene_pal(key, which))
        for y in range(8):
            for x in range(8):
                v = px[y][x]
                c = hw[v]
                # weights: the post's light spots (its cap) and the scene's dark speckles count
                # more than the scene's light ones when colors have to be merged
                w = 4 if m[y][x] else 2 if v >= 2 else 1
                if m[y][x] and v == 2:
                    c = WALNUT
                elif m[y][x] and v == 3:
                    c = DARK
                out.append((t, y, x, c, v, w))

    return out


def _solve(want):
    """Four colors for these pixels (walnut kept), and each wanted color's stand-in."""
    count = {}
    for *_, c, _v, w in want:
        count[c] = count.get(c, 0) + w
    alias = {c: c for c in count}
    live = dict(count)
    while len(live) > 4:
        best = None
        for a in live:
            if a == WALNUT:
                continue
            for b in live:
                # the post's two browns stay theirs and the scene's colors stay the scene's
                # (a scene color only into a brown it can't be told from: the darkest ones)
                if b == a or (a == DARK and b == WALNUT) or (b in (WALNUT, DARK) and a != DARK
                                                             and _dist(a, b) > 48):
                    continue
                d = _dist(a, b)
                cost = live[a] * d * (8 if a == DARK and d > 48 else 1)
                if best is None or cost < best[0]:
                    best = (cost, a, b)

        _, a, b = best
        live[b] += live.pop(a)
        for c in alias:
            if alias[c] == a:
                alias[c] = b

    # raw slots: each color where most of its pixels already are (fewer changed bits)
    pref = {}
    for *_, c, v, _w in want:
        k = alias[c]
        pref.setdefault(k, [0] * 4)[v] += 1
    hw = [None] * 4
    for c in sorted(live, key=lambda c: -live[c]):
        for v in sorted(range(4), key=lambda v: -pref[c][v]):
            if hw[v] is None:
                hw[v] = c
                break

    for v in range(4):
        if hw[v] is None:
            hw[v] = DARK if DARK not in hw else next(c for c in hw if c is not None)
    return hw, alias


def _fit(want, hw):
    return {c: min(hw, key=lambda h: _dist(c, h)) for *_, c, _v, _w in want}


def solve(rom):
    """Per room: its slot, its four colors (logical order) and the redrawn tiles {tile: 16 bytes}."""
    rooms = {}
    for key in SIGNS:
        want = _wanted(key, rom)
        if THEME[key] == 16 and key != ('wario', 7):
            slot = SHARED16
            hw = _hw(P.THEMES[16]['bg'][slot])
            alias = _fit(want, hw)
        else:
            slot = SLOT[key]
            hw, alias = _solve(want)

        tiles = {}
        for t, *_ in SIGNS[key]:
            tiles[t] = [[0] * 8 for _ in range(8)]
        for t, y, x, c, _v, _w in want:
            tiles[t][y][x] = hw.index(alias[c])
        rooms[key] = {'slot': slot, 'pal': _logical(hw),
                      'tiles': {t: TL.encode(px) for t, px in tiles.items()}}

    return rooms


def map_cell(key, x, y):
    """Where the ROM holds cell (x, y) of the room's 64x48 tile map (two 32-wide halves, banks $0C-$0F)."""
    side, room = key
    bank = (0x0C if side == 'mario' else 0x0E) + room // 5
    return bank * 0x4000 + (room % 5) * 0xC00 + (y + 48 * (x // 32)) * 32 + x % 32


def room_map(rom, key):
    return [[rom[map_cell(key, x, y)] for x in range(64)] for y in range(48)]


def patches(rom, rooms):
    """(file offset, new 16 bytes) for every redrawn tile; checks that no other room shows the
    tile the ROM holds at that address."""
    used = {k: {t for row in room_map(rom, k) for t in row if t >= 0x80} for k in BASE}
    out = []
    for key, r in rooms.items():
        for t, data in r['tiles'].items():
            a = BASE[key] + (t - 0x80) * 16
            if data == rom[a:a + 16]:
                continue
            for other, base in BASE.items():
                if other != key and base <= a < base + 0x800:
                    t2 = 0x80 + (a - base) // 16
                    assert t2 not in used[other], (key, hex(t), other, hex(t2))
            out.append((a, data))

    # the stone heads' crowns: their middle's own tile, a copy of the tablets' plain top, whose color it had
    spare = BASE[HEADS] + (CROWN - 0x80) * 16
    top = rom[BASE[HEADS] + (TOPS[HEADS][0] - 0x80) * 16:][:16]
    assert CROWN not in used[HEADS] and not any(b <= spare < b + 0x800 for k, b in BASE.items() if k != HEADS)
    out.append((spare, top))
    for x, y in CROWNS:
        assert rom[map_cell(HEADS, x, y)] == TOPS[HEADS][0]
        out.append((map_cell(HEADS, x, y), bytes([CROWN])))
    return out


# --- the tablets' top faces --------------------------------------------------------------------

# the row of tiles over each tablet, all raw 1 (the scene's white) but for one edge column. They show nowhere else, but
# mario5's plain one is also the middle of the stone heads' white crowns (CROWN). Mario's rooms 7 and 8 share theirs
# with the white border and the rocks' tops, so they keep the scene's white.
TOPS = {('mario', 0): (0xD6, 0xD7), ('mario', 1): (0xBC, 0xBD), ('mario', 3): (0x83, 0x84),
        ('mario', 4): (0xC2, 0xC3), ('mario', 5): (0xBF, 0xF9), ('mario', 9): (0xA5, 0xA6)}
HEADS, CROWN = ('mario', 5), 0xFB     # (a tile its map never uses)
CROWNS = [(x, y) for y in (22, 23) for x in (26, 27, 49, 50)]
TOP_SLOT = 7
TOP_LIGHT = 0.4         # the tablet's light color this far toward white


def _toward_white(c, k):
    return sum(int(v + (255 - v) * k) << s for v, s in zip(_rgb(c), (16, 8, 0)))


def top_pal(theme, tablet=None):
    """BG7: raw 1 the tablet's light color lightened; raw 0 and 2 the edge column's old colors."""
    bg = P.THEMES[theme]['bg']
    tablet = tablet or bg[1]
    shade = _toward_white(tablet[1], TOP_LIGHT)
    if theme == 11:     # mario0's edge is raw 0 over the floor, mario5's raw 2 over the scene
        return (shade, bg[2][1], bg[0][2], bg[0][3])
    return (shade, bg[0][1], bg[0][2], bg[0][3])


# --- the comic page (Wario's room 6, theme 14) --------------------------------------------------

# the letters on the black column (COMIC, ISSUE 2, FOR SALE ON JULY 21, the page number) have gray edges in the
# original, which the page's pink and red showed as red specks, so they get a neutral palette (COMIC's tiles are also
# the headers' COMIC)
COMIC = ('wario', 5)
COMIC_TEXT = (0xB6, 0xB5, 0xE7, 0x81, 0x80, 0xB2, 0xB1, 0xA8, 0xA7, 0x9D, 0x9C,
              0x95, 0x94, 0x93, 0x92, 0x8F, 0x8E, 0x83, 0x82, 0x8B, 0x8A, 0x87, 0x86, 0x9B, 0x9A)
COMIC_TEXT_SLOT = 3
COMIC_TEXT_PAL = (0xFFFDF8, 0xC4BEBC, 0x6C6462, 0x180C0C)


# --- the sphinx chamber (Mario's, theme 16) -----------------------------------------------------

# its picture (tiles $30-$6F, BG1) in the gold of Wario's chamber picture (theme 15's BG1), and the
# picture's top face (BG7) a light gold; written over theme 16's at each fade step (ChamberPals)
GOLD = tuple(P.THEMES[15]['bg'][1])


def chamber_pals():
    return [GOLD, top_pal(16, GOLD)]


def apply_themes(rooms):
    """The sign, top and comic slots into the stage themes (P.THEMES)."""
    for key, r in rooms.items():
        th = THEME[key]
        if th == 16 or (key[0] == 'wario' and key[1] < 7 and th == 15):   # written at run time
            continue
        bg = list(P.THEMES[th]['bg'])
        bg[r['slot']] = r['pal']
        P.THEMES[th]['bg'] = bg
    for th in (11, 12, 13, 15, 16):
        bg = list(P.THEMES[th]['bg'])
        bg[TOP_SLOT] = top_pal(th)
        P.THEMES[th]['bg'] = bg
    bg = list(P.THEMES[14]['bg'])
    bg[COMIC_TEXT_SLOT] = COMIC_TEXT_PAL
    P.THEMES[14]['bg'] = bg


# --- the forest's grass (Mario's stage 1) ---------------------------------------------------------

# the lit grass, its flowers and pebble in the floor palette (BG2), apart from the trees' shade
FOREST = ('mario', 0)
GRASS = (0x96, *range(0xCC, 0xD6), 0xD8)
GRASS_SLOT = 2


def room_cells(rooms):
    """Each room's cells over the shared stage LUT: {(side, room): [(tile, attr)]}."""
    lut = P.build_stage_room_lut()
    cells = {}
    for key, r in rooms.items():
        cells[key] = [(t, r['slot']) for t, *_ in SIGNS[key]]
    for key, tiles in TOPS.items():
        cells.setdefault(key, []).extend((t, TOP_SLOT) for t in tiles)
    cells[('wario', 7)] += [(t, 3) for t in P.SEA_TILES]
    cells[COMIC] += [(t, COMIC_TEXT_SLOT) for t in COMIC_TEXT]
    cells[FOREST] += [(t, GRASS_SLOT) for t in GRASS]
    for key in cells:
        cells[key] = [(t, a) for t, a in cells[key] if lut[t] != a]
    return cells
