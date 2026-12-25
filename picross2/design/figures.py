"""The big Mario and Wario drawn into the background of STAGE CLEAR!! and Wario's How to Play.

They are background tiles in the scene's one palette, so each figure cell gets a recolored copy
of its tile in VRAM bank 1 (loaded with the screen) and a palette of its own. Each pixel gets a
zone (helmet, face, background...), drawn as a map or seeded by hand on the original's drawing,
and the zone maps the pixel's original value to a color. Background pixels keep the scene's exact
colors, so the figure's cells never show at their borders. A cell with more colors than its
palette holds leaves the rest to an 8x8 sprite over it.
"""

import sources as S
import tiles as TL

# (khaki is Mario's Picross's glove and helmet shading, #E0B078, so every glove of his matches)
C = {
    "white": 0xFFF8E8, "light": 0xF8C090, "dark": 0x985824, "black": 0x1C1010,  # the scene
    "helmet": 0xF8D050, "khaki": 0xE0B078, "yellow": 0xF8D830, "tan": 0xC89838,
    "purple": 0x583088, "shoe": 0x302048, "pink": 0xF08098,
}

# zone -> color for raw value 0 (light gray here), 1 (white), 2 (dark gray), 3 (black). Skin is
# the scene's peach and brown its dark, so the cells at the figure's edge have colors to spare.
ZONES = {
    "bg":      ("light", "white", "dark", "black"),
    "helmet":  ("khaki", "helmet", "dark", "black"),
    "face":    ("khaki", "light", "dark", "black"),
    "eye":     ("khaki", "white", "dark", "black"),
    "hair":    ("dark", "light", "dark", "black"),
    "pack":    ("khaki", "khaki", "dark", "black"),
    "wcap":    ("tan", "yellow", "dark", "black"),
    "wface":   ("light", "white", "dark", "black"),
    "nose":    ("pink", "white", "pink", "black"),
    "teeth":   ("dark", "white", "dark", "black"),
    "wshirt":  ("yellow", "white", "tan", "black"),
    "overall": ("yellow", "yellow", "purple", "black"),
    "glove":   ("khaki", "white", "dark", "black"),
    "wglove":  ("tan", "white", "dark", "black"),
    "wboot":   ("light", "white", "shoe", "black"),
    "tool":    ("light", "white", "dark", "black"),
}

# Figures whose own zones differ: Wario's STAGE CLEAR!! cap has yellow for its light gray and black for its dark lines
FIGURE_ZONES = {
    "wario_clear": {
        "wcap": ("yellow", "yellow", "black", "black"),
        "eye": ("dark", "white", "dark", "black"),
        "overall": ("purple", "purple", "purple", "black"),
    },
}

# name: (screen, first map column, first map row, columns, rows, scene palette slot)
FIGURES = {
    "mario_clear": (0x17, 8, 11, 4, 6),
    "wario_clear": (0x18, 8, 11, 5, 6),
    "wario_howto": (0x10, 13, 11, 6, 6),
}
# and in the ROM its screen's tiles $80-$FF and its map, 32 wide
SCREENS = {"mario_clear": (0x50000, 0x4B800), "wario_clear": (0x50000, 0x4BC00), "wario_howto": (0x75400, 0x76400)}

# The zones of the white and light gray pixels, by hand ("#": a line, the same in every zone), from a figure's first
# row that has any
MAP_ZONES = {"h": "helmet", "f": "face", "e": "eye", "g": "glove", "p": "pack", "#": "helmet", ".": "bg"}
MAPS = {
    "mario_clear": (6, [
        "............########............",
        "..........##hhhhh#hh##..........",
        ".........#h#hhhh#hhhhh#.........",
        "........#hh#hhh#hhhhhhh#........",
        ".......###########hhh#hh#.......",
        ".....##hhhhhhhhhhh###h#h#.......",
        "....#hhhh##hhh##hhhhh###h#......",
        "...#hhhh##########hhhhh###......",
        "...#hhh##ff#f#ff####hhhhh#......",
        "...#hhh#f##fff##fff###hhhh#.....",
        "....#hh##ee#f#ee#eff###hhhh#....",
        ".....####e##f#e##eff####hhhh#...",
        ".....#f#####f#e##ef######hhh#...",
        ".....#f#ff##f#e##ef####ff#hh#...",
        ".....##fffffff##ffff##f#f#h#....",
        "......#ffffffffff##fff##f##.....",
        "......#ffffff#f####fff#ff###....",
        "......##ffff#######ff#ff###p#...",
        "......############fff#####ppp#..",
        ".......#f##f####ffff######ppp#..",
        ".......##fffffffff####f####p#...",
        "....###h###ffff###h####h#####...",
        "...#ggg#h########h#gggg#h##p##..",
        "..#gg####hh#####hh###ggg#h##p##.",
        "..#gggg###h####hh##ggggg#hh#p##.",
        "..#gg###hh#h##hh#h###ggg#hh####.",
        "..#gggg#hh#######h#ggggg#hh###..",
        "..#gg#####h#hh#hh####ggg#hh##...",
        "...#ggg#############ggg#hh####..",
        "....#####h#######h############..",
        "......#hhhhh#hhhhhhhhh########..",
        "......#hhhhh##hhhhhhhh#######...",
        ".......#####h###############....",
        "........#hhhh#hhhhhhh######.....",
        "........#hhhh#hhhhhh######......",
        ".........############...........",
        ".........#p#######pp#...........",
        "......####p############.........",
        ".....#pp##########pp####........",
        ".....#p###########p#####........",
        ".....#gggggggg#gggggggg#........",
        ".....###################........",
    ]),
}

# (zone, raw value, x, y): the connected region of that value nearest (x, y) is the zone; every
# other pixel takes the zone of the nearest seeded one
SEEDS = {
    "wario_clear": [
        ("wcap", 1, 12, 5), ("wcap", 0, 21, 5), ("wcap", 2, 12, 7), ("wcap", 2, 10, 9),
        ("wcap", 1, 15, 10), ("wcap", 1, 16, 2),
        ("wface", 1, 13, 11), ("wface", 0, 13, 14), ("wface", 0, 12, 17), ("wface", 0, 19, 17),
        ("wface", 0, 28, 17), ("wface", 0, 30, 13), ("wface", 0, 3, 14), ("wface", 0, 4, 16),
        ("wface", 0, 21, 14), ("wface", 1, 14, 24),
        ("eye", 1, 9, 13), ("eye", 1, 17, 14),
        ("nose", 0, 13, 17),
        ("teeth", 1, 8, 21), ("teeth", 1, 11, 21), ("teeth", 1, 15, 21), ("teeth", 1, 19, 21),
        ("teeth", 1, 9, 23), ("teeth", 1, 15, 23), ("teeth", 1, 20, 23),
        ("wshirt", 0, 2, 30), ("wshirt", 0, 15, 30), ("wshirt", 0, 27, 28),
        ("overall", 2, 15, 37), ("overall", 2, 6, 42),
    ],
    "wario_howto": [
        ("wcap", 1, 23, 5), ("wcap", 1, 14, 5), ("wcap", 1, 14, 7), ("wcap", 1, 10, 10),
        ("wcap", 1, 20, 14), ("wcap", 0, 22, 4), ("wcap", 0, 23, 12), ("wcap", 2, 17, 6),
        ("wcap", 0, 24, 17), ("wcap", 0, 9, 12), ("wcap", 0, 32, 12),
        # his ears, and his hair between the cap and his collar
        ("wface", 0, 10, 13), ("wface", 0, 11, 14), ("wface", 1, 10, 15), ("wface", 0, 12, 16), ("wface", 1, 10, 19),
        ("wface", 0, 11, 19), ("wface", 0, 11, 21), ("wface", 1, 12, 21), ("wface", 0, 13, 20), ("wface", 0, 13, 22),
        ("wface", 0, 34, 14), ("wface", 0, 33, 15), ("wface", 0, 31, 17),
        ("hair", 2, 20, 20),
        ("wshirt", 0, 6, 28), ("wshirt", 0, 9, 23), ("wshirt", 0, 32, 25), ("wshirt", 0, 22, 25), ("wglove", 1, 6, 25),
        ("overall", 2, 15, 36),
    ],
}

# (zone, raw values, x0, y0, x1, y1): a box of pixels set after the seeding
BOXES = {
    # the band under Wario's cap line is the cap's brim (it read as skin on his hat)
    "wario_clear": [
        ("wcap", (0, 1, 2), 4, 10, 28, 10),
    ],
    "wario_howto": [
        ("wboot", (2,), 0, 43, 6, 47), ("wboot", (2,), 32, 43, 35, 47), ("wboot", (2,), 7, 45, 31, 47),
        ("tool", (0, 1, 2, 3), 36, 0, 47, 47),
    ],
}

# Painted by hand, over the zones: per color, (y, first x, last x)
PAINT = {
    "wario_clear": {
        "black": [(11, 1, 3), (12, 1, 1), (13, 1, 1), (13, 5, 5), (14, 1, 1), (14, 25, 26), (15, 2, 2), (15, 23, 26),
            (19, 4, 4), (20, 4, 4), (21, 4, 4), (26, 10, 10), (26, 13, 15), (27, 9, 10), (27, 14, 14), (28, 7, 9)],
        "dark": [(1, 15, 15), (2, 14, 14), (3, 10, 15), (4, 9, 9), (5, 8, 8), (6, 7, 7), (7, 7, 7), (11, 4, 6),
            (11, 10, 16), (11, 22, 28), (12, 4, 5), (12, 25, 28), (13, 27, 27)],
        "light": [(13, 13, 13), (16, 6, 7), (17, 5, 8), (19, 5, 6), (19, 24, 25), (20, 5, 5), (20, 25, 25), (21, 5, 5),
            (21, 25, 25), (21, 27, 28), (22, 5, 5), (22, 25, 25), (22, 27, 28), (23, 6, 6)],
        "yellow": [(8, 24, 24)],
    },
}

# Palettes chosen by hand (a search over all of them finds these: the fewest sprites that leave no pixel off), and the
# sprites' own over the cells that need more than theirs, three colors each.
PALETTES = {
    "mario_clear": [("black", "dark", "helmet", "khaki"), ("black", "khaki", "light", "white"),
                    ("dark", "helmet", "light", "white"), ("black", "dark", "helmet", "light"),
                    ("black", "dark", "khaki", "white"), ("dark", "helmet", "khaki", "white")],
    "wario_clear": [("white", "light", "dark", "yellow"), ("white", "light", "black", "yellow"),
                    ("white", "light", "dark", "black"), ("white", "dark", "black", "pink"),
                    ("white", "yellow", "black", "purple"), ("white", "light", "dark", "pink")],
    "wario_howto": [("black", "purple", "white", "yellow"), ("black", "dark", "tan", "yellow"),
                    ("black", "dark", "light", "white"), ("black", "light", "tan", "white"),
                    ("dark", "light", "white", "yellow"), ("dark", "light", "tan", "yellow")],
}
SPRITES = {
    "mario_clear": [("helmet", "dark", "black")],
    "wario_clear": [("white", "purple", "black")],
    "wario_howto": [("tan", "dark", "black"), ("white", "shoe", "black")],
}


def tile_numbers(name):
    """The figure's part of the map, a row at a time (every tile is one of $80-$FF, at $8800 on)."""
    _, c0, r0, w, h = FIGURES[name]
    return [S.translated()[SCREENS[name][1] + r * 32 + c0:][:w] for r in range(r0, r0 + h)]


def raw_image(name):
    tiles = S.translated()[SCREENS[name][0]:][:0x800]
    img = []
    for row in tile_numbers(name):
        cells = [TL.decode(tiles[(t - 0x80) * 16:][:16]) for t in row]
        img += [[v for cell in cells for v in cell[y]] for y in range(8)]
    return img


def zones(name, img):
    H, W = len(img), len(img[0])
    if name in MAPS:
        first, rows = MAPS[name]
        return [["bg"] * W] * first + [[MAP_ZONES[c] for c in row] for row in rows]
    z = [[None] * W for _ in range(H)]

    def region(x, y):
        v, seen, stack = img[y][x], {(x, y)}, [(x, y)]
        while stack:
            cx, cy = stack.pop()
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen and img[ny][nx] == v:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
        return seen

    # the background: everything light or white reachable from the edges without crossing the
    # figure's outline (the dithered sky has no regions of its own to seed)
    edge = [(x, y) for y in range(H) for x in range(W)
            if (x in (0, W - 1) or y in (0, H - 1)) and img[y][x] in (0, 1)]
    for x, y in edge:
        z[y][x] = "bg"
    while edge:
        nxt = []
        for x, y in edge:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and z[ny][nx] is None and img[ny][nx] in (0, 1):
                    z[ny][nx] = "bg"
                    nxt.append((nx, ny))
        edge = nxt

    for zone, raw, x, y in SEEDS[name]:
        # the nearest pixel of that value names its whole region
        x, y = min(((qx, qy) for qy in range(H) for qx in range(W) if img[qy][qx] == raw),
                   key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
        for qx, qy in region(x, y):
            z[qy][qx] = zone

    # the background never spreads: outlines belong to the figure
    todo = [(x, y) for y in range(H) for x in range(W) if z[y][x] not in (None, "bg")]
    while todo:
        nxt = []
        for x, y in todo:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and z[ny][nx] is None:
                    z[ny][nx] = z[y][x]
                    nxt.append((nx, ny))
        todo = nxt

    # scenery cut off from the figure by the background
    for y in range(H):
        for x in range(W):
            z[y][x] = z[y][x] or "bg"
    for zone, raws, x0, y0, x1, y1 in BOXES.get(name, ()):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if img[y][x] in raws and z[y][x] not in ("bg", "tool"):
                    z[y][x] = zone

    return z


def color_names(name, img, z):
    """The color name every pixel of the figure is meant to show."""
    table = dict(ZONES, **FIGURE_ZONES.get(name, {}))
    out = [[table[z[y][x]][img[y][x]] for x in range(len(img[0]))] for y in range(len(img))]
    for color, runs in PAINT.get(name, {}).items():
        for y, x0, x1 in runs:
            out[y][x0:x1 + 1] = [color] * (x1 - x0 + 1)
    return out


def cell_needs(name, wants, z):
    _, c0, r0, w, h = FIGURES[name]
    need = {}
    for r in range(h):
        for c in range(w):
            cell = [(r * 8 + y, c * 8 + x) for y in range(8) for x in range(8)]
            s = {}
            for y, x in cell:
                s[wants[y][x]] = s.get(wants[y][x], 0) + 1
            if any(ZONES[z[y][x]] != ZONES["bg"] for y, x in cell):
                need[name, r0 + r, c0 + c] = s
    return need


def pick_palettes(need, pals, overs):
    """{cell: palette index}: the one that holds every color of the cell, or leaves the fewest pixels to a sprite."""
    choice = {}
    for cell, s in need.items():
        left = [sum(n for c, n in s.items() if c not in p)
                if any(set(s) - set(p) <= set(over) for over in overs) else None for p in pals]
        assert any(n is not None for n in left), (cell, "no palette holds", s)
        choice[cell] = min((n, i) for i, n in enumerate(left) if n is not None)[1]
    return choice


def build(name, scene, first=2):
    """A figure's palettes for BG slots first.. (indexed by the tiles' raw values, RGB), {(row, col): attr byte}, its
    bank-1 tiles [(address, 16 bytes)], its sprites [(row, col, 16 bytes, palette)] and their palettes, three colors
    each. scene: the scene's own light, white, dark and black (RGB), which the figure's take."""
    numbers, img = tile_numbers(name), raw_image(name)
    z = zones(name, img)
    wants, pals, overs = color_names(name, img, z), PALETTES[name], SPRITES[name]
    need = cell_needs(name, wants, z)
    _, c0, r0, _, _ = FIGURES[name]
    attrs, tiles, sprites = {}, {}, []

    for (_, row, col), i in pick_palettes(need, pals, overs).items():
        cell = [wants[(row - r0) * 8 + y][(col - c0) * 8:][:8] for y in range(8)]
        data = TL.encode([[pals[i].index(c) if c in pals[i] else 0 for c in line] for line in cell])
        addr = 0x8000 + numbers[row - r0][col - c0] * 16
        assert tiles.setdefault(addr, data) == data, f"{name}: tile {addr:04X} needed twice, differently"
        attrs[row, col] = 0x08 | (first + i)
        left = {c for line in cell for c in line} - set(pals[i])
        if left:
            n, over = next((n, over) for n, over in enumerate(overs) if left <= set(over))
            data = TL.encode([[over.index(c) + 1 if c in left else 0 for c in line] for line in cell])
            sprites.append((row, col, data, n))

    rgb = dict(C, **dict(zip(("light", "white", "dark", "black"), scene)))
    return ([tuple(rgb[c] for c in p) for p in pals], attrs, sorted(tiles.items()), sprites,
            [tuple(rgb[c] for c in over) for over in overs])


def preview(name, path, scale=8):
    from PIL import Image
    img = raw_image(name)
    wants = color_names(name, img, zones(name, img))
    H, W = len(img), len(img[0])
    out = Image.new("RGB", (W * 2 + 4, H))
    for y in range(H):
        for x in range(W):
            out.putpixel((x, y), ((0xAA, 0xAA, 0xAA), (0xFF,) * 3, (0x55,) * 3, (0, 0, 0))[img[y][x]])
            c = C[wants[y][x]]
            out.putpixel((W + 4 + x, y), (c >> 16, (c >> 8) & 255, c & 255))
    out.resize((out.width * scale, out.height * scale), Image.NEAREST).save(path)


if __name__ == "__main__":
    import sys
    preview(sys.argv[1], sys.argv[2])
