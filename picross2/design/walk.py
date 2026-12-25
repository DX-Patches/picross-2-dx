"""Mario's and Wario's walking sprites (maps and rooms), colored pixel by pixel.

The game draws them as 3x3 tiles of 8x8 sprites under OBP0 $D1 (raw 1, 2, 3 show white, light gray,
black). Each pixel of the five frames gets a zone (cap, face, shirt...) and a zone maps the raw
value to a color, so every line stays where the original draws it. Each tile then gets a recolored
copy in VRAM bank 1 and the OBJ palette (1-7) that holds its colors.
"""

import sources as S
import tiles as TL

SHEETS = {"mario": 0x4C000, "wario": 0x4D800}   # their tiles in the ROM, up to the wave after a solved puzzle
WAVE, WAVE_TILES = 0x37, 9

# (dy, dx, tile, x flip): front, back, and the three side steps (flipped for walking left)
FRAMES = [
    [(0, 0, 0x00, 0), (0, 8, 0x01, 0), (0, 16, 0x00, 1), (8, 0, 0x03, 0), (8, 8, 0x11, 0),
     (8, 16, 0x03, 1), (16, 0, 0x13, 0), (16, 8, 0x23, 0), (16, 16, 0x13, 1)],
    [(0, 0, 0x04, 0), (0, 8, 0x05, 0), (0, 16, 0x04, 1), (8, 0, 0x07, 0), (8, 8, 0x15, 0),
     (8, 16, 0x07, 1), (16, 0, 0x17, 0), (16, 8, 0x27, 0), (16, 16, 0x17, 1)],
    [(0, 0, 0x08, 0), (0, 8, 0x09, 0), (0, 16, 0x0A, 0), (8, 0, 0x18, 0), (8, 8, 0x19, 0),
     (8, 16, 0x1A, 0), (16, 0, 0x28, 0), (16, 8, 0x29, 0), (16, 16, 0x2A, 0)],
    [(0, 0, 0x08, 0), (0, 8, 0x09, 0), (0, 16, 0x0A, 0), (8, 0, 0x18, 0), (8, 8, 0x1D, 0),
     (8, 16, 0x1A, 0), (16, 0, 0x0B, 0), (16, 8, 0x0C, 0), (16, 16, 0x0D, 0)],
    [(0, 0, 0x08, 0), (0, 8, 0x09, 0), (0, 16, 0x0A, 0), (8, 0, 0x2E, 0), (8, 8, 0x1C, 0),
     (8, 16, 0x1A, 0), (16, 0, 0x2B, 0), (16, 8, 0x2C, 0), (16, 16, 0x2D, 0)],
]


def load_sheet(who):
    return S.translated()[SHEETS[who]:][:(WAVE + WAVE_TILES) * 16]


def tile_raw(sheet, t):
    return TL.decode(sheet[t * 16:t * 16 + 16])


def frame_raw(sheet, fr):
    img = [[0] * 24 for _ in range(24)]
    for dy, dx, t, f in fr:
        px = tile_raw(sheet, t)
        for y in range(8):
            for x in range(8):
                img[dy + y][dx + x] = px[y][7 - x if f else x]
    return img


C = {
    "ink": 0x181830, "white": 0xF8F4E0, "glove2": 0xC8C0D8,
    "yellow": 0xF8D830, "tan": 0xD0A048, "skin": 0xF0B080, "skinshade": 0xC07048,
    "pink": 0xF08098, "rose": 0xC84868, "lilac": 0xA080D8, "purple": 0x7038B0, "plum": 0x502878,
}

# zone -> color names for raw 1 (white), 2 (light gray), 3 (black)
ZONE_COLORS = {
    "c": ("yellow", "tan", "ink"),        # cap
    "s": ("yellow", "tan", "ink"),        # shirt and sleeves
    "y": ("white", "yellow", "ink"),      # the shirt's chest, lit
    "f": ("skin", "skinshade", "ink"),    # face
    "n": ("pink", "rose", "ink"),         # nose
    "e": ("white", "white", "ink"),       # eyes
    "t": ("white", "white", "ink"),       # teeth
    "g": ("white", "glove2", "ink"),      # gloves
    "o": ("lilac", "purple", "plum"),     # overalls (black fill is plum; the outline stays ink)
    "p": ("lilac", "purple", "ink"),      # the overalls' back: straps and patch
    "X": ("white", "yellow", "plum"),     # side steps' lower body: fist, sleeve, overalls
}


def frame_colors(sheet, fr, zones):
    """24x24 color names (None = transparent). An overalls' black pixel on the figure's edge is ink."""
    raw = frame_raw(sheet, fr)
    out = [[None] * 24 for _ in range(24)]
    for y in range(24):
        for x in range(24):
            v = raw[y][x]
            if not v:
                continue
            z = zones[y][x]
            assert z != "_", (y, x)
            name = ZONE_COLORS[z][v - 1]
            if z in "oX" and v == 3:
                edge = any(not (0 <= y + dy < 24 and 0 <= x + dx < 24) or raw[y + dy][x + dx] == 0
                           for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if edge:
                    name = "ink"
            out[y][x] = name

    return out


def spans(text):
    """'_5 s2 c10 s2 _5' -> '_____ssccccccccccss_____'"""
    row = "".join(tok[0] * int(tok[1:]) for tok in text.split())
    assert len(row) == 24, text
    return row


# Wario's zones per frame: c cap, s shirt and sleeves, f face, n nose, e eyes, t teeth, g gloves,
# o overalls, _ transparent
WARIO_ZONES = [[spans(r) for r in fr] for fr in (
    ("_9 c6 _9", "_8 c8 _8", "_7 c10 _7", "_6 c12 _6", "_5 s2 c10 s2 _5", "_4 s3 c10 s3 _4",
     "_3 s4 c10 s4 _3", "_3 s4 c10 s4 _3", "_4 s2 f12 s2 _4", "_4 s2 f12 s2 _4",
     "_5 s1 f2 e2 n4 e2 f2 s1 _5", "_4 s2 f4 n4 f4 s2 _4", "_3 s4 f4 n2 f4 s4 _3",
     "_2 s4 f12 s4 _2", "_2 s4 f4 t4 f4 s4 _2", "_1 g4 s1 f12 s1 g4 _1",
     "_1 g4 s2 f3 t4 f3 s2 g4 _1", "_1 g4 s3 f8 s3 g4 _1", "_2 g4 s1 y10 s1 g4 _2", "_3 s2 y14 s2 _3",
     "_3 s2 y3 o8 y3 s2 _3", "_4 o16 _4", "_5 o14 _5", "_7 o10 _7"),
    ("_9 c6 _9", "_8 c8 _8", "_6 c12 _6", "_5 s2 c10 s2 _5", "_5 s2 c10 s2 _5", "_4 s3 c10 s3 _4",
     "_3 s4 c10 s4 _3", "_3 s4 c10 s4 _3", "_4 s4 c8 s4 _4", "_5 s3 f8 s3 _5",
     "_4 s5 f6 s5 _4", "_3 s18 _3", "_2 s20 _2", "_2 s6 p8 s6 _2", "_1 g5 s1 p10 s1 g5 _1",
     "_1 g4 s3 p8 s3 g4 _1", "_2 g3 s3 p8 s3 g3 _2", "_3 o18 _3", "_3 o18 _3", "_3 o18 _3",
     "_3 o18 _3", "_4 o16 _4", "_5 o14 _5", "_7 o10 _7"),
    ("_10 c5 _9", "_8 c8 _8", "_7 c10 _7", "_6 s1 c10 s1 _6", "_5 s2 c10 s2 _5",
     "_5 s2 c10 s2 _5", "_5 s2 c10 s2 _5", "_5 s2 c10 s2 _5", "_4 s4 f8 s4 _4", "_4 s4 f8 s4 _4",
     "_4 s4 f8 s3 _5", "_5 s3 f8 s3 _5", "_6 s2 f8 s4 _4", "_5 s3 f8 s4 _4", "_5 s3 f8 s4 _4",
     "_4 s4 f8 s4 _4", "_3 X18 _3", "_3 X18 _3", "_3 X18 _3", "_3 X18 _3", "_4 X16 _4",
     "_5 X14 _5", "_7 X10 _7", "_24"),
    ("_10 c5 _9", "_8 c8 _8", "_7 c10 _7", "_6 s1 c10 s1 _6", "_5 s2 c10 s2 _5",
     "_5 s2 c10 s2 _5", "_5 s2 c10 s2 _5", "_5 s2 c10 s2 _5", "_4 s4 f8 s4 _4", "_4 s4 f8 s4 _4",
     "_4 s4 f8 s3 _5", "_5 s3 f8 s3 _5", "_6 s2 f8 s4 _4", "_5 s3 f8 s4 _4", "_5 s3 f8 s4 _4",
     "_4 s4 f8 s4 _4", "_3 X18 _3", "_3 X18 _3", "_3 X18 _3", "_3 X18 _3", "_4 X16 _4",
     "_5 X14 _5", "_7 X10 _7", "_24"),
    ("_10 c5 _9", "_8 c8 _8", "_7 c10 _7", "_6 s1 c10 s1 _6", "_5 s2 c10 s2 _5",
     "_5 s2 c10 s2 _5", "_5 s2 c10 s2 _5", "_5 s2 c10 s2 _5", "_4 s4 f8 s4 _4", "_4 s4 f8 s4 _4",
     "_4 s4 f8 s3 _5", "_5 s3 f8 s3 _5", "_6 s2 f8 s4 _4", "_5 s3 f8 s4 _4", "_5 s3 f8 s4 _4",
     "_5 s3 f8 s4 _4", "_4 X16 _4", "_3 X18 _3", "_3 X18 _3", "_3 X18 _3", "_3 X18 _3",
     "_4 X16 _4", "_5 X14 _5", "_7 X10 _7"),
    # facing the camera on the map, his left glove raised and the right arm hanging, its glove at
    # his hip in light gray
    ("_9 c6 _9", "_8 c8 _8", "_7 c10 _7", "_6 c12 _6", "_5 s2 c10 s2 _5", "_4 s3 c10 s3 _4",
     "_3 s4 c10 s4 _3", "_3 s4 c10 s4 _3", "_4 s2 f12 s2 _4", "_4 s2 f12 s2 _4",
     "_5 s1 f2 e2 n4 e2 f2 s2 _4", "_4 s2 f4 n4 f4 s3 _3", "_3 s4 f4 n2 f4 s5 _2",
     "_2 s4 f12 s4 _2", "_2 g4 f4 t4 f4 s5 _1", "_1 g4 s1 f12 s5 _1",
     "_1 g4 s2 f3 t4 f3 s6 _1", "_1 g4 s3 f8 s5 _3", "_2 g4 s1 y10 s4 _3", "_3 s2 y11 g5 _3",
     "_4 o12 g5 _3", "_5 o12 g4 _3", "_7 o13 _4", "_24"),
    # the first steps walking up: his back, the right arm swung down with its glove at his hip
    ("_9 c6 _9", "_8 c8 _8", "_6 c12 _6", "_5 s2 c10 s2 _5", "_5 s2 c10 s2 _5", "_4 s3 c10 s3 _4",
     "_3 s4 c10 s4 _3", "_3 s4 c10 s4 _3", "_4 s4 c8 s4 _4", "_5 s3 f8 s3 _5",
     "_4 s5 f6 s5 _4", "_3 s18 _3", "_2 s20 _2", "_2 s6 p8 s6 _2", "_1 g5 s1 p10 s1 g5 _1",
     "_1 g4 s3 p8 s3 g4 _1", "_2 g3 s3 p8 s3 g3 _2", "_2 o20 _2", "_3 o19 _2", "_3 o13 g5 _3",
     "_4 o12 g5 _3", "_5 o11 g5 _3", "_7 o13 _4", "_24"),
    # the wave after a solved puzzle: his chin up, his left glove raised
    ("_9 c6 _9", "_8 c8 _8", "_7 c10 _7", "_7 c10 _2 g2 _3", "_6 c12 g4 _2", "_5 c4 f6 c3 g4 _2",
     "_4 c6 f4 c4 g4 _2", "_3 s4 f1 e2 n4 e2 f1 g6 _1", "_3 s4 f1 e2 n4 e2 f1 g7", "_4 s3 f3 n4 f3 g7",
     "_5 s2 f3 n4 f3 g7", "_4 s3 f2 t6 f2 g7", "_3 s4 f2 t6 f2 s6 _1", "_2 s4 f12 s4 _2",
     "_2 s4 f12 s3 _3", "_1 g4 s1 f12 s2 _4", "_1 g4 s2 f3 t4 f3 s4 _3", "_1 g4 s3 f8 s5 _3",
     "_2 g4 s1 y10 s4 _3", "_3 s2 y14 s2 _3", "_3 s2 y3 o8 y3 s2 _3", "_4 o16 _4", "_5 o14 _5", "_7 o10 _7"),
)]


def tile_colors(who, zones, frames):
    """{tile: {(y, x): color name}} over every frame (x in the tile's own unflipped order)."""
    sheet = load_sheet(who)
    tiles = {}
    for fi, fr in enumerate(frames):
        cols = frame_colors(sheet, fr, zones[fi])
        for dy, dx, t, f in fr:
            px = tiles.setdefault(t, {})
            for y in range(8):
                for x in range(8):
                    c = cols[dy + y][dx + x]
                    if c is not None:
                        key = (y, 7 - x if f else x)
                        assert px.get(key, c) == c, (who, hex(t), key, px[key], c)
                        px[key] = c
    return tiles


# OBJ palettes 1-7 on Wario's walking screens, by color name for pixel values 1, 2, 3 (OBJ 5: his gloves with
# their light gray and a sleeve, which the wave's raised hand shows beside his cheek)
WARIO_PALS = [("yellow", "tan", "ink"), ("skin", "skinshade", "ink"), ("white", "pink", "rose"),
              ("lilac", "purple", "tan"), ("white", "tan", "glove2"), ("yellow", "plum", "ink"),
              ("white", "skin", "skinshade")]
# No palette pair holds the up-start frame's white glove, ink outline and purple overalls together
# (a ninth palette would): there the overalls' light band ends in their fill (8 px, 4 frames a move)
WARIO_NEAR = {0x24: {"purple": "plum"}, 0x26: {"purple": "plum"}}
LAYER = 0x80  # in the credits, a tile's second layer is tile + $80 in VRAM bank 1


def assign(tiles, pals):
    """{tile: (base palette, overlay palette or None)}: the pair that shows every color, one
    palette when it can, else the base holding the most pixels."""
    from collections import Counter
    out = {}
    for t, px in tiles.items():
        cn = Counter(px.values())
        best = None
        for i, p in enumerate(pals):
            for j in [None] + list(range(len(pals))):
                if j == i:
                    continue
                shown = set(p) | (set(pals[j]) if j is not None else set())
                if not set(cn) <= shown:
                    continue
                key = (j is not None, -sum(n for c, n in cn.items() if c in p))
                if best is None or key < best[0]:
                    best = (key, i, j)

        assert best, ("no palette pair shows tile", hex(t), dict(cn))
        out[t] = (best[1], best[2])

    return out


def build_wario():
    """Bank-1 tiles (base layers; second layers), {tile: OAM table value},
    {tile: second layer's attribute}, and the OBJ 1-7 palettes as RGB (pixel values 1-3)."""
    pals = WARIO_PALS
    tiles = tile_colors("wario", WARIO_ZONES, MARIO_FRAMES)
    for t, sub in WARIO_NEAR.items():
        tiles[t] = {k: sub.get(c, c) for k, c in tiles[t].items()}
    pick = assign(tiles, pals)
    data = bytearray(0x40 * 16)
    layers = bytearray(0x40 * 16)
    table, overlay = {}, {}
    for t, (i, j) in pick.items():
        base = [[0] * 8 for _ in range(8)]
        over = [[0] * 8 for _ in range(8)]
        for (y, x), c in tiles[t].items():
            if c in pals[i]:
                base[y][x] = pals[i].index(c) + 1
            else:
                over[y][x] = pals[j].index(c) + 1
        data[t * 16:t * 16 + 16] = TL.encode(base)
        table[t] = 0x08 | (i + 1)
        if j is not None:
            layers[t * 16:t * 16 + 16] = TL.encode(over)
            overlay[t] = 0x08 | (j + 1)

    rgb = [tuple(C[n] for n in p) for p in pals]
    return bytes(data), bytes(layers), table, overlay, rgb


# Mario walking: his helmet and clothes in ivory and khaki (OBJ 1 and 3), his face in skin and its shade (OBJ 2; the
# themes' MARIO_OBJ, which his tiles' raw values index), in two layers like Wario's. Three more frames: a hand raised on
# the map, the first steps of walking up, and the wave.
MARIO_FRAMES = FRAMES + [
    [(0, 0, 0x00, 0), (0, 8, 0x01, 0), (0, 16, 0x00, 1), (8, 0, 0x10, 0), (8, 8, 0x11, 0), (8, 16, 0x12, 0),
     (16, 0, 0x20, 0), (16, 8, 0x21, 0), (16, 16, 0x22, 0)],
    [(0, 0, 0x04, 0), (0, 8, 0x05, 0), (0, 16, 0x04, 1), (8, 0, 0x14, 0), (8, 8, 0x15, 0), (8, 16, 0x16, 0),
     (16, 0, 0x24, 0), (16, 8, 0x25, 0), (16, 16, 0x26, 0)],
    [(8 * (i // 3), 8 * (i % 3), WAVE + i, 0) for i in range(WAVE_TILES)],
]

# Per frame, (x, y) seeds of his face: each names the 4-connected region of light pixels around it
# (eyes, nose, cheeks, ears, mouth). Every other light pixel is helmet or clothes.
_FRONT_FACE = [(6, 9), (17, 9), (8, 11), (11, 11), (15, 11), (7, 14), (16, 14), (8, 15), (11, 15), (15, 15)]
_SIDE_FACE = [(14, 8), (12, 9), (17, 9), (14, 10)]
_WAVE_FACE = [(8, 7), (11, 7), (14, 7), (6, 8), (16, 10), (8, 12), (13, 12), (9, 13), (7, 13), (16, 13), (10, 15),
              (11, 16)]
MARIO_FACE = [_FRONT_FACE, [], _SIDE_FACE, _SIDE_FACE, _SIDE_FACE, _FRONT_FACE, [], _WAVE_FACE]
MARIO_SLOT = {"h": 1, "f": 2}   # OBJ 1 helmet and clothes, OBJ 2 face

# OvlAttr is one page for every two-layer screen: each looks a sprite's tile up at tile + its offset (hOvlAdd). These
# keep every screen's other sprites off the others' entries (build.py checks that)
WALK_OVL, MARIO_OVL = 0x00, 0x4A


def light_regions(img, seeds):
    """The 4-connected regions of light (raw 1 or 2) pixels holding the seeds."""
    H, W = len(img), len(img[0])
    out = set()
    for sx, sy in seeds:
        assert img[sy][sx] in (1, 2), ("seed on a dark pixel", sx, sy)
        stack = [(sx, sy)]
        out.add((sx, sy))
        while stack:
            x, y = stack.pop()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in out and img[ny][nx] in (1, 2):
                    out.add((nx, ny))
                    stack.append((nx, ny))
    return out


def two_groups(tiles):
    """{tile: {(y, x): (raw, group)}} -> bank-1 base and second-layer tiles (raw values kept),
    {tile: base slot}, {tile: second slot}. Raw 3 (dark brown in both) goes with the base."""
    from collections import Counter
    data, layers, table, overlay = {}, {}, {}, {}
    for t, px in tiles.items():
        n = Counter(g for v, g in px.values() if g)
        base = max(n, key=lambda g: (n[g], g == "h")) if n else "h"
        other = [g for g in n if g != base]
        b = [[0] * 8 for _ in range(8)]
        o = [[0] * 8 for _ in range(8)]
        for (y, x), (v, g) in px.items():
            (o if g and g != base else b)[y][x] = v
        data[t] = TL.encode(b)
        table[t] = MARIO_SLOT[base]
        if other:
            layers[t] = TL.encode(o)
            overlay[t] = MARIO_SLOT[other[0]]

    return data, layers, table, overlay


def mario_tiles():
    """{tile: {(y, x): (raw, 'h' | 'f' | None)}} over every walking frame (None: dark brown)."""
    sheet = load_sheet("mario")
    tiles = {}
    for fr, seeds in zip(MARIO_FRAMES, MARIO_FACE):
        img = frame_raw(sheet, fr)
        face = light_regions(img, seeds)
        for dy, dx, t, f in fr:
            px = tiles.setdefault(t, {})
            for y in range(8):
                for x in range(8):
                    v = img[dy + y][dx + x]
                    if not v:
                        continue
                    g = None if v == 3 else "f" if (dx + x, dy + y) in face else "h"
                    key = (y, 7 - x if f else x)
                    assert px.get(key, (v, g)) == (v, g), ("mario tile", hex(t), key, px[key], (v, g))
                    px[key] = (v, g)

    return tiles


def build_mario():
    """Bank-1 tiles for $00-$3F (base layers; second layers), {tile: OAM table
    value}, {tile: second layer's attribute}."""
    data, layers, table, overlay = two_groups(mario_tiles())
    base, second = bytearray(0x40 * 16), bytearray(0x40 * 16)
    for t, b in data.items():
        base[t * 16:t * 16 + 16] = b
    for t, b in layers.items():
        second[t * 16:t * 16 + 16] = b
    return (bytes(base), bytes(second), {t: 0x08 | s for t, s in table.items()},
            {t: 0x08 | s for t, s in overlay.items()})


# Wario in his staff credits (screens $1E-$22): 2x3 tiles, $5x the head row, $6x the middle, $7x the legs, in frames 32
# wide with the body at x 8. The front and back views add arm tiles ($5F/$6F) at both sides, and the dojo scene shows
# his back with the right fist raised ($6A/$6B, $7A, $7B/$7C).
CRED_SHEETS = {"mario": 0x78500, "wario": 0x78200}  # the tiles from $50 on in the ROM
CRED_W = 32
_ARMS = [(8, 0, 0x5F, 0), (16, 0, 0x6F, 0), (8, 24, 0x5F, 1), (16, 24, 0x6F, 1)]


def _body(tiles):
    return [(dy, 8 + dx, t + 16 * row, f) for row, dy in enumerate((0, 8, 16)) for dx, t, f in tiles]


_BACK = _body(((0, 0x57, 0), (8, 0x57, 1))) + _ARMS
CRED_FRAMES = [_body(((0, 0x50, 0), (8, 0x51, 0))), _body(((0, 0x52, 0), (8, 0x53, 0))),
               _body(((0, 0x54, 0), (8, 0x55, 0))), _body(((0, 0x56, 0), (8, 0x56, 1))) + _ARMS,
               _BACK, _body(((0, 0x58, 0), (8, 0x59, 0)))]
for _mid, _fist in ((0x6A, 0x7B), (0x6B, 0x7C)):
    CRED_FRAMES.append([(dy, dx, {(8, 16): _mid, (16, 16): 0x7A, (8, 24): _fist}.get((dy, dx), t),
                         0 if (dy, dx) in ((8, 16), (16, 16), (8, 24)) else f)
                        for dy, dx, t, f in _BACK if (dy, dx) != (16, 24)])
# his last scene: looking away to the left, his raised hand at his cap ($5B/$5C, $6C and $7B with the dojo's legs). $5C
# may take two layers only: in the scene's last frame with this pose, the chaser's sprites leave room for no more
CRED_FRAMES.append([(0, 8, 0x59, 1), (0, 16, 0x58, 1), (8, 0, 0x6C, 0), (8, 8, 0x5B, 0), (8, 16, 0x5C, 0),
                    (8, 24, 0x7B, 0), (16, 0, 0x6F, 0), (16, 8, 0x77, 0), (16, 16, 0x7A, 0)])

ZONE_COLORS["P"] = ("white", "pink", "ink")      # a nose the original draws light gray
ZONE_COLORS["h"] = ZONE_COLORS["g"]              # gloves (the credits' rules use g for gray)
ZONE_COLORS["q"] = ("lilac", "purple", "ink")    # the credits' overalls: black is ink (no room for plum)

# OBJ palettes for the credits; slot 4 stays STAGE CLEAR!!'s (theme 17). Two of them hold most tiles, and the
# face tiles with more colors take a third layer, so every pixel has its own color
CRED_PALS = [("ink", "yellow", "white"), ("tan", "skinshade", "purple"), ("tan", "skin", "pink"),
             ("ink", "yellow", "skin"), ("ink", "white", "glove2"), ("tan", "purple", "lilac")]
CRED_SLOTS = (1, 2, 3, 5, 6, 7)
CRED_LAYERS = (LAYER, 0x50)  # second and third layers: the tile plus these, in VRAM bank 1
CRED_TWO = (0x5C,)           # tiles whose lines have no room for a third layer
CRED_MORE = 0x10             # in a second layer's attribute (a bit a Game Boy Color ignores): a third one follows


def _mirror(rules):
    return rules + [(z, 15 - x1, y0, 15 - x0, y1, only) for z, x0, y0, x1, y1, only in rules]


def _shift(rules):
    """Body rules (x 0-15) in the 32-wide frame."""
    return [(z, x0 + 8, y0, x1 + 8, y1, only) for z, x0, y0, x1, y1, only in rules]


def _flip(rules):
    return [(z, 15 - x1, y0, 15 - x0, y1, only) for z, x0, y0, x1, y1, only in rules]


# per frame: (zone, x0, y0, x1, y1, raw values or None), later rules win; W/g = raw 1/2. The cap's brim slopes down
# from the front to the back of his head in the side views, and turns up at both ends in the front and back views; his
# chin under the mustache is skin
_SIDE = [("c", 0, 0, 15, 5, None), ("f", 0, 6, 15, 12, None), ("c", 0, 6, 3, 6, None), ("c", 0, 7, 2, 7, None),
         ("c", 0, 8, 3, 8, (3,)), ("e", 9, 6, 10, 7, (1,)), ("P", 11, 8, 13, 10, (2,)),
         ("o", 0, 13, 15, 23, None), ("s", 0, 13, 8, 16, None), ("s", 9, 13, 14, 16, None),
         ("h", 4, 17, 8, 19, (1, 2))]
# the arm tiles beside the body: glove white and its ink outline
_ARM_RULES = [("h", 0, 8, 7, 23, None), ("h", 24, 8, 31, 23, None)]
_BACK_RULES = _shift(_mirror([("c", 0, 0, 7, 9, None), ("f", 0, 8, 1, 10, None), ("f", 0, 10, 7, 12, None),
                              ("o", 0, 13, 7, 23, None), ("s", 0, 13, 2, 16, None), ("h", 0, 17, 1, 20, (1,)),
                              ("s", 5, 14, 7, 15, (1,))])) + _ARM_RULES
# the head turned away to the right
_AWAY = [("c", 0, 0, 15, 9, None), ("f", 10, 9, 11, 9, None), ("e", 12, 8, 12, 8, (1,)), ("f", 0, 10, 15, 12, None),
         ("P", 13, 9, 15, 10, (2,))]
# the dojo: the raised right arm's sleeve (x 22-23, rows 11-13) and fist (x 24-26, rows 8-12)
_DOJO_RULES = _BACK_RULES + [("s", 22, 11, 23, 13, (1, 2)), ("h", 24, 8, 27, 13, None)]
CRED_RULES = [
    _shift(_SIDE),
    _shift([(z, x0, y0 + 1, x1, y1 + 1, o) for z, x0, y0, x1, y1, o in _SIDE if y1 < 17]
           + [("o", 0, 14, 15, 23, None), ("s", 0, 14, 3, 17, None), ("s", 4, 14, 8, 18, None),
              ("s", 9, 14, 14, 17, None), ("h", 5, 19, 9, 21, (1,))]),
    _shift([("c", 0, 0, 15, 5, None), ("f", 0, 6, 15, 12, None), ("c", 0, 6, 5, 6, None), ("e", 8, 6, 11, 7, (1,)),
            ("P", 10, 8, 13, 10, (2,)), ("o", 0, 13, 15, 23, None),
            ("s", 5, 13, 12, 15, (1,)), ("s", 1, 13, 4, 16, None), ("h", 1, 17, 4, 19, (1, 2)),
            ("s", 13, 13, 15, 16, None), ("h", 13, 17, 15, 19, (1, 2))]),
    _shift(_mirror([("c", 0, 0, 7, 5, None), ("f", 0, 6, 7, 12, None), ("c", 0, 6, 2, 6, None),
                    ("e", 4, 6, 5, 7, (1,)), ("P", 6, 8, 7, 10, (2,)),
                    ("o", 0, 13, 7, 23, None), ("s", 0, 13, 2, 16, None), ("h", 0, 17, 1, 20, (1,)),
                    ("s", 5, 14, 7, 15, (1,))]))
    + _ARM_RULES,
    _BACK_RULES,
    _shift(_AWAY + [("o", 0, 13, 15, 23, None),
                    ("s", 4, 14, 6, 15, (1,)), ("s", 9, 13, 14, 16, None), ("h", 12, 17, 15, 19, (1, 2))]),
    _DOJO_RULES,
    _DOJO_RULES,
    _DOJO_RULES + _shift(_flip(_AWAY)) + [("s", 22, 11, 23, 13, None), ("e", 23, 9, 23, 10, None)],
]


def cred_raw(sheet, fr):
    raw = [[0] * CRED_W for _ in range(24)]
    for dy, dx, t, f in fr:
        px = tile_raw(sheet, t - 0x50)
        for y in range(8):
            for x in range(8):
                if px[y][7 - x if f else x]:
                    raw[dy + y][dx + x] = px[y][7 - x if f else x]
    return raw


def cred_zones(sheet):
    """Per credits frame, 24 rows of CRED_W zone letters ('_' transparent)."""
    out = []
    for fr, rules in zip(CRED_FRAMES, CRED_RULES):
        raw = cred_raw(sheet, fr)
        z = [["_"] * CRED_W for _ in range(24)]
        for zone, x0, y0, x1, y1, only in rules:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if raw[y][x] and (only is None or raw[y][x] in only):
                        z[y][x] = zone
        for y in range(24):
            for x in range(CRED_W):
                assert (z[y][x] == "_") == (raw[y][x] == 0), ("credits zone", len(out), x, y)
        out.append(["".join(r) for r in z])
    return out


# Mario in his staff credits (screens $19-$1D): the same six frames from his own tiles, with face
# seeds as for his walking frames (face, ears, neck). The round shape behind him on rows 10-12 is the end of the roll
# on his back, whole in the back view on the same rows: khaki like it, not an ear
_CRED_SIDE = [(14, 10), (13, 13)]
CRED_MARIO_FACE = [_CRED_SIDE, [(x, y + 1) for x, y in _CRED_SIDE], [(16, 6), (18, 6), (12, 13)],
                   [(13, 6), (15, 6), (10, 8), (21, 8), (11, 9), (20, 9), (12, 11), (19, 11), (13, 12), (11, 13),
                    (20, 13)], [], [(19, 9)]]


# Mario's surprise in his last scene (screen $1D; 2x4 tiles, tile numbers no other credits screen shows): his helmet
# in the air, his hair bare. The bar under his hair is his wide eye, white like the helmet's ivory
SURPRISE_FRAME = [(dy, dx, t + dx // 8, 0) for dy, t in ((0, 0x06), (8, 0x16), (16, 0x08), (24, 0x18)) for dx in (0, 8)]
SURPRISE_SHEET = 0x78000        # tile $00 of his last scene in the ROM
SURPRISE_FACE = [(10, 12), (9, 14), (4, 16), (6, 15), (7, 17), (9, 20), (9, 16)]


def surprise_tiles():
    """{tile: {(y, x): (raw, 'h' | 'f' | None)}} for it."""
    sheet = S.translated()[SURPRISE_SHEET:][:0x200]
    img = [[0] * 16 for _ in range(32)]
    for dy, dx, t, _ in SURPRISE_FRAME:
        for y, row in enumerate(tile_raw(sheet, t)):
            img[dy + y][dx:dx + 8] = row
    face = light_regions(img, SURPRISE_FACE)
    return {t: {(y, x): (v, None if v == 3 else "f" if (dx + x, dy + y) in face else "h")
                for y in range(8) for x in range(8) for v in (img[dy + y][dx + x],) if v}
            for dy, dx, t, _ in SURPRISE_FRAME}


# The night scene's smallest star has the number of a Wario tile ($5C), so it comes from VRAM bank 1 too: one pixel
# in the scenes' white, raw 3 of a slot where Mario's tiles draw no outline
STAR, STAR_PIXEL = 0x5C, (2, 2)


def cred_mario_tiles():
    """{tile: {(y, x): (raw, 'h' | 'f' | None)}} over Mario's credits frames."""
    sheet = S.translated()[CRED_SHEETS["mario"]:][:0x300]
    tiles = {}
    for fr, seeds in zip(CRED_FRAMES, CRED_MARIO_FACE):
        img = cred_raw(sheet, fr)
        face = light_regions(img, seeds)
        for dy, dx, t, f in fr:
            px = tiles.setdefault(t, {})
            for y in range(8):
                for x in range(8):
                    v = img[dy + y][dx + x]
                    if not v:
                        continue
                    g = None if v == 3 else "f" if (dx + x, dy + y) in face else "h"
                    key = (y, 7 - x if f else x)
                    assert px.get(key, (v, g)) == (v, g), ("mario credits tile", hex(t), key, px[key], (v, g))
                    px[key] = (v, g)

    return tiles


def build_cred():
    """Both brothers' credits share one table: a tile takes the same slots for its layers for
    each, each with his own tiles in VRAM bank 1 and his own palettes in those slots (theme 17
    Wario's, theme 18 Mario's). Returns a dict:
      table: {tile: OAM table value}, overlay: {tile + CRED_LAYERS[n]: attribute} (CRED_MORE set
      where a third layer follows), rgb: Wario's OBJ palettes, groups: Mario's {slot: 'h' | 'f'}
      (MARIO_OBJ's helmet and clothes, or face), star: the slot whose raw 3 is the star's white,
      wario, mario: {VRAM bank-1 tile: 16 bytes}, every layer's."""
    sheet = S.translated()[CRED_SHEETS["wario"]:][:0x300]
    zones = cred_zones(sheet)
    tiles = {}
    for fi, fr in enumerate(CRED_FRAMES):
        raw = cred_raw(sheet, fr)
        names = [[None] * CRED_W for _ in range(24)]
        for y in range(24):
            for x in range(CRED_W):
                v = raw[y][x]
                if v:
                    z = zones[fi][y][x]
                    names[y][x] = ZONE_COLORS["q" if z == "o" else z][v - 1]

        for dy, dx, t, f in fr:
            px = tiles.setdefault(t, {})
            for y in range(8):
                for x in range(8):
                    c = names[dy + y][dx + x]
                    if c is not None:
                        key = (y, 7 - x if f else x)
                        assert px.get(key, c) == c, ("credits tile", hex(t), key, px[key], c)
                        px[key] = c

    mtiles = {**cred_mario_tiles(), **surprise_tiles()}
    from collections import Counter
    from itertools import permutations, product
    count = {t: Counter(px.values()) for t, px in tiles.items()}
    mneed = {t: {g for v, g in px.values() if g} or {"h"} for t, px in mtiles.items()}
    n = len(CRED_PALS)

    # per tile, the slots that show all of Wario's colors, the ones that hold the most of his pixels first
    fits = {t: sorted((c for size in range(1, 3 if t in CRED_TWO else 4) for c in permutations(range(n), size)
                       if set(count.get(t, ())) <= {a for i in c for a in CRED_PALS[i]}),
                      key=lambda c: (len(c), [-sum(count[t][a] for a in CRED_PALS[i]) if t in count else 0 for i in c]))
            for t in set(tiles) | set(mtiles)}
    best = None

    # Mario's palette in each slot (theme 18's others, CONFIG and STAGE CLEAR!!, show no sprite from these slots); his
    # third layers stay blank
    for groups in product("hf", repeat=n):
        pick = {t: next((c for c in cs if mneed.get(t, set()) <= {groups[i] for i in c[:2]}), None)
                for t, cs in fits.items()}
        if None not in pick.values():
            total = sum(len(p) for p in pick.values())
            if best is None or total < best[0]:
                best = (total, groups, pick)

    _, groups, pick = best
    table, overlay, wario, mario = {}, {}, {}, {}
    outlined = set()

    def put(out, t, slots, index):
        """The tile's layers: index(k) gives {(y, x): pixel value} of the layer in the k-th slot."""
        for k in range(len(slots)):
            grid = [[0] * 8 for _ in range(8)]
            for (y, x), v in index(k).items():
                grid[y][x] = v
            out[(t + (0, *CRED_LAYERS)[k]) & 0xFF] = TL.encode(grid)

    for t, slots in pick.items():
        if t in tiles:
            own = {c: next(k for k, i in enumerate(slots) if c in CRED_PALS[i]) for c in count[t]}
            put(wario, t, slots, lambda k: {yx: CRED_PALS[slots[k]].index(c) + 1
                                            for yx, c in tiles[t].items() if own[c] == k})
        if t in mtiles:
            mine = {g: next(k for k, i in enumerate(slots) if groups[i] == g) for g in mneed[t]}
            mine[None] = min(mine.values())     # his outline: the same brown in both of his palettes
            outlined.add(slots[mine[None]])
            put(mario, t, slots, lambda k: {yx: v for yx, (v, g) in mtiles[t].items() if mine[g] == k})
        table[t] = 0x08 | CRED_SLOTS[slots[0]]
        for k, i in enumerate(slots[1:]):
            more = CRED_MORE if k == 0 and len(slots) == 3 else 0
            overlay[(t + CRED_LAYERS[k]) & 0xFF] = 0x08 | more | CRED_SLOTS[i]

    star = next(i for i in pick[STAR] if i not in outlined)
    put(mario, STAR, pick[STAR], lambda k: {STAR_PIXEL: 3} if pick[STAR][k] == star else {})
    return dict(table=table, overlay=overlay, wario=wario, mario=mario,
                rgb={slot: tuple(C[a] for a in p) for slot, p in zip(CRED_SLOTS, CRED_PALS)},
                groups=dict(zip(CRED_SLOTS, groups)), star=CRED_SLOTS[star])


# "END" on the wall of Wario's last scene (screen $22): background tiles $00 and $01, at map row 15. The original
# smooths the letters with light gray (raw 0); here every pixel of theirs is black, but for the four in END_GAPS that
# would close the E's upper gap, the gap between E and N, and the D's corners
END_SHEET = 0x7B980
END_COLUMNS = (9, 10)
END_GAPS = {(3, 2), (5, 1), (13, 1), (12, 4)}


def end_card():
    """The wall's plain tile and the letters' two, as raw values for the scene's palette."""
    data = S.translated()[END_SHEET:][:0x20]
    out = b""
    for t in range(2):
        out += TL.encode([[1 if (t * 8 + x, y) in END_GAPS else v or 3 for x, v in enumerate(row)]
                     for y, row in enumerate(tile_raw(data, t))])
    return bytes((0xFF, 0x00)) * 8, out


def tile_block(tiles, first, count):
    """count tiles from first, blank where there is none."""
    return b"".join(tiles.get(t, bytes(16)) for t in range(first, first + count))
