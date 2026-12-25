"""Quick Picross (themes 19 and 20): Wario's portrait, a color for every pixel in all three of its pictures, and the
little figures at the desk.

The portrait is still but for the clock's top line under it, so each cell gets a palette and a recolored tile per
picture. Two sprite palettes draw what no cell palette holds: the yellow and tan of his cap's brim, and his nose. Their
places are the same in every picture, so a new face only changes tiles (src/quick.asm lists the sprites).
"""

import portrait as PT
import sources as S
import tiles as TL

W, H = PT.W, PT.H
C = dict(khaki=0xE0B078, yellow=0xF8D830, tan=0xD0A048, brown=0x7C4C2C, ink=0x181010, purple=0x583088, skin=0xF8C090,
         skinshade=0xC07048, white=0xFFF8F0, pink=0xF08098, rose=0xC84868)

# zone -> color for raw value 0 (light gray here), 1 (white), 2 (dark gray), 3 (black), after the title's Wario
ZONES = {
    "b": ("khaki", "khaki", "brown", "ink"),        # backdrop
    "c": ("yellow", "yellow", "tan", "ink"),        # the cap's dome
    "o": ("khaki", "yellow", "brown", "ink"),       # its outline on the right
    "W": ("yellow", "yellow", "purple", "ink"),
    "m": ("tan", "yellow", "brown", "ink"),         # the brim, tan underneath
    "f": ("skin", "skin", "skinshade", "ink"),
    "e": ("skin", "white", "skinshade", "ink"),     # eyes and teeth
    "n": ("pink", "pink", "rose", "ink"),
    "s": ("yellow", "yellow", "skinshade", "ink"),  # his shirt
}

# The portrait's 40 lines; the last two are the clock's box
LINES = """
b8 c25 o1 b14
b7 c12 W12 c3 o1 b13
b6 c13 W12 c4 o1 b12
b5 c15 W10 c6 o1 b11
b5 c15 W10 c6 o1 b11
b4 c17 W8 c8 o1 b10
b4 c33 o1 b10
b3 c32 o4 b9
b3 c5 m33 b7
b3 c2 m38 b5
b3 m41 b4
b1 m12 f5 f13 m2 f3 m9 b3
m10 f28 m7 b3
m8 f31 m6 b3
m6 f33 m6 b3
m5 f9 e6 f10 e6 f4 m4 b4
b1 m3 f10 e8 f8 e6 f8 b4
b2 f12 e10 f5 e7 f8 b4
b3 f11 e22 f7 b5
b3 f11 e11 n4 e7 f7 b5
b3 f11 e9 n7 e6 f6 b6
b4 f12 e6 n10 e3 f8 b5
f20 n14 f9 b5
f20 n14 f12 b2
f20 n14 f12 b2
b1 f19 n14 f12 b2
b1 f20 n11 f14 b2
b1 f9 e2 f10 n10 f14 b2
b1 f9 e13 n8 e9 f6 b2
f10 e30 f6 b2
f10 e30 f6 b2
f10 e30 f6 b2
f10 e30 f6 b2
f11 e28 f5 b4
b1 f11 e26 f5 b5
b1 f13 e21 f7 b6
b2 f4 s5 f11 e11 f5 s6 b4
b3 s10 f27 s6 b2
f48
f48""".split("\n")[1:]
ZONE_MAP = ["".join(run[0] * int(run[1:]) for run in line.split()) for line in LINES]
assert len(ZONE_MAP) == H and all(len(row) == W for row in ZONE_MAP)

# Each portrait slot's palette (build.py PORTRAIT_BG; the first also colors the box's corner tile, by its raw 0), and
# each cell's
PALETTES = [("khaki", "yellow", "tan", "brown"), ("khaki", "tan", "ink", "skinshade"),
            ("khaki", "ink", "skin", "skinshade"), ("yellow", "tan", "ink", "purple"),
            ("ink", "skin", "skinshade", "white")]
CELLS = ["133300", "144440", "144442", "244442", "244442"]
CORNER = (0, 5)     # its tile isn't the portrait's
PLAY_ROW = 4        # the row the clock's digits reach into, by their last line

# The sprites: OBJ palettes (pixel values 1-3) and places (x, y in the portrait)
SPRITE_PALS = {6: ("yellow", "tan", "ink"), 3: ("pink", "rose", "white")}
SPRITES = [(20, 21, 3), (28, 21, 3), (6, 30, 6), (37, 30, 6), (20, 13, 3), (28, 13, 3),
           (0, 8, 6), (8, 8, 6), (16, 8, 6), (24, 8, 6), (32, 8, 6)]
SPRITES_NOSE, SPRITES_COLLAR = 2, 2     # (the first ones; the collar comes first on screen: src/quick.asm)
FACE_TILE = 0xC0                # their tiles in VRAM bank 1


def pictures():
    """His three pictures (resting, time up, cleared) as raw images, and the game's bytes of each ($8830 on)."""
    vram, rom = PT.portrait_vram(*PT.QUICK), S.translated()
    data = [vram[0x30:0x1A0]] + [rom[b * 0x4000 + a - 0x4000:][:0x170] for b, a in PT.QUICK_OTHERS]
    return [PT._decode(vram[:0x30] + d + vram[0x1A0:]) for d in data], data


def paint(img):
    """Color names, 48x40."""
    out = [[ZONES[ZONE_MAP[y][x]][img[y][x]] for x in range(W)] for y in range(H)]

    # the brows and the black line under the brim: their dark gray is his face's, not the brim's outline
    for y in (10, 11):
        for x in range(9, 40):
            if out[y][x] == "brown":
                out[y][x] = "skinshade"
    out[8][39] = "skinshade"
    for x, y in ((13, 11), (10, 12), (43, 15)):
        if img[y][x] == 0:
            out[y][x] = "tan"

    # his cheek ends at its outline, which moves with his mustache
    for y in range(16, 38):
        edge = max((x for x in range(36, W) if img[y][x] in (2, 3)), default=W - 1)
        for x in range(edge + 1, W):
            out[y][x] = "khaki"
    if img[22][2] == 0:
        out[22][2] = "khaki"
    return out


NEAR = {"yellow": ("tan", "khaki", "white", "skin"), "tan": ("khaki", "skinshade"), "pink": ("skin", "white"),
        "rose": ("skinshade",), "khaki": ("skin",)}


def nearest(pal, name):
    return next(pal.index(n) for n in (name,) + NEAR.get(name, ()) if n in pal)


def wario():
    """His portrait: dict(pals=RGB tuples per portrait slot, cell_pal={(r, c): slot}, faces=[(first tile offset from
    $8830, recolored bytes, sprite tiles)] resting first, bottom=its last row's 6 tiles, row=per tile of that row, the
    raw -> index table of its last lines, for the engine (8 bytes)), sprites=[(x, y, OBJ slot)]."""
    images, data = pictures()
    cell_pal = {(r, c): int(CELLS[r][c]) for r in range(5) for c in range(6) if (r, c) != CORNER}
    cell_of = {}
    for cell in sorted(cell_pal):
        cell_of.setdefault(PT.SLOTS[cell[0]][cell[1]], cell)
    faces, bottom = [], b""
    for i, img in enumerate(images):
        want = paint(img)
        shown = [[None] * W for _ in range(H)]
        tiles = bytearray(29 * 16)
        for slot, (r, c) in cell_of.items():
            pal = PALETTES[cell_pal[r, c]]
            for y in range(8):
                px = [nearest(pal, want[r * 8 + y][c * 8 + x]) for x in range(8)]
                shown[r * 8 + y][c * 8:c * 8 + 8] = [pal[v] for v in px]
                at = (slot - PT.FIRST_SLOT) * 16 + 2 * y
                tiles[at:at + 2] = TL.encode([px])

        sprites = b""
        for x0, y0, slot in SPRITES:
            for y in range(y0, y0 + 8):
                px = [0] * 8
                for x in range(x0, min(W, x0 + 8)):
                    if y < 38 and shown[y][x] != want[y][x] and want[y][x] in SPRITE_PALS[slot]:
                        px[x - x0] = SPRITE_PALS[slot].index(want[y][x]) + 1
                        shown[y][x] = want[y][x]
                sprites += TL.encode([px])

        off = [(x, y) for y in range(38) for x in range(W) if (y // 8, x // 8) != CORNER and shown[y][x] != want[y][x]]
        assert not off, ("Wario's portrait: a pixel nothing can show", i, off)

        # only the tiles that differ from the resting face go in
        diff = [t for t in range(23) if i == 0 or data[i][t * 16:t * 16 + 16] != data[0][t * 16:t * 16 + 16]]
        lo, hi = diff[0] * 16, (diff[-1] + 1) * 16
        faces.append((lo, bytes(tiles[lo:hi]), sprites))
        bottom = bottom or bytes(tiles[23 * 16:])

    row = bytearray()
    for c in range(6):
        pal = PALETTES[cell_pal[PLAY_ROW, c]]
        idx = [nearest(pal, n) for n in ZONES["f"][:1] + ("skin", "skinshade", "ink")]
        for plane in (1, 2):
            b = [0xFF if i & plane else 0 for i in idx]
            row += bytes((b[0] ^ b[1], b[0], b[2] ^ b[3], b[2]))

    return dict(pals=[tuple(C[n] for n in p) for p in PALETTES], cell_pal=cell_pal, faces=faces, bottom=bottom,
                row=bytes(row), sprites=SPRITES)


# The desk: Mario beside his assistant, or Wario. Their tiles $30-$4F, in the ROM one after the other (bank $10)
SHEETS = {"mario": 0x40900, "wario": 0x41F00}
DESK_FIRST = 0x30
LAYER = 0x20                    # a tile's second layer (VRAM bank 1)
DESK_C = dict(ink=0x181830, white=0xF8F4E0, yellow=C["yellow"], tan=C["tan"], skin=0xF0B080, rose=C["rose"],
              pink=C["pink"], plum=0x502878, khaki=0xD0A050, dark=0x201008, cream=0xFFF4DC, brown=0x9C6030,
              paper=0xEAD6B8, wood=0x785838)
DESK_ZONES = {
    "c": ("yellow", "tan", "ink"),      # Wario's cap
    "F": ("skin", "rose", "ink"),
    "G": ("white", "white", "ink"),     # his gloves
    "e": ("white", "white", "ink"),     # his eyes and teeth
    "N": ("pink", "rose", "ink"),       # his nose
    "m": ("white", "ink", "ink"),       # the corners of his mouth
    "X": ("yellow", "tan", "plum"),     # shirt and overalls (their outline is ink)
    "S": ("yellow", "tan", "ink"),
    "T": ("wood", "wood", "ink"),       # the desk's edge
    "k": ("khaki", "brown", "dark"),    # Mario's helmet and shirt
    "f": ("skin", "brown", "dark"),
    "u": ("skin", "skin", "dark"),      # under his eyes
    "g": ("cream", "brown", "dark"),    # his gloves
}

# pose: its sprites (y, x, tile, flipped), then its zones line by line ("_": nothing drawn)
_CAP = ("_12 c8 _12", "_11 c10 _11", "_10 c12 _10", "_9 c14 _9", "_8 c16 _8", "_7 c18 _7", "_7 c18 _7")
_FACE = ("_8 F4 e1 F2 _2 F2 e1 F4 _8", "_8 F4 e2 N4 e2 F4 _8", "_8 F6 N4 F6 _8", "_8 F7 N2 F4 S3 _8")
_SHIRT = ("_7 X5 F5 X8 _7", "_7 X10 G3 X5 _7", "_7 X18 _7", "_7 T18 _7")
_UNDER = "f6 u1 f2 u1 f6"
POSES = {
    "wario": [
        ([(0, 0, 0x34, 0), (0, 8, 0x30, 0), (0, 16, 0x30, 1), (0, 24, 0x34, 1),
          (8, 0, 0x44, 0), (8, 8, 0x40, 0), (8, 16, 0x41, 0), (8, 24, 0x45, 0)],
         _CAP + _FACE[:1] + ("_6 F6 e2 N4 e2 F4 _8", "_6 G3 F5 N4 F5 _9", "_6 G3 F6 N2 F4 S3 _8",
                             "_7 F2 m2 F3 m4 F3 S3 _8")
         + _SHIRT),
        # a mistake
        ([(0, 0, 0x36, 0), (0, 8, 0x32, 0), (0, 16, 0x30, 1), (0, 24, 0x34, 1),
          (8, 0, 0x46, 0), (8, 8, 0x42, 0), (8, 16, 0x41, 0), (8, 24, 0x45, 0)],
         _CAP + ("_6 F6 e1 F2 _2 F2 e1 F4 _8", "_5 G3 F4 e2 N4 e2 F4 _8", "_5 G3 F6 N4 F5 _9", "_6 S3 F6 N2 F4 S3 _8",
                 "_6 S5 F3 m4 F3 S3 _8", "_6 S4 X2 F5 X8 _7") + _SHIRT[1:]),
        # the hammer comes down
        ([(0, 0, 0x34, 0), (0, 8, 0x30, 0), (0, 16, 0x30, 1), (0, 24, 0x34, 1),
          (8, 0, 0x35, 0), (8, 8, 0x43, 0), (8, 16, 0x41, 0), (8, 24, 0x45, 0)],
         _CAP + _FACE + ("_7 S5 F2 m4 F3 S3 _8", "_8 G5 F4 X8 _7", "_7 S7 X3 G3 X5 _7", "_7 S6 X12 _7", "_7 T18 _7")),
        # a solved board flies to the pile
        ([(0, 0, 0x34, 0), (0, 8, 0x30, 0), (0, 16, 0x30, 1), (0, 24, 0x34, 1),
          (8, 0, 0x44, 0), (8, 8, 0x40, 0), (8, 16, 0x31, 0), (8, 24, 0x33, 0)],
         _CAP + _FACE[:1] + ("_6 F6 e2 N4 e2 F4 _2 G1 _5", "_6 G3 F5 N4 F5 _2 G4 _3", "_6 G3 F6 N2 F4 S3 G6 _2",
                 "_7 F2 m2 F3 m4 F3 S4 G4 _3", "_7 X5 F8 X8 _4", "_7 X17 S2 _6", "_7 X18 _7", "_7 T18 _7")),
    ],
    "mario": [
        ([(0, 0, 0x30, 0), (0, 8, 0x30, 1), (8, 0, 0x40, 0), (8, 8, 0x41, 0)],
         6 * ("k16",) + 2 * ("f16",) + (_UNDER,) + 2 * ("g4 f12",) + ("k4 f5 k7",) + 2 * ("k8 g3 k5",) + 2 * ("k16",)),
        ([(0, 0, 0x34, 0), (0, 8, 0x34, 1), (8, 0, 0x44, 0), (8, 8, 0x33, 1)],
         5 * ("k16",) + ("k4 f8 k4", "f16", _UNDER, "f16") + 2 * ("g4 f8 g4",) + ("k4 f7 k5",) + 4 * ("k16",)),
        ([(0, 0, 0x30, 0), (0, 8, 0x30, 1), (8, 0, 0x43, 0), (8, 8, 0x41, 0)],
         6 * ("k16",) + 2 * ("f16",) + (_UNDER,) + 2 * ("f16",) + ("k5 f4 k7",) + 2 * ("k8 g3 k5",) + 2 * ("k16",)),
        ([(0, 0, 0x32, 0), (0, 8, 0x30, 1), (8, 0, 0x42, 0), (8, 8, 0x41, 0)],
         6 * ("k16",) + ("f16", "g4 f12", "g4 f2 u1 f2 u1 f6", "g4 f12", "f16", "k5 f4 k7") + 2 * ("k8 g3 k5",)
         + 2 * ("k16",)),
    ],
}

DESK_PALS = {"wario": {6: ("yellow", "tan", "ink"), 2: ("yellow", "tan", "plum"), 3: ("pink", "rose", "white"),
                       7: ("white", "yellow", "tan")},
             "mario": {0: ("khaki", "skin", "dark"), 7: ("cream", "brown", "dark")}}

# Up to ten sprites fit on a line, and the pile, the desk's four, the lane and the portrait take them all at the heads'
# height: there a color with no palette left takes the nearest
SINGLE = {"wario": (), "mario": (0x30, 0x32, 0x34)}
DESK_NEAR = {"brown": "dark", "cream": "skin"}

# Ten sprites a line, where an empty one counts as well: these second layers come later in the list, after the
# portrait's bottom row (src/quick.asm PutLayers), as nothing of them lies on its lines
PUT_OFF = {"wario": (0x40, 0x41, 0x31), "mario": (0x32,)}      # (one of them at a time: the first in the list)
THROW_TILE = 0x31               # Wario's body while he throws a board
FIST_TILE, FIST_ROW = 0x32, 7   # Mario's raised fist: its top row, in the upper tile's last, takes a sprite of its own

# Copies of two sprites whose first or last rows are empty, moved within the tile: the hammer's right half, and the
# right side of Wario's collar. (Where: second layers of tiles that have none)
HAMMER_TILE, HAMMER_ROM, HAMMER_AT, HAMMER_DOWN = 0x5D, 0x40BD0, 0x34, 2
COLLAR, COLLAR_AT, COLLAR_DOWN = 3, 0x44, 6

# Where the hammer rests beside Wario's desk he hides a few pixels of its upper tiles, and his outline is in the map,
# behind every sprite: there copies without those pixels go in. {tile: (where: a side tile of his, how far down)}
HAMMER_BEHIND = {0x58: (0x34, 0), 0x59: (0x35, 2), 0x5C: (0x36, 0), 0x5D: (0x45, 4)}
HAMMER_EDGE = 6                 # his outline's column in the left ones (the right ones are behind him as a whole)

# The corner of the board he throws, behind the fingertips it leaves: (where, as a second layer; those pixels, x and y)
CORNER_TILE, CORNER_AT, CORNER_HIDDEN = 0x47, 0x35, ((4, 1), (5, 2))

# Wario stands in front of plain paper and never leaves, so the map cells behind him hold the paper, his outline and
# skin, and the desk's edge, and his sprites the rest. Two cells never change, the other six change with the pose. His
# side tiles are mostly outline and need no sprite of their own, but tell his pose (src/quick.asm)
WARIO_BG, WARIO_CELL = 3, ("paper", "ink", "skin", "wood")      # (BG 3 is BG 0's twin on this screen too)
WARIO_ROW, WARIO_COL = 3, 14
WARIO_STILL = [(0, 2), (0, 3)]
WARIO_CELLS = WARIO_STILL + [(0, 0), (0, 1), (1, 0), (1, 1), (1, 2), (1, 3)]
WARIO_BRIDGE = {(15, 7): "skin", (16, 7): "skin"}   # between his eyes, where the original leaves the paper
WARIO_SIDES = (0x33, 0x34, 0x35, 0x36, 0x45)
WARIO_POSE = 0x32               # a pose's number: the side tile that only it has, less this one (0: at rest)

CHISEL_TILE = 0x53              # the chisel's round head as the hammer hits
BOARD_TILES = (0x37, 0x38, 0x39, 0x47, 0x48)    # a solved board in the air
DESK_TILES = {"wario": range(7), "mario": range(5)}     # of each row of 16 ($30, $40), those the build recolors


def _pose_names(sheet, frame, zones, width):
    raw = [[0] * width for _ in range(16)]
    for dy, dx, t, f in frame:
        px = TL.decode(sheet[(t - DESK_FIRST) * 16:][:16])
        for y in range(8):
            for x in range(8):
                v = px[y][7 - x if f else x]
                raw[dy + y][dx + x] = v or raw[dy + y][dx + x]

    zones = ["".join(run[0] * int(run[1:]) for run in line.split()) for line in zones]
    assert len(zones) == 16 and all(len(z) == width for z in zones), [len(z) for z in zones]
    out = [[None] * width for _ in range(16)]
    for y in range(16):
        for x in range(width):
            if raw[y][x]:
                n = DESK_ZONES[zones[y][x]][raw[y][x] - 1]
                edge = any(not (0 <= y + dy < 16 and 0 <= x + dx < width) or not raw[y + dy][x + dx]
                           for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                out[y][x] = "ink" if n == "plum" and edge else n

    return out


def desk(side):
    """The figure's tiles: dict(tiles={tile: (OBJ slot, 16 bytes)}, layers={tile: (OBJ slot, 16 bytes)},
    pals={slot: RGB of values 1-3}, cells={pose: the tiles of Wario's map cells})."""
    width = 32 if side == "wario" else 16
    sheet = S.translated()[SHEETS[side]:][:0x200]
    pals = DESK_PALS[side]
    want, cells = {}, {}
    for frame, zones in POSES[side]:
        names = _pose_names(sheet, frame, zones, width)
        if side == "wario":
            for (x, y), n in WARIO_BRIDGE.items():
                assert names[y][x] is None
                names[y][x] = n
            pose = max([t - WARIO_POSE for _, _, t, _ in frame if t in WARIO_SIDES and t not in (0x34, 0x45)],
                       default=0)
            index = [[WARIO_CELL.index(n) if n in WARIO_CELL else 0 for n in row] for row in names]
            cells[pose] = [TL.encode([row[8 * c:8 * c + 8] for row in index[8 * r:8 * r + 8]]) for r, c in WARIO_CELLS]
            names = [[None if n in WARIO_CELL else n for n in row] for row in names]

        for dy, dx, t, f in frame:
            tile = want.setdefault(t, {})
            for y in range(8):
                for x in range(8):
                    n = names[dy + y][dx + (7 - x if f else x)]
                    if n:
                        assert tile.setdefault((y, x), n) == n, (side, hex(t), y, x)

    assert len({tuple(c[:len(WARIO_STILL)]) for c in cells.values()}) <= 1
    want = {t: px for t, px in want.items() if px}
    tiles, layers = {}, {}
    for t, px in sorted(want.items()):
        if t in SINGLE[side]:
            if side == "mario" and t == FIST_TILE:
                fist = {p for p, n in px.items() if n == "cream"}
                assert fist and all(y == FIST_ROW for y, _ in fist)
                layers[t] = (7, TL.encode([[pals[7].index("cream") + 1 if (FIST_ROW, x) in fist else 0
                                            for x in range(8)]]) + bytes(14))
                px = {p: n for p, n in px.items() if p not in fist}
            px = {p: DESK_NEAR.get(n, n) for p, n in px.items()}

        best = None
        for i in pals:
            for j in (None,) + tuple(pals):
                if set(px.values()) <= set(pals[i]) | set(pals[j] if j is not None else ()) and i != j:
                    key = (j is not None, -sum(n in pals[i] for n in px.values()), i)
                    best = min(best, (key, i, j)) if best else (key, i, j)

        assert best, ("a desk tile needs more colors", side, hex(t), sorted(set(px.values())))
        _, i, j = best
        assert j is None or t not in SINGLE[side], (side, hex(t), i, j, sorted(set(px.values())))
        for slot, out, names in ((i, tiles, pals[i]), (j, layers, () if j is None else pals[j])):
            if slot is None:
                continue
            data = TL.encode([[0 if px.get((y, x)) not in names or (out is layers and px[y, x] in pals[i])
                               else names.index(px[y, x]) + 1 for x in range(8)] for y in range(8)])
            out[t] = (slot, data)

    return dict(tiles=tiles, layers=layers, pals={s: tuple(DESK_C[n] for n in p) for s, p in pals.items()}, cells=cells)


def lady_palettes(pose, row):
    """(the map cells' colors, {OBJ slot: colors}) on a row of hers"""
    cell, pals = LADY_CELL, {slot: list(p) for slot, p in LADY_PALS.items()}
    for n, (last, at, *colors) in enumerate(LADY_CHANGES[pose]):
        if row > last:
            pals[LADY_OBJ][at:at + 2] = colors
            if n == 2:
                cell = tuple(LADY_LOW[1] if c == LADY_LOW[0] else c for c in cell)
    return cell, pals


def lady():
    """Her poses, dict(tiles=[the twelve tiles from LADY_TILE on], places=[each sprite's OAM X and attribute])."""
    sheet = S.translated()[SHEETS["mario"]:][:0x200]
    tiles, sprites = [], []
    for down, frame, zones, by_hand, places in LADY_POSES:
        zones = ["".join(run[0] * int(run[1:]) for run in line.split()) for line in zones]
        assert len(zones) == 24 and all(len(z) == 16 for z in zones), [len(z) for z in zones]
        want = {}
        for dy, dx, t, f in frame:
            for y, row in enumerate(TL.decode(sheet[(t - DESK_FIRST) * 16:][:16])):
                for x, v in enumerate(reversed(row) if f else row):
                    if v:
                        want[dx + x, dy + y] = LADY_ZONES[zones[dy + y][dx + x]][v - 1]

        want.update(by_hand)
        cell = {rc: [[0] * 8 for _ in range(8)] for rc in LADY_CELLS}
        obj = [[[0] * 8 for _ in range(8)] for _ in places]
        for (x, y), name in want.items():
            sx, sy = LADY_X + x, LADY_Y + down + y
            rc = (sy // 8, sx // 8)
            cells, pals = lady_palettes(len(tiles), y)
            over = [i for i in (y // 8 * 2, y // 8 * 2 + 1) if i < len(places) and 0 <= x - places[i][0] < 8]
            for n in (name,) + LADY_NEAR.get(name, ()):
                if rc in cell and n in cells:
                    cell[rc][sy % 8][sx % 8] = cells.index(n)
                    break
                i = next((i for i in over if n in pals[places[i][1]]), None)
                if i is not None:
                    obj[i][y % 8][x - places[i][0]] = pals[places[i][1]].index(n) + 1
                    break
            else:
                raise AssertionError(("a pixel of the lady's nothing can show", len(tiles), x, y, name))

        tiles.append([TL.encode(o) for o in obj] + [TL.encode(cell[rc]) for rc in LADY_CELLS])
        sprites.append(bytes(b for x, slot in places for b in (LADY_X + x + 8, 0x08 | slot)))

    assert all(t[:2] == tiles[0][:2] for t in tiles) and [p[0] for p in LADY_POSES] == [0, 1, 0]
    return dict(tiles=tiles, places=sprites)


def moved_tiles(side, collar):
    """{tile: 16 bytes}, the moved copies that go in as second layers; collar: the tile of Wario's collar sprite."""
    rom = S.translated()
    hammer = rom[HAMMER_ROM:][:16]
    out = {}
    for at, tile, rows in ((HAMMER_AT, hammer, HAMMER_DOWN),) + ((COLLAR_AT, collar, COLLAR_DOWN),) * (side == "wario"):
        assert not any(tile[:2 * rows]), (side, hex(at))
        out[at] = tile[2 * rows:] + bytes(2 * rows)
    if side == "wario":
        tile = bytearray(rom[SHEETS[side] + (CORNER_TILE - DESK_FIRST) * 16:][:16])
        for x, y in CORNER_HIDDEN:
            assert tile[2 * y] & tile[2 * y + 1] & 0x80 >> x
            tile[2 * y] &= ~(0x80 >> x)
            tile[2 * y + 1] &= ~(0x80 >> x)
        out[CORNER_AT] = bytes(tile)

    return out


def hammer_behind():
    """{tile: 16 bytes}, the hammer's copies for HAMMER_BEHIND."""
    rom, out = S.translated(), {}
    for t, (at, down) in HAMMER_BEHIND.items():
        tile = bytearray(rom[HAMMER_ROM + (t - HAMMER_TILE) * 16:][2 * down:16] + bytes(2 * down))
        if not down:
            rows = 4 if t >= 0x5C else 2    # (down to the desk's lower edge)
            tile[:2 * rows] = (b & ~(0x80 >> HAMMER_EDGE) for b in tile[:2 * rows])
        out[at] = bytes(tile)
    return out


LID_PAL = 6
LIDS = range(0x7E, 0x83)

# The lady at Mario's desk stands in front of plain paper, so six map cells hold the paper, her outline, hair and skin,
# and the game's six sprites the rest, each moved sideways to its colors (the panel's own tiles draw her legs). A line
# holds six colors that way and she has more, so the line interrupt changes some three times (src/quick.asm LineStat)
LADY_C = dict(paper=0xEAD6B8, ink=DESK_C["dark"], hair=0xB06830, skin=DESK_C["skin"], khaki=0xE8C070,
              darkhair=0x7C4420, red=0xC82830, khakishade=0xB07830, skinshade=0xC07048, cream=DESK_C["cream"],
              creamshade=0xD8C8A0, belt=0x7C4C2C, tan=0xC89860)
LADY_BG, LADY_CELL = 3, ("paper", "ink", "hair", "skin")    # (BG 3 is BG 0's twin on this screen)
LADY_CELLS = [(r, c) for r in (2, 3, 4) for c in (17, 18)]
LADY_X, LADY_Y = 136, 17
LADY_OBJ = 1
LADY_PALS = {LADY_OBJ: ("khaki", "khakishade", "red"), 5: ("white", "leg", "black")}     # (OBJ 5: the digits')

# Per pose, the changes: the last row above each, and two neighbors of OBJ 1's colors from there on (the first one's
# place). With the last one BG 3's hair turns into shaded skin
_FACE = (4, 0, "skinshade", "darkhair")
LADY_CHANGES = [(_FACE, (12, 0, "creamshade", "cream"), (15, 0, "khaki", "belt")),
                (_FACE, (12, 0, "creamshade", "cream"), (14, 0, "tan", "belt")),
                (_FACE, (12, 1, "creamshade", "khakishade"), (15, 0, "khaki", "belt"))]
LADY_LOW = ("hair", "skinshade")

LADY_ZONES = {
    "h": ("khaki", "khakishade", "ink"),    # helmet and shorts
    "a": ("hair", "darkhair", "ink"),
    "f": ("skin", "skinshade", "ink"),
    "c": ("red", "red", "ink"),             # scarf
    "s": ("cream", "creamshade", "ink"),    # shirt
    "b": ("khakishade", "belt", "ink"),
    "t": ("white", "tan", "ink"),
    "o": ("white", "leg", "ink"),
}
LADY_NEAR = {"ink": ("black",)}      # (below her map cells)

_FRINGE = {(x, 5): "hair" for x in range(5, 11)} | {(8, 6): "hair"}
_HEAD = (
    ("h16", "_4 h8 _4", "_3 h10 _3", "_3 h10 _3", "_2 h12 _2")
    + 3 * ("_1 a4 f6 a4 _1",)
    + 2 * ("_2 a3 f6 a3 _2",)
    + ("_2 a4 f4 a4 _2", "_2 a3 c6 a4 _1", "_2 a4 c4 a4 _2")
)

# Her poses: how far down she stands, the game's tiles (y, x, tile, flipped), the zones, pixels colored by
# hand (her fringe, and what the original leaves open: the mouth and the tablet's edge), and her sprites two
# by two, 8 lines each: (x, OBJ slot)
LADY_POSES = [
    (0, [(0, 0, 0x35, 0), (0, 8, 0x36, 0), (8, 0, 0x45, 0), (8, 8, 0x46, 0), (16, 0, 0x47, 0), (16, 8, 0x47, 1)],
     _HEAD + ("_2 a2 s3 c2 s3 a2 _2", "_2 a2 s8 a2 _2", "_2 s12 _2") + 2 * ("_2 f2 b8 f2 _2",) + 2 * ("_2 f2 h8 f2 _2",)
     + ("_2 f12 _2",) + 2 * ("_2 o12 _2",) + ("_16",), _FRINGE,
     ((-2, 1), (6, 1), (-2, 1), (6, 1), (4, 1), (4, 5))),
    (1, [(0, 0, 0x35, 0), (0, 8, 0x36, 0), (8, 0, 0x39, 0), (8, 8, 0x3A, 0), (16, 0, 0x49, 0), (16, 8, 0x4A, 0)],
     _HEAD + ("_2 a2 s3 c2 s3 a2 _2", "_1 a2 s8 a3 _2", "f3 s8 f3 _2", "f2 t6 f5 _3", "t7 f6 _3", "t7 h5 _4", "h13 _3",
              "_4 f8 _4") + 2 * ("_4 o8 _4",) + ("_16",),
     _FRINGE | {(7, 9): "skinshade", (8, 9): "skinshade", (8, 16): "white", (7, 17): "white", (6, 18): "white"},
     ((-2, 1), (6, 1), (-2, 1), (6, 1), (0, 1), (4, 5))),
    (0, [(0, 0, 0x35, 0), (0, 8, 0x36, 0), (8, 0, 0x37, 0), (8, 8, 0x38, 0), (16, 0, 0x48, 1), (16, 8, 0x48, 0)],
     _HEAD + ("_2 a2 s8 a2 _2",) + 2 * ("_2 s12 _2",) + ("_2 f4 b4 f4 _2", "_3 f2 b6 f2 _3") + 2 * ("_4 h8 _4",)
     + ("_4 f8 _4",) + 2 * ("_4 o8 _4",) + ("_16",), _FRINGE,
     ((-2, 1), (6, 1), (-2, 1), (6, 1), (4, 1), (4, 5))),
]

LADY_FIRST = (0x35, 0x39)       # her first tile in the game's list (0x39: the tablet's pose, its rows in another order)
LADY_NONE = 0x42C00             # empty tiles of the game's, for when she isn't there (in the bank of her own)
# her tiles in VRAM bank 1: two sprites that never change, then a pose's other four and its cells
LADY_TILE = 0xDA

TILES = 0xA0                    # the game's sprites there have tiles below this
OBP1 = 0x10                     # the game's palette bit (a Game Boy Color ignores it), so no entry is 0
# the cursor, the letters and the digits; the darker lanes' digits (OBP0) take LANE_PAL ^ 1
LANE_PAL = 5
# the pile and the flying board: no digit is red, no pile holds the darker paper, so on Mario's side those two share a
# palette
RED_PAL = {"mario": 4, "wario": 1}
PUT_OFF_BIT = 0x10              # (in a second layer's attribute, where a Game Boy Color ignores it too)
LANE_ATTR, LID_ATTR = OBP1 | LANE_PAL, OBP1 | LID_PAL


def sprite_table(figure):
    """{tile: OAM attribute} for one player's screen, as an OBP1 sprite (the engine turns bit 0 around for OBP0).

    No entry: Mario's lids, the lady's first tiles, Wario's side tiles, the corner of the board he throws, the hammer's
    right half (its upper tiles beside Wario) and the chisel's head. The engine looks which of the game's two sets of
    lids it has, which pose she or Wario is in, and where the hammer is; the head is brown in OBP0 too."""
    mario = LID_PAL not in figure["pals"]
    red = RED_PAL["mario" if mario else "wario"]
    table = {t: OBP1 | LANE_PAL for t in range(TILES)}
    table.update({t: OBP1 | red for t in range(0x20, 0x24)})
    table.update({t: OBP1 | red ^ 1 for t in (0x20, 0x21)})     # (the pile's half boards are OBP0)
    table[HAMMER_TILE] = table[CHISEL_TILE] = 0
    if mario:
        table.update({t: 0 for t in (*LIDS, *LADY_FIRST)})
    else:
        table.update({t: OBP1 | red for t in BOARD_TILES})
    table.update({t: OBP1 | 0x08 | slot for t, (slot, _) in figure["tiles"].items()})
    if not mario:
        table.update({t: 0 for t in (*WARIO_SIDES, *HAMMER_BEHIND, CORNER_TILE)})
    return table
