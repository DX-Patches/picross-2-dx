"""Mario's portrait on the Easy Picross and How to Play screens, a color for every pixel.

The game animates the portrait by rewriting its tiles ($83-$9F) during play, so the colors can't
live in fixed Bank-1 tiles. Instead each pixel position gets a zone (helmet, face, mustache...),
and a zone maps the pixel's original value to a color. The engine applies that map to every row
the game writes and puts the result in the same tile in VRAM bank 1 (see src/portrait.asm).
"""

import sources as S
import tiles as TL

W, H = 48, 40  # map columns 1-6, rows 0-4 on the Easy Picross screen

# Tile slot shown in each portrait cell (row, col); $83 is the empty corner, used twice
SLOTS = [[0x84, 0x85, 0x86, 0x87, 0x88, 0x83],
         [0x89, 0x8A, 0x8B, 0x8C, 0x8D, 0x83],
         [0x8E, 0x8F, 0x90, 0x91, 0x92, 0x93],
         [0x94, 0x95, 0x96, 0x97, 0x98, 0x99],
         [0x9A, 0x9B, 0x9C, 0x9D, 0x9E, 0x9F]]
FIRST_SLOT, LAST_SLOT = 0x83, 0x9F
CELLS = {}      # and each slot's cell, the first one
for _r, _slots in enumerate(SLOTS):
    for _c, _slot in enumerate(_slots):
        CELLS.setdefault(_slot, (_r, _c))

# The portraits in the ROM, 32 tiles each for $8800 on, and the seconds left on the clock in the patch's copy of each
RESTING = 0x60800, 29 * 60 + 59
HOWTO = 0x48800, 30 * 60
# The clock's box starts in the portrait's last line, so a new time changes the bottom tiles. Its digits' top lines, the
# times it can show, and those How to Play shows in the title's demo, 15 seconds a step
DIGIT_TOPS = {digit: line for digits, line in (("023689", "033330"), ("1", "003300"), ("4", "003330"), ("57", "333333"))
              for digit in digits}
TIMES = range(30 * 60, -1, -1)
DEMO_TIMES = range(30 * 60, -1, -15)

# Mario's Picross's portrait colors: the helmet and shirt khaki, skin, white eyes, gloves and hammer, black hair and
# mustache, and one light and one dark shade for every material. "khaki" is that light shade (the backdrop's tan).
C = {
    "khaki":     0xE0B078,
    "helmet":    0xF8D050,
    "white":     0xFFFFFF,
    "ink":       0x181010,
    "brown":     0x7C4C2C,
    "skin":      0xFFD0A0,
    "glove":     0xB0C0D8,
}

# zone -> color for raw value 0 (light gray here), 1 (white), 2 (dark gray), 3 (black)
ZONES = {
    "backdrop": ("khaki", "white", "brown", "ink"),
    "puff":     ("khaki", "white", "glove", "ink"),
    "helmet":   ("khaki", "helmet", "brown", "ink"),
    "face":     ("khaki", "skin", "brown", "ink"),
    "eye":      ("khaki", "white", "brown", "ink"),
    "glove":    ("khaki", "white", "brown", "ink"),
    "shirt":    ("khaki", "helmet", "brown", "ink"),
    "stache":   ("khaki", "skin", "brown", "ink"),
    "hair":     ("khaki", "skin", "brown", "ink"),
    "eyelid":   ("khaki", "skin", "brown", "ink"),
    "hammer":   ("khaki", "white", "brown", "ink"),
}

# His open eyes, painted by hand over the zones: (color, raw value): (y, first x, last x). The strip under his
# brows and the edge right of his far eye are in the shade of the brim; the eyes and their catchlights are all white.
# His two gazes (down, and to the right) share these places without a clash.
EYES = {
    ("khaki", 1): [(14, 19, 23), (14, 28, 30), (15, 18, 24), (15, 30, 31), (16, 18, 18), (16, 31, 31), (17, 31, 31),
                   (18, 31, 31), (19, 31, 31)],
    ("white", 1): [(16, 28, 29), (17, 28, 28), (18, 28, 28), (19, 19, 19), (20, 19, 19), (20, 28, 28), (21, 19, 20),
                   (22, 19, 20), (23, 19, 20), (24, 20, 20)],
    ("white", 0): [(18, 19, 19), (19, 21, 21), (24, 21, 21)],
    ("white", 2): [(20, 28, 28)],
}
EYE_PIXELS = {(x, y, raw): color for (color, raw), runs in EYES.items()
              for y, x0, x1 in runs for x in range(x0, x1 + 1)}
FAR_EYE_X = 26  # the far eye's first column


def load_frames():
    return S.snapshot("portrait_frames")


def clock_line(seconds):
    """The portrait's last line with these seconds left."""
    m1, m2, s1, s2 = (DIGIT_TOPS[digit] for digit in f"{seconds // 60:02}{seconds % 60:02}")
    return [int(v) for v in f"3000000{m1}00{m2}003300{s1}00{s2}0000003"]


def portrait_vram(at, seconds):
    """$8800-$89FF with the portrait from `at` in the ROM over the clock."""
    vram = bytearray(S.translated()[at:at + 0x200])
    line = clock_line(seconds)
    for c, slot in enumerate(SLOTS[-1]):
        last = (slot - 0x80) * 16 + 14
        vram[last:last + 2] = TL.encode([line[c * 8:c * 8 + 8]])
    return bytes(vram)


def components(img):
    """Connected same-value regions: (label grid, [(value, [(x, y)])])."""
    lab = [[-1] * W for _ in range(H)]
    comps = []
    for y in range(H):
        for x in range(W):
            if lab[y][x] >= 0:
                continue
            v = img[y][x]
            k = len(comps)
            lab[y][x] = k
            stack, pts = [(x, y)], []
            while stack:
                cx, cy = stack.pop()
                pts.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < W and 0 <= ny < H and lab[ny][nx] < 0 and img[ny][nx] == v:
                        lab[ny][nx] = k
                        stack.append((nx, ny))

            comps.append((v, pts))

    return lab, comps


def zones(frames):
    """Zone per pixel position, painted on the resting portrait (frame 0): the regions the
    original draws in white or light gray are seeded by hand, and every other pixel (outline,
    shading) takes the zone of the nearest seeded one."""
    img = frames[0]
    lab, comps = components(img)
    z = [[None] * W for _ in range(H)]

    def seed(x, y, name, raw):
        # the nearest pixel of that raw value to (x, y) names its whole region
        px, py = min(((qx, qy) for qy in range(H) for qx in range(W) if img[qy][qx] == raw),
                     key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
        for qx, qy in comps[lab[py][px]][1]:
            z[qy][qx] = name

    for x, y in ((0, 0), (0, 34), (47, 10)):
        seed(x, y, "backdrop", 0)
    for x, y in ((20, 3), (10, 8), (20, 10)):
        seed(x, y, "helmet", 1)
    for x, y in ((6, 10), (25, 12)):
        seed(x, y, "helmet", 0)
    seed(25, 15, "face", 1)
    # the mallet beside his head (its round end, and the handle running down to the left), which
    # isn't his ear: it read as one when it took the face's colors
    for x, y in ((8, 21), (3, 21), (2, 22), (1, 23), (0, 24)):
        seed(x, y, "hammer", 1)
    for x, y in ((21, 18), (31, 17), (21, 15)):
        seed(x, y, "eye", 1)
    seed(42, 30, "glove", 1)
    seed(40, 34, "glove", 0)
    seed(10, 34, "shirt", 1)
    for y in (38, 39):
        for x in range(W):
            z[y][x] = "backdrop"
    todo = [(x, y) for y in range(H) for x in range(W) if z[y][x]]
    while todo:
        nxt = []
        for x, y in todo:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and z[ny][nx] is None:
                    z[ny][nx] = z[y][x]
                    nxt.append((nx, ny))
        todo = nxt

    # the helmet's gray edge lines that border the backdrop
    for y in range(18):
        for x in range(2, 42):
            if img[y][x] == 2 and z[y][x] == "backdrop":
                z[y][x] = "helmet"

    # the sweat puff (top right, in the hurt face) keeps its light blue outline; the backdrop's
    # dark gray elsewhere is the fist's outline, in the dark shade
    for y in range(13):
        for x in range(30, W):
            if z[y][x] == "backdrop":
                z[y][x] = "puff"

    # his glove's thumb and fingertips at the mustache's end and under his chin are glove, not face
    for x0, y0, x1, y1 in ((35, 29, 37, 33), (29, 34, 29, 34)):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                z[y][x] = "glove"

    # the mustache under the nose, and the hair behind the ear, are black in the original
    for name, (x0, y0, x1, y1) in (("stache", (16, 26, 36, 31)), ("hair", (0, 23, 12, 31))):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if img[y][x] == 3:
                    z[y][x] = name

    return z


# The mallet's white where its head reaches over the brim's edge in the worried face (at rest these two are its outline)
MALLET_PIXELS = {(7, 17, 1): "white", (8, 17, 1): "white"}


def color_names(frames):
    z = zones(frames)
    return lambda x, y, v: EYE_PIXELS.get((x, y, v)) or MALLET_PIXELS.get((x, y, v)) or ZONES[z[y][x]][v]


# How to Play's face and the wink hold no mallet, and the wink has his thumb up, so there the resting face's zones only
# give the eyes: every other white region (by its first pixel, top row first) is one of these or his skin
HELMET_REGIONS = ((16, 2), (9, 5), (27, 5), (23, 7))
STILL_REGIONS = {
    "howto": {"helmet": HELMET_REGIONS, "shirt": ((12, 37),)},
    "wink": {"helmet": HELMET_REGIONS, "shirt": ((12, 37),), "glove": ((35, 27), (39, 31))},
}
# (the glints on the helmet's edge and under his chin stay white, as in the resting face, and so does How to Play's top
# line)
STILL_KEEP = ((0, 0), (8, 3), (7, 4), (29, 34), (29, 37))
PORTRAIT_X = 40                 # How to Play has other tiles in the box's top-right corner


def still_names(name, img, frames):
    """How to Play's or the wink's color-name function."""
    z = [row[:] for row in zones(frames)]
    known = {p: zone for zone, seeds in STILL_REGIONS[name].items() for p in seeds}
    for raw, pts in components(img)[1]:
        first = min(pts, key=lambda p: (p[1], p[0]))
        if raw != 1 or first in STILL_KEEP:
            continue
        for x, y in pts:
            if first in known:
                z[y][x] = known[first]
            elif z[y][x] != "eye" and (x < PORTRAIT_X or y >= 16):
                z[y][x] = "face"
    if name == "wink":      # its left eye is shut
        z = [["eyelid" if n == "eye" and x < FAR_EYE_X else n for x, n in enumerate(row)] for row in z]
    first_eye = FAR_EYE_X if name == "wink" else 0
    return lambda x, y, v: x >= first_eye and EYE_PIXELS.get((x, y, v)) or ZONES[z[y][x]][v]


INF = 10 ** 9
# Per-pixel cost of showing one color as another, where a cell can't hold all of its colors
SUBST = {
    ("khaki", "brown"): 20, ("khaki", "skin"): 20, ("skin", "khaki"): 12, ("brown", "ink"): 6, ("ink", "brown"): 3,
    # Mario's Picross colors: shading may merge into its neighbor tone, never a white into skin
    ("khaki", "helmet"): 12, ("helmet", "khaki"): 12, ("brown", "khaki"): 8,
    ("white", "helmet"): 40, ("helmet", "white"): 30,
}


def cost(a, b):
    return 0 if a == b else SUBST.get((a, b), INF)


# The first palette (the whites': gloves, eyes, the mallet, as Mario's Picross's), in the original's raw order so it
# can also color plain tiles (the How to Play frame and the timer use it unmapped)
HELMET = ("khaki", "white", "brown", "ink")
GENERIC = (("khaki", "skin", "glove", "white"), ("white", "skin", "helmet", "glove"),
           ("brown", "khaki", "ink"), ("ink", "brown"))


# The first three hold one main color (the whites, skin or the helmet's khaki) with the light shade, dark shade and ink,
# so no shade ever merges into another. A sprite over the cell draws a second main color (OVERLAYS, slots OBJ 2-3),
# chosen by the tile's content (src/overlay.asm)
PALETTES = [HELMET, ("skin", "khaki", "brown", "ink"), ("helmet", "khaki", "brown", "ink"),
            ("khaki", "white", "glove", "brown"),   # the sweat puff's cell, for its light blue
            ("helmet", "khaki", "white", "ink")]    # the top left corner's, khaki and white together
OVERLAYS = {2: ("white", "skin", "helmet"), 3: ("glove", "white", "skin")}
OVL_TILE = 0xA0  # the overlays' tiles in VRAM bank 1 (free on the portrait's screens)
# Cells kept on the palette they had before time up got zones of its own: the bottom row's glove cell, where every
# resting frame needs an overlay with either palette, would tip to the skin's and change the resting face's tiles for
# nothing
PINNED = {(4, 3): 0}
SUBST.update({("white", "skin"): 30, ("skin", "white"): 30,
              ("skin", "helmet"): 30, ("white", "khaki"): 40, ("glove", "white"): 20})


def contents(more=False):
    """Every known portrait picture as (raw 48x40 image, color-name function, weight, kind,
    source): the captured play frames (kind None: the scan recolors what changes; with `more`, at
    every time of the clock, and How to Play's), the copied pictures with hashes (kind 0) and those
    with zones of their own (kind 2)."""
    frames = load_frames()
    name = color_names(frames)
    out = [(f, name, 1, None, i) for i, f in enumerate(frames)]
    if more:    # these get overlay records, but no say in the palettes
        out += [(img, name, 1, None, "clock") for img in clock_pictures(frames, TIMES)]
        pics = howto_pictures()
        out += [(img, still_names("howto", pics[0], frames), 1, None, "howto") for img in pics]

    for spec in PICTURES:
        out.append((picture_image(spec), name, 3, 0, spec))
    for other, spec in OTHER.items():
        out.append((picture_image(spec), other_names(other, frames), 3, 2, spec))
    return out


def clock_pictures(images, times):
    """The portraits among images with every last line these times give their bottom cells: each cell's distinct ones in
    turn, so a face caught at one time of the clock is known at all of them."""
    clock = [clock_line(seconds) for seconds in times]
    lines = [sorted({tuple(line[x:x + 8]) for line in clock}) for x in range(0, W, 8)]
    faces = {tuple(tuple(row) for row in img[32:H - 1]): img for img in images}
    return [img[:H - 1] + [[v for cell in lines for v in cell[i % len(cell)]]]
            for img in faces.values() for i in range(max(len(cell) for cell in lines))]


def howto_pictures():
    """How to Play's portrait as raw images: the resting one first, then with each tile the demo's clock gives it."""
    rest = _decode(portrait_vram(*HOWTO))
    return [rest] + clock_pictures([rest], DEMO_TIMES)


def tile_bytes(img, r, c):
    return TL.encode([row[c * 8:c * 8 + 8] for row in img[r * 8:r * 8 + 8]])


def tile_hash(b):
    """PortraitCheck's hash of a tile's 16 bytes: D = their sum, E = a rotate-left and xor."""
    d = e = 0
    for v in b:
        d = (d + v) & 0xFF
        e = (((e << 1) | (e >> 7)) & 0xFF) ^ v
    return d, e


def nearest(pal, want):
    """The index of the palette's color that stands in for this one at the least cost."""
    return pal.index(min(pal, key=lambda name: cost(want, name)))


def cell_wants(img, fn, r, c):
    return [[fn(c * 8 + x, r * 8 + y, img[r * 8 + y][c * 8 + x]) for x in range(8)] for y in range(8)]


def build():
    """Palettes (PALETTES), each cell's palette, the engine's per-row remap tables, and the
    overlays (see overlay_plan).

    Returns dict(pals=[4 RGB tuples, HELMET first], cell_pal={(r, c): index},
    masks=bytes (8 per slot row), generic=bytes (8 per slot), overlays=overlay_plan(...)).
    """
    frames = load_frames()
    name = color_names(frames)
    pals = [list(p) for p in PALETTES]
    known = contents()

    # each cell takes the palette that leaves the fewest pictures needing an overlay there, and the fewest pixels to it
    # (a sprite comes a frame after its tile)
    choice = {}
    for r in range(5):
        for c in range(6):
            def need(pal):
                off = [(w, sum(a not in pal for row in cell_wants(img, fn, r, c) for a in row))
                       for img, fn, w, _, _ in known]
                return sum(w for w, n in off if n), sum(w * n for w, n in off)
            choice[r, c] = PINNED[r, c] if (r, c) in PINNED else \
                min(range(len(pals)), key=lambda i: (need(pals[i]), i))

    def mux(bits):
        # 8 pixels' new-index bits for raw 0..3 -> X01, L0, X23, L2 (PortraitTile)
        b0, b1, b2, b3 = bits
        return bytes((b0 ^ b1, b0, b2 ^ b3, b2))

    masks, generic = bytearray(), bytearray()
    for slot in range(FIRST_SLOT, LAST_SLOT + 1):
        r, c = CELLS[slot]
        pal = pals[choice[r, c]]
        for y in range(8):
            lo, hi = [0] * 4, [0] * 4
            for x in range(8):
                for raw in range(4):
                    i = nearest(pal, name(c * 8 + x, r * 8 + y, raw))
                    if i & 1:
                        lo[raw] |= 0x80 >> x
                    if i & 2:
                        hi[raw] |= 0x80 >> x
            masks += mux(lo) + mux(hi)

        lo, hi = [0] * 4, [0] * 4
        for raw in range(4):
            pick = next((n for n in GENERIC[raw] if n in pal), pal[0])
            i = pal.index(pick)
            lo[raw] = 0xFF if i & 1 else 0
            hi[raw] = 0xFF if i & 2 else 0

        generic += mux(lo) + mux(hi)

    howto = howto_plan(pals, choice, masks)
    return dict(pals=[tuple(C[n] for n in p) for p in pals],
                cell_pal=choice, masks=bytes(masks), generic=bytes(generic), names=[list(p) for p in pals],
                overlays=overlay_plan(contents(more=True), pals, choice, howto), howto=howto)


def howto_plan(pals, choice, masks):
    """How to Play's still face: each cell's palette and recolored tile. Its attributes are the screen's own, but a tile
    that the resting face holds too keeps that face's colors, and the clock's row goes through the masks as it changes.
    Returns dict(cell_pal={(r, c): index}, tiles={slot: 16 bytes}, clock=slots of the changing row)."""
    img = howto_pictures()[0]
    fn = still_names("howto", img, load_frames())
    rest = portrait_vram(*RESTING)
    clock = set(SLOTS[-1][1:])      # (no digit reaches the first one)
    cell_pal, tiles = {}, {}
    for r in range(5):
        for c in range(6):
            slot = SLOTS[r][c]
            if slot == FIRST_SLOT:
                continue
            raw, wants = tile_bytes(img, r, c), cell_wants(img, fn, r, c)
            best = None
            for i, pal in enumerate(pals):
                if raw == rest[(slot - 0x80) * 16:][:16] and i != choice[r, c]:
                    continue
                data = TL.encode([[nearest(pal, want) for want in row] for row in wants])
                if slot in clock:
                    data = b"".join(bytes(remap_row(masks, (slot - FIRST_SLOT) * 16 + y, raw[y], raw[y + 1]))
                                    for y in range(0, 16, 2))
                off = sum(pal[v] != a for row, line in zip(TL.decode(data), wants) for v, a in zip(row, line))
                if best is None or (off, i != choice[r, c]) < best[0]:
                    best = ((off, i != choice[r, c]), i, data)

            _, cell_pal[r, c], tiles[slot] = best

    return dict(cell_pal=cell_pal, tiles=tiles, clock=clock)


def overlay_plan(known, pals, choice, howto):
    """The overlay sprites: per portrait slot, the tile contents (by PortraitCheck's hash) whose
    pixels the cell can't show, and the sprite that draws them; per picture with zones
    of its own (kind 2), its slots' sprites in order. Returns dict(tiles=bytes (16 per overlay
    tile, from OVL_TILE; OBJ 2's first, `split` of them, then OBJ 3's), records={slot:
    [(d, e, tile)]}, lists={spec: [tile or 0 per slot from $83]})."""
    patterns = set()

    def sprite(img, fn, r, c, spec):
        pal = pals[choice[r, c]]
        wants = cell_wants(img, fn, r, c)
        if spec == "howto":
            pal = pals[howto["cell_pal"][r, c]]
            shown = [[pal[v] for v in row] for row in TL.decode(howto["tiles"][SLOTS[r][c]])]
            if SLOTS[r][c] in howto["clock"]:   # (the last row's digits: every raw in the box's own colors)
                shown[7] = wants[7]
        else:
            shown = [[a if a in pal else None for a in row] for row in wants]

        over = {(y, x): wants[y][x] for y in range(8) for x in range(8) if shown[y][x] != wants[y][x]}
        if not over:
            return None
        slot = next(s for s, cols in OVERLAYS.items() if set(over.values()) <= set(cols))
        key = (slot, TL.encode([[OVERLAYS[slot].index(over[y, x]) + 1 if (y, x) in over else 0 for x in range(8)]
                                for y in range(8)]))
        patterns.add(key)
        return key

    records, lists = {}, {}
    for img, fn, _, kind, spec in known:
        for slot, (r, c) in CELLS.items():
            if slot == FIRST_SLOT:
                continue
            key = sprite(img, fn, r, c, spec)
            if kind == 2:
                continue
            h = tile_hash(tile_bytes(img, r, c))
            rec = records.setdefault(slot, {})
            assert rec.get(h, key) == key, ("one hash, two overlays", hex(slot), h)
            if key:
                rec[h] = key

        if kind == 2:
            lists[spec] = [None if s == FIRST_SLOT else sprite(img, fn, *CELLS[s], spec)
                           for s in range(FIRST_SLOT, LAST_SLOT + 1)]

    order = sorted(patterns)
    tile = {k: OVL_TILE + i for i, k in enumerate(order)}
    tile[None] = 0
    assert OVL_TILE + len(order) <= 0x100
    return dict(tiles=b"".join(b for _, b in order), split=sum(1 for sl, _ in order if sl == 2),
                lists={spec: [tile[k] for k in ks] for spec, ks in lists.items()},
                records={s: sorted((d, e, tile[k]) for (d, e), k in rec.items()) for s, rec in records.items()})


# The game's portrait pictures (bank, address, length, VRAM destination) its copy routine loads
# while the resting face shows; their recolored copies go straight to bank 1 the same way
PICTURES = [(0x10, 0x4080, 0x120, 0x8880), (0x18, 0x4880, 0x120, 0x8880)]


def remap_row(masks, off, lo, hi):
    m = masks[off * 4:off * 4 + 8]

    def plane(x01, l0, x23, l2):
        a = (x01 & lo) ^ l0
        b = (x23 & lo) ^ l2
        return a ^ ((a ^ b) & hi)
    return plane(*m[0:4]), plane(*m[4:8])


def recolor_pictures(rom, masks):
    """[(bank, addr, length, dest, recolored bytes)] for PICTURES, from the game's ROM bytes."""
    out = []
    for bank, addr, length, dest in PICTURES:
        src = rom[bank * 0x4000 + addr - 0x4000:][:length]
        data = bytearray(src)
        for i in range(0, length, 2):
            off = dest + i - 0x8830
            if 0 <= off < (LAST_SLOT - FIRST_SLOT + 1) * 16:
                data[i], data[i + 1] = remap_row(masks, off, src[i], src[i + 1])
        out.append((bank, addr, length, dest, bytes(data)))
    return out


# Pictures the resting face's masks don't fit: the clear's wink (the same helmet and layout, one
# eye shut, a hand at the chin), which takes the resting face's zones, the shut eye in the face's
# colors; and time up (Mario slumped under his tipped helmet), which has zones of its own.
# (the game copies $1A0 bytes, then draws the next tiles' rows 0-6 over the bottom row, $9A-$9F)
OTHER = {"wink": (0x10, 0x4200, 0x200, 0x8800), "timeup": (0x10, 0x4400, 0x200, 0x8800)}
COPIED = 0x1A0


def picture_vram(spec):
    """$8800-$89FF after the game puts `spec` over the resting tiles: up to COPIED bytes copied,
    the rest drawn in except each tile's last row."""
    vram = bytearray(portrait_vram(*RESTING))
    bank, src, length, dest = spec
    data = S.translated()[bank * 0x4000 + src - 0x4000:][:length]
    at = dest - 0x8800
    for i in range(length):
        if i < COPIED or i % 16 < 14:
            vram[at + i] = data[i]
    return bytes(vram)


def picture_image(spec):
    """The portrait (raw values, 48x40) after the game puts `spec` over the resting tiles."""
    return _decode(picture_vram(spec))


def timeup_zones():
    """Time up's own zones. It isn't the resting face moved down: Mario slumps on the desk, his
    helmet tipped over his shut eyes with its brim down his left side, his ear and hair under it
    and his glove on the desk at the right. Only the white pixels (raw 1) differ between zones,
    so those are seeded: the face's regions skin, the glove's white, every other white region the
    helmet's (its rim's two glints too: white there would take two more overlay tiles than the
    two banks hold)."""
    img = picture_image(OTHER["timeup"])
    lab, comps = components(img)
    z = [["helmet"] * W for _ in range(H)]
    for name, seeds in (("face", ((25, 33), (29, 25), (15, 26), (23, 28),      # cheeks and nose
                                  (6, 31), (4, 34), (8, 33), (5, 36))),        # his ear
                        ("glove", ((40, 34), (38, 35), (45, 35)))):
        for x, y in seeds:
            assert img[y][x] == 1, (name, x, y)
            for qx, qy in comps[lab[y][x]][1]:
                z[qy][qx] = name

    return z


def other_names(name, frames):
    if name == "timeup":
        z = timeup_zones()
        return lambda x, y, v: ZONES[z[y][x]][v]
    return still_names(name, picture_image(OTHER[name]), frames)


def recolor_other(rom, pk):
    """[(bank, addr, length, dest, recolored bytes)] for OTHER, each pixel its zone's color in
    its cell's palette (the nearest it holds)."""
    frames = load_frames()
    out = []
    for other, (bank, addr, length, dest) in OTHER.items():
        name = other_names(other, frames)
        img = picture_image((bank, addr, length, dest))
        data = bytearray(rom[bank * 0x4000 + addr - 0x4000:][:length])
        for t in range(length // 16):
            slot = (dest - 0x8800) // 16 + t + 0x80
            if slot not in CELLS:
                continue
            r, c = CELLS[slot]
            pal = pk["names"][pk["cell_pal"][r, c]]
            wants = cell_wants(img, name, r, c)
            data[t * 16:t * 16 + 16] = TL.encode([[nearest(pal, want) for want in row] for row in wants])
        out.append((bank, addr, length, dest, bytes(data)))

    return out


# Wario's portrait in his Quick Picross (theme 20), painted in quick.py: loaded with the screen, then still but for the
# clock's lines in its bottom row (tiles $9A-$9F).
QUICK = 0x42600, 60 + 57       # (his tiles start at $8830)
# The game's copies over it in his Quick Picross: the time-up face and the clear's face
QUICK_OTHERS = ((0x10, 0x6830), (0x10, 0x6A30))


def _decode(vram):
    img = []
    for slots in SLOTS:
        cells = [TL.decode(vram[(slot - 0x80) * 16:][:16]) for slot in slots]
        img += [[v for cell in cells for v in cell[y]] for y in range(8)]
    return img
