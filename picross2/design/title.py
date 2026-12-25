"""Picross 2 DX title screen: a color for every pixel, then palettes and Bank-1 tiles to show it.

paint() gives each pixel of the original title a region; a region maps the pixel's original shade
(0 white .. 3 black) to a color, so every line, highlight and outline stays where the original
draws it. build_package() fits every cell to the palettes its lines hold (some are reloaded
partway down the screen), writes one re-indexed Bank-1 tile per distinct cell, and covers what
no palette can show with sprites.
"""

import os
from collections import deque

import sources as S
import tiles as TL

W, H = 160, 144
SPLIT_ROW = 6  # the game's LYC=47 handler switches to $8800 tile data from row 6 down

# Shared colors. Both characters use the same skin, ink and whites so cells can share palettes.
C = {
    "ink":       0x181830,
    "white":     0xF8F4E0,
    "grid":      0x88B8F0,
    "royal":     0x3060D0,
    "red":       0xE02830,
    "pink":      0xF08098,
    "rose":      0xC84868,
    "skin":      0xF0B080,
    "skinshade": 0xC07048,
    "yellow":    0xF8D830,
    "tan":       0xD0A048,
    "brown":     0x885020,
    "purple":    0x7038B0,
    "shadow":    0x9078C8,
    "gtan":      0xE0B078,   # Mario's gloves' shading, as in Mario's Picross DX
    "TODO":      0xFF00FF,
}

# The logo's grid paper is a card (cells c3-c17, r1-r7) so its letters and squares keep their
# own colors; the background around it is the option's color. Both are tans from the game's own
# Picross screens (the clue strips, the boards, the side pillars).
SHEET = (3, 1, 17, 7)
BG_OPTIONS = {
    "sand":       (0xEAD6B8, 0xE6DAC6),
    "terracotta": (0xDC9C4C, 0xEAD6B8),
    "parchment":  (0xE6DAC6, 0xFFF4DC),
}
# For parchment the card takes the background's color so the puzzle blends in; its grid lines take the paper's lighter
# tone, and the letters keep the paper
BLEND = {"parchment"}


def load_snaps():
    return S.snapshot("title_snaps")


def tile_addr(tid, row):
    if row >= SPLIT_ROW:
        return 0x1000 + tid * 16 if tid < 128 else 0x0800 + (tid - 128) * 16
    return tid * 16


def shades(snap):
    """160x144 original shades (0 white .. 3 black), as the DMG shows them."""
    vram, bgmap, bgp = bytes(snap["vram"]), snap["bgmap"], snap["bgp"]
    img = [[0] * W for _ in range(H)]
    for r in range(18):
        for c in range(20):
            px = TL.decode(vram[tile_addr(bgmap[r * 32 + c], r):][:16])
            for y in range(8):
                for x in range(8):
                    img[r * 8 + y][c * 8 + x] = (bgp >> (2 * px[y][x])) & 3
    return img


class Regions:
    """Per-pixel region names; later assignments win."""

    def __init__(self, sh):
        self.sh = sh
        self.r = [[None] * W for _ in range(H)]
        self.locked = set()

    def lock_bg(self, seeds):
        """Mark the white background reachable from seeds as bg; rects then leave it alone."""
        for seed in seeds:
            self.locked |= self.flood("bg", seed)

    def rect(self, name, x0, y0, x1, y1, only=None):
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                if (x, y) not in self.locked and (only is None or self.sh[y][x] in only):
                    self.r[y][x] = name

    def spans(self, name, rows, only=None):
        """rows: {y: [(x0, x1), ...]} inclusive spans."""
        for y, spans in rows.items():
            for x0, x1 in spans:
                self.rect(name, x0, y, x1, y, only)

    def px(self, name, pts):
        for x, y in pts:
            self.r[y][x] = name

    def flood(self, name, seed, box=(0, 0, W - 1, H - 1)):
        """Same-shade 4-connected component of seed, clipped to box."""
        x0, y0, x1, y1 = box
        sx, sy = seed
        s = self.sh[sy][sx]
        seen = {seed}
        q = deque([seed])
        while q:
            x, y = q.popleft()
            self.r[y][x] = name
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if x0 <= nx <= x1 and y0 <= ny <= y1 and (nx, ny) not in seen and self.sh[ny][nx] == s:
                    seen.add((nx, ny))
                    q.append((nx, ny))
        return seen


# Mario's sideburn: the face's shade, or with P2_TITLE_HAIR=dark the ink of his mustache and of the
# hair under his helmet's brim (the build keeps the shade)
HAIR = "ink" if os.environ.get("P2_TITLE_HAIR") == "dark" else "skinshade"

# region -> colors for shades (white, light, dark, black)
REGION_COLORS = {
    "bg":         ("bg", "TODO", "TODO", "ink"),
    "white":      ("white", "TODO", "TODO", "ink"),
    "text":       ("bg", "bg", "TODO", "ink"),
    "logo":       ("paper", "grid", "royal", "ink"),
    "letter":     ("lfill", "grid", "ink", "ink"),
    "two":        ("bg", "paper", "red", "red"),
    "w_hat":      ("yellow", "tan", "brown", "brown"),
    "w_hatW":     ("yellow", "tan", "purple", "brown"),
    "w_visorline": ("yellow", "tan", "ink", "ink"),
    "w_hatunder": ("yellow", "brown", "brown", "brown"),
    "w_skin":     ("skin", "skin", "skinshade", "ink"),
    "w_skinlit":  ("skin", "skinshade", "skinshade", "ink"),
    "w_nose":     ("skin", "pink", "rose", "ink"),
    "w_mouth":    ("white", "skin", "skinshade", "ink"),
    "w_shirt":    ("white", "yellow", "ink", "ink"),
    "w_overall":  ("yellow", "purple", "purple", "ink"),
    # the gloves' and fists' outlines are ink, never the sky (no color is left in their cells for the folds)
    "w_glove":    ("white", "white", "ink", "ink"),
    "m_helmet":   ("tan", "skinshade", "ink", "ink"),
    "m_hair":     ("skin", "skinshade", HAIR, "ink"),
    "m_tuft":     ("skin", "skinshade", "ink", "ink"),
    "m_face":     ("skin", "skinshade", "skinshade", "ink"),
    "m_ear":      ("skin", "skin", "skinshade", "ink"),
    "m_iris":     ("white", "royal", "skinshade", "ink"),
    "m_tongue":   ("white", "red", "red", "ink"),
    # the open mouth's inside around the teeth: red and ink, so the teeth read as teeth and not
    # as white on his face
    "m_mouth":    ("white", "red", "ink", "ink"),
    "m_mouthedge": ("ink", "ink", "ink", "ink"),
    "m_scarf":    ("white", "red", "red", "ink"),
    # his gloves white with Mario's Picross's glove shading; the regions keep to the fists' own
    # outlines, so no straight edge makes a white box on his front
    "m_glove":    ("white", "gtan", "ink", "ink"),
    "m_pack":     ("tan", "skinshade", "ink", "ink"),
    "m_shirt":    ("tan", "skinshade", "ink", "ink"),
    "silhouette": ("bg", "shadow", "shadow", "ink"),
}

# Nintendo's own SGB palette for this screen colors exactly these iris pixels blue
MARIO_IRIS = [(117, 93), (118, 93), (117, 94), (116, 95), (126, 96), (127, 96), (125, 97),
              (124, 98), (124, 99), (124, 100), (124, 101), (124, 102), (125, 103)]


def paint_wario(R):
    R.lock_bg([(0, 70), (60, 66), (64, 100), (71, 143)])
    R.rect("w_skin", 0, 79, 63, 117)

    # Hat: everything above the visor's lower edge; its shaded underside on the left
    R.rect("w_hat", 14, 64, 52, 81)
    R.rect("w_hatunder", 11, 79, 21, 82, only=(1,))
    R.rect("w_skin", 0, 79, 10, 106)
    R.rect("w_skin", 49, 79, 63, 104)
    R.rect("w_skinlit", 47, 82, 63, 104)
    R.rect("w_skinlit", 51, 79, 63, 81)
    R.rect("w_hat", 47, 79, 52, 81, only=(0,))
    R.rect("w_hat", 49, 79, 51, 79, only=(2,))

    # The visor's lower edge is one line with the black brim under it
    R.rect("w_visorline", 11, 81, 47, 81, only=(2, 3))
    R.rect("w_visorline", 14, 82, 17, 82, only=(2,))
    R.rect("w_visorline", 12, 83, 13, 83, only=(2,))

    # the W's right point reaches x 47, as on the painted title
    R.rect("w_hatW", 34, 72, 47, 77, only=(2,))
    for seed in ((29, 86), (46, 87), (30, 89), (42, 89), (38, 90), (44, 90)):
        R.flood("white", seed)
    for seed in ((33, 96), (40, 96)):
        R.flood("w_nose", seed, (29, 90, 50, 104))

    # Teeth: upper and lower rows; the chin below the lip line is lit skin
    R.rect("w_mouth", 17, 102, 56, 111, only=(0, 2))
    R.rect("w_skin", 31, 101, 44, 104, only=(2,))
    R.rect("w_skinlit", 24, 112, 50, 117, only=(0, 1, 2))

    # Shirt: left arm and shoulder, collar, right shoulder, sleeve
    R.rect("w_shirt", 0, 107, 18, 133, only=(1, 2, 3))
    R.rect("w_shirt", 28, 118, 51, 121, only=(1,))
    R.rect("w_shirt", 52, 111, 71, 133, only=(1, 2))

    # Overalls: straps and bib, two yellow buttons
    R.rect("w_overall", 18, 112, 28, 125, only=(2,))
    R.rect("w_overall", 49, 112, 57, 125, only=(2,))
    R.rect("w_overall", 9, 122, 58, 143, only=(2,))
    R.rect("w_overall", 21, 118, 26, 125, only=(0,))
    R.rect("w_overall", 51, 118, 56, 125, only=(0,))

    # Gloves: the left one at the corner; the right fist with its thumb up beside the sleeve
    R.rect("w_glove", 0, 134, 10, 143)
    R.rect("w_glove", 60, 125, 71, 143)
    R.rect("w_glove", 58, 142, 59, 143)
    R.rect("w_shirt", 59, 104, 63, 131, only=(1,))
    R.rect("w_shirt", 63, 124, 64, 130, only=(2,))


def paint_mario(R):
    R.lock_bg([(100, 76), (159, 76), (96, 100), (159, 110)])
    R.rect("m_face", 100, 86, 137, 121)
    R.rect("m_helmet", 108, 76, 155, 87)
    R.spans("m_helmet", {88: [(126, 155)], 89: [(127, 155)], 90: [(128, 155)], 91: [(129, 155)],
                         92: [(130, 155)], 93: [(131, 155)], 94: [(132, 155)], 95: [(133, 155)],
                         96: [(134, 155)], 97: [(135, 143)], 98: [(136, 143)], 99: [(137, 143)],
                         100: [(139, 143)], 101: [(140, 143)], 102: [(140, 143)], 103: [(141, 143)],
                         104: [(141, 143)]})
    R.rect("m_tuft", 110, 86, 116, 93, only=(2,))
    R.rect("m_hair", 131, 98, 139, 110, only=(2,))
    R.rect("m_ear", 136, 105, 143, 119)
    R.rect("m_ear", 141, 104, 143, 104, only=(1,))

    # Eye whites and teeth: the small white areas closed in on the face
    for seed in ((117, 91), (114, 92), (116, 92), (129, 92), (125, 93), (115, 94), (117, 96),
                 (123, 96), (122, 98), (126, 100), (123, 103), (109, 113), (113, 113),
                 (121, 113), (119, 114), (116, 115), (107, 119)):
        R.flood("white", seed)

    # the mouth's white band ends at (116, 119), joined to it only by a corner
    R.px("white", [(116, 119)])
    R.px("m_iris", MARIO_IRIS)
    R.rect("m_tongue", 117, 116, 121, 119, only=(1, 2))
    R.spans("m_mouth", {112: [(105, 119)], 113: [(105, 119)], 114: [(105, 119)], 115: [(105, 119)],
                        116: [(105, 116)]},
            only=(1, 2))
    R.spans("m_mouthedge", {117: [(105, 116)], 118: [(105, 116)], 119: [(109, 116)]}, only=(1, 2))
    R.px("m_mouthedge", [(105, 119), (106, 119)])
    R.rect("m_glove", 96, 120, 143, 143)
    R.rect("m_glove", 100, 120, 116, 121)
    R.rect("m_shirt", 128, 120, 143, 143)
    R.spans("m_scarf", {121: [(126, 130)], 122: [(125, 128)], 123: [(124, 126)], 124: [(117, 127)],
                        125: [(117, 126)], 126: [(118, 125)], 127: [(118, 124)], 128: [(118, 123)],
                        129: [(119, 122)], 130: [(119, 120)]}, only=(1, 2))
    R.rect("m_pack", 144, 88, 159, 143)
    fists(R)


# Mario's fists' white areas (the left fist; the right one and its thumb's pieces), and the
# chest's between them, below the scarf
FIST_SEEDS = [(104, 124), (137, 124), (132, 126), (130, 132), (128, 136), (132, 137)]
CHEST_SEEDS = [(113, 124), (112, 131)]


def fists(R, box=(94, 118, 147, 143)):
    """Glove or jacket for the pixels the rects made either: the fists' white areas from their
    seeds, every other white area the chest's, and each line or shading pixel the region of the
    nearest white area."""
    x0, y0, x1, y1 = box
    sh = R.sh
    owner = {}
    q = deque()
    for name, seeds in (("m_glove", FIST_SEEDS), ("m_shirt", CHEST_SEEDS)):
        for sx, sy in seeds:
            assert sh[sy][sx] == 0, (sx, sy)
            stack = [(sx, sy)]
            while stack:
                x, y = stack.pop()
                if (x, y) in owner:
                    continue
                owner[x, y] = name
                q.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if x0 <= nx <= x1 and y0 <= ny <= y1 and sh[ny][nx] == 0 and (nx, ny) not in owner:
                        stack.append((nx, ny))

    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if sh[y][x] == 0 and (x, y) not in owner and R.r[y][x] == "m_glove":
                owner[x, y] = "m_shirt"
                q.append((x, y))

    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if x0 <= nx <= x1 and y0 <= ny <= y1 and (nx, ny) not in owner and sh[ny][nx] != 0:
                owner[nx, ny] = owner[x, y]
                q.append((nx, ny))

    for (x, y), name in owner.items():
        # the left fist ends at its black edge (x 111); the thumb's column at x 127 and the
        # chest's shading beside the right fist keep any cell from needing fist, chest and scarf
        if name == "m_glove" and x == 127:
            name = "m_shirt"
        elif name == "m_shirt" and (x <= 111 or (128 <= x <= 135 and sh[y][x] == 1)):
            name = "m_glove"
        if R.r[y][x] in ("m_glove", "m_shirt"):
            R.r[y][x] = name


def paint_logo(R):
    sh = R.sh
    R.rect("logo", 0, 0, W - 1, 63)

    # Letter fills: white areas closed in by outline only (counters show the grid, fills don't)
    seen = set()
    for y in range(8, 64):
        for x in range(W):
            if sh[y][x] != 0 or (x, y) in seen:
                continue
            comp = set()
            q = deque([(x, y)])
            comp.add((x, y))
            touches_grid = edge = False
            while q:
                cx, cy = q.popleft()
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if not (0 <= nx < W and 0 <= ny < 64):
                        edge = True
                        continue
                    if sh[ny][nx] == 0:
                        if (nx, ny) not in comp:
                            comp.add((nx, ny))
                            q.append((nx, ny))
                    elif sh[ny][nx] == 1:
                        touches_grid = True

            seen |= comp
            if not touches_grid and not edge and len(comp) > 4:
                R.px("letter", comp)
                for cx, cy in comp:
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            if sh[cy + dy][cx + dx] == 2:
                                R.r[cy + dy][cx + dx] = "letter"

    # Shading pixels on letter corners join the outline; filled squares are solid 4x4 blocks
    for y in range(8, 64):
        for x in range(1, W - 1):
            if sh[y][x] == 2 and R.r[y][x] == "logo":
                runs = sum(sh[y + dy][x + dx] == 2 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if runs < 2:
                    R.r[y][x] = "letter"

    # The "2": its black body plus the shading pixels around it that aren't grid lines
    body = R.flood("two", (75, 62), (60, 56, 104, 95))
    for y in range(52, 96):
        for x in range(58, 106):
            if sh[y][x] in (1, 2) and (x, y) not in body:
                near = any((x + dx, y + dy) in body for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                gridline = sh[y][x] == 1 and y < 64 and (x % 6 == 0 or y % 6 == 5)
                if near and not gridline and y > 55:
                    R.r[y][x] = "two"


def paint_text(R):
    # from x 96 the line runs over Mario's shirt, whose white is the box there (as on a DMG)
    R.rect("text", 41, 134, 95, 142, only=(0, 3))
    R.rect("text", 96, 134, 118, 142, only=(3,))
    R.rect("text", 41, 134, 70, 142, only=(1,))


# Per-cell merges where a cell would need more than 4 colors: {(row, col): {from: to}}.
# A key (from, shade) merges only the pixels of that original shade.
# The background takes these merges; sprites show the merged pixels' real colors
CELL_MERGES = {
    # Mario's hair tuft meets the sky at two pixels beside his eye
    (11, 14): {"bg": "ink"},
    # Wario's right mouth corner: the collar's two corner pixels join the outline
    (13, 6): {("yellow", 1): "ink"},
}


def apply_merges(cols, merges, bg, sh=None):
    names = dict(C, bg=bg)
    for (r, c), m in merges.items():
        for y in range(r * 8, r * 8 + 8):
            for x in range(c * 8, c * 8 + 8):
                v = cols[y][x]
                for key, to in m.items():
                    frm, shade = key if isinstance(key, tuple) else (key, None)
                    if v == names[frm] and (shade is None or sh[y][x] == shade):
                        cols[y][x] = names[to]
                        break
    return cols


def paint(snap, unlocked):
    sh = shades(snap)
    R = Regions(sh)
    R.rect("bg", 0, 0, W - 1, H - 1)
    paint_logo(R)
    if unlocked:
        paint_wario(R)
    else:
        R.lock_bg([(0, 70), (60, 66), (64, 100), (71, 143)])
        two = [(x, y) for y in range(64, H) for x in range(73) if R.r[y][x] == "two"]
        R.rect("silhouette", 0, 64, 72, 143, only=(1, 2))
        # the 2's soft left edge stays the 2's red and background, not specks of his shadow
        R.px("two", two)
    paint_mario(R)
    paint_text(R)
    return sh, R.r


# The DX mark under the 2 (cells r12-r13, c8-c11): white letters with an ink outline like the
# logo's, and one red drop shadow down and to the right of both letters
DX_D = [
    "#######..",
    "########.",
    "###..####",
    "###...###",
    "###...###",
    "###...###",
    "###..####",
    "########.",
    "#######..",
]
DX_X = [
    "###....###",
    "####..####",
    ".###..###.",
    "..######..",
    "...####...",
    "..######..",
    ".###..###.",
    "####..####",
    "###....###",
]
DX_AT = ((70, 99), (82, 99))


def dx_mark():
    """{(x, y): color name} for the mark's pixels."""
    fill = set()
    for art, (left, top) in zip((DX_D, DX_X), DX_AT):
        for y, row in enumerate(art):
            for x, ch in enumerate(row):
                if ch == "#":
                    fill.add((left + x, top + y))
    near = {(x + dx, y + dy) for x, y in fill for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    outline = near - fill
    shadow = {(x + 1, y + 1) for x, y in fill | outline} - fill - outline
    out = {p: "red" for p in shadow}
    out.update({p: "ink" for p in outline})
    out.update({p: "white" for p in fill})
    return out


# The hand-painted title's own pixels, after the regions: (variants, color, pixels). Each pixel takes the color that
# covers most of it in the painting, snapped to the title's colors. It was painted with Wario unlocked; Mario is the
# same on both titles, so his pixels go on the locked one too.
BOTH = ("locked", "unlocked")
LOCKED = ("locked",)
UNLOCKED = ("unlocked",)
TOUCHUPS = [
    # Wario's hat: the brim's right end is brown under the yellow, with its black edge below
    (UNLOCKED, "brown", [(51, 80), (52, 80), (53, 80), (53, 81), (54, 81)]),
    (UNLOCKED, "ink", [(50, 82), (51, 82), (54, 82), (51, 83), (52, 83), (53, 83), (54, 83)]),
    (UNLOCKED, "yellow", [(52, 82), (53, 82)]),
    # the brim's underside is a brown band over his brows, across his forehead and down its left side
    (UNLOCKED, "brown", [(21, 82), (22, 82), (34, 82), (35, 82), (36, 82), (37, 82), (38, 82),
                         (39, 82), (40, 82), (41, 82), (42, 82), (43, 82), (44, 82), (45, 82),
                         (46, 82), (14, 83), (15, 83), (16, 83), (17, 83), (18, 83), (19, 83),
                         (20, 83), (21, 83), (13, 84), (14, 84), (15, 84), (16, 84), (17, 84),
                         (14, 85)]),
    # the bridge of his nose between his eyes is shade, not white
    (UNLOCKED, "skinshade", [(38, 90), (39, 90), (40, 90)]),
    # the right corner of his grin is skin, not teeth
    (UNLOCKED, "skin", [(54, 104), (53, 105), (54, 105), (53, 106), (52, 107), (53, 107),
                        (51, 108), (52, 108), (50, 109), (51, 109), (52, 109), (49, 110),
                        (50, 110), (51, 110), (48, 111), (49, 111), (50, 111), (51, 111)]),
    # his cheek on the left reaches down to the collar in skin
    (UNLOCKED, "skin", [(16, 107), (17, 107), (18, 107), (16, 108), (17, 108), (18, 108),
                        (17, 109), (18, 109), (18, 110)]),
    # his jaw's shadow on the left
    (UNLOCKED, "skinshade", [(30, 116), (31, 116)]),
    # Mario's eye: the corner of its white is shade, and the iris is fuller
    (BOTH, "skinshade", [(129, 92)]),
    (BOTH, "royal", [(125, 96), (128, 97), (125, 98)]),
    # his ear's edge is shade
    (BOTH, "skinshade", [(141, 104), (142, 104), (143, 104), (143, 105), (143, 114), (142, 115),
                         (143, 115), (142, 116), (143, 116)]),
    # his open mouth: a shade upper lip under the mustache, skin lower lip and chin, white teeth at
    # the top right and the tongue, and the chin's skin below it over the collar
    (BOTH, "skinshade", [(107, 112), (109, 112), (113, 112), (118, 112), (119, 112), (106, 113),
                         (107, 113), (110, 113), (111, 113), (112, 113), (114, 113), (115, 113),
                         (116, 113), (117, 113), (106, 114), (107, 114), (108, 114), (106, 115),
                         (107, 115), (108, 115), (109, 115), (106, 116), (107, 116), (108, 116)]),
    (BOTH, "skin", [(109, 113), (113, 113), (110, 114), (111, 114), (112, 114), (113, 114),
                    (111, 115), (112, 115), (113, 115), (114, 115), (112, 116), (113, 116),
                    (114, 116), (113, 117), (114, 117), (115, 117), (115, 118), (116, 119),
                    (117, 119), (116, 120), (117, 120), (118, 120), (119, 120), (120, 120),
                    (121, 120), (122, 120), (123, 120), (124, 120), (125, 120), (117, 121),
                    (118, 121), (119, 121), (120, 121), (121, 121), (122, 121), (123, 121),
                    (124, 121), (118, 122), (119, 122), (120, 122), (121, 122), (122, 122)]),
    (BOTH, "white", [(120, 113), (118, 114), (121, 114)]),
    (BOTH, "tan", [(107, 119), (106, 120), (107, 120), (111, 120), (111, 121), (111, 122)]),
    # his neck under the ear is the collar's light tan
    (BOTH, "gtan", [(135, 117), (134, 118), (135, 118), (136, 118), (133, 119), (134, 119),
                    (135, 119), (136, 119), (137, 119)]),
    # the left fist's edges and the jacket beside it, and the jacket around the letters' ends
    (BOTH, "skinshade", [(111, 130)]),
    (BOTH, "gtan", [(109, 135), (110, 135)]),
    (BOTH, "tan", [(106, 136), (111, 136), (106, 137), (106, 138), (106, 139), (106, 140),
                   (111, 140), (107, 141), (108, 141), (109, 141), (110, 141)]),
    # the right fist's thumb and the jacket under it are tan with their lines, not white patches
    (BOTH, "skinshade", [(132, 126)]),
    (BOTH, "tan", [(130, 131), (131, 131), (128, 132), (129, 132), (130, 132), (131, 132),
                   (128, 133), (129, 133), (130, 133), (131, 133), (132, 133), (128, 135),
                   (129, 135), (130, 135), (128, 136), (129, 136), (130, 136), (132, 136),
                   (128, 137), (129, 137), (130, 137), (132, 137), (128, 138), (129, 138),
                   (130, 138), (132, 138), (134, 138), (129, 139), (130, 139), (132, 139),
                   (134, 139), (135, 139), (136, 139), (137, 139), (139, 139), (140, 139),
                   (128, 140), (138, 140), (139, 140), (140, 140), (128, 141), (129, 141),
                   (130, 141), (131, 141), (132, 141), (133, 141), (134, 141), (135, 141),
                   (136, 141), (137, 141), (138, 141), (139, 141)]),
]


def touch_up(cols, variant, bg, sh, reg):
    """The painted pixels over the regions.
    A painted pixel under an overlay sprite leaves the sprite, and the background shows it."""
    names = dict(C, bg=bg)
    done = set()
    for variants, name, pts in TOUCHUPS:
        if variant in variants:
            for x, y in pts:
                assert (x, y) not in done, f"{variant} ({x}, {y}) is painted twice"
                done.add((x, y))
                if reg[y][x] in OVERLAY_REGIONS and sh[y][x] in (1, 2):
                    reg[y][x] = "painted"
                assert cols[y][x] != names[name], f"{variant} ({x}, {y}) is already {name}"
                cols[y][x] = names[name]
    return cols


def background_colors(cols, sh, reg):
    """The colors the background layer must show: overlay pixels become ANY."""
    out = [row[:] for row in cols]
    for y in range(H):
        for x in range(W):
            if reg[y][x] in OVERLAY_REGIONS and sh[y][x] in (1, 2):
                out[y][x] = ANY
    return out


def colors(sh, reg, bg, paper, blend=False):
    c0, r0, c1, r1 = SHEET
    pal = dict(C, bg=bg, grid=paper if blend else bg, paper=paper, lfill=paper)
    out = [[0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            name = REGION_COLORS[reg[y][x]][sh[y][x]]
            if name in ("bg", "paper"):
                on_sheet = c0 * 8 <= x < c1 * 8 + 8 and r0 * 8 <= y < r1 * 8 + 8
                name = "paper" if on_sheet and not blend else "bg"
            out[y][x] = pal[name]
    for (x, y), name in dx_mark().items():
        out[y][x] = pal[name]
    return out


INF = 10 ** 9

# Allowed per-pixel substitutions when a cell can't have all its colors, with their cost
SUBST = {
    ("skinshade", "ink"): 3, ("brown", "ink"): 4, ("tan", "brown"): 3, ("royal", "ink"): 6,
    ("royal", "bg"): 1, ("tan", "white"): 6, ("skinshade", "brown"): 3, ("brown", "skinshade"): 3,
    ("tan", "skinshade"): 5, ("skinshade", "tan"): 5, ("purple", "ink"): 7, ("tan", "yellow"): 4,
    ("brown", "tan"): 4, ("skin", "skinshade"): 6, ("skinshade", "skin"): 5, ("red", "pink"): 4,
    ("pink", "red"): 4, ("yellow", "white"): 7, ("white", "yellow"): 7, ("white", "skin"): 9,
    ("skin", "white"): 9, ("bg", "white"): 6,
    ("shadow", "ink"): 8, ("shadow", "purple"): 3,
    ("gtan", "tan"): 4, ("tan", "gtan"): 3, ("skinshade", "gtan"): 6, ("gtan", "white"): 8,
    ("red", "tan"): 12,
}


OVERLAY_REGIONS = ("w_nose", "w_hatW", "m_iris", "m_tongue")
ANY = -1  # a background pixel hidden under an overlay sprite


def subst_cost(a, b, names):
    if a == b or a == ANY:
        return 0
    return SUBST.get((names[a], names[b]), INF)


# ---------------------------------------------------------------------------------------------
# Building the ROM data
# ---------------------------------------------------------------------------------------------

# Overlay sprites: region -> (OBJ palette, {shade: raw color index})
OVERLAY_PAL = {"w_nose": 2, "m_iris": 3, "m_tongue": 3, "w_hatW": 5}
OBJ_COLORS = {
    0: ("white", "royal", "ink"),     # PUSH START (OBP0: raw 1 white, 2 dark gray, 3 black)
    1: ("skin", "skinshade", "ink"),  # Mario's blink: eyelid, its shading, outline
    2: ("pink", "rose", "ink"),       # Wario's nose
    3: ("royal", "red", "ink"),       # Mario's irises and tongue
    4: ("skin", "skinshade", "ink"),  # Wario's blink (OBP1: raw 1 white, 2 light gray, 3 black)
    5: ("purple", "white", "ink"),    # the W on Wario's hat
    6: ("brown", "tan", "yellow"),
    7: ("bg", "white", "yellow"),
}
RESIDUAL_PALS = (4, 6, 7, 5, 2, 3)  # sprites that show what no background palette can
OVERLAY_FIRST = 13  # the game's title sprites use OAM slots 0-12
OVERLAY_SLOTS = 40 - OVERLAY_FIRST

# The game's own title sprites per scanline (most at once, measured over 1500 frames and START):
# blinks and PUSH START. A line shows at most 10 sprites, the game's first.
GAME_SPRITES = {"locked": [(89, 104, 2), (116, 123, 9)],
                "unlocked": [(84, 93, 3), (94, 104, 2), (116, 123, 9)]}


def overlay_sprites(cols, sh, reg):
    """8x8 sprites for the overlay pixels: [(x, y, OBJ palette, 8x8 raw pixels)]."""
    by_pal = {}
    for y in range(H):
        for x in range(W):
            r = reg[y][x]
            if r in OVERLAY_PAL and sh[y][x] in (1, 2):
                by_pal.setdefault(OVERLAY_PAL[r], {})[x, y] = cols[y][x]

    out = []
    for pal, pix in sorted(by_pal.items()):
        names = [None] + [C[n] for n in OBJ_COLORS[pal]]
        # split into connected groups so separate features get their own boxes
        todo = set(pix)
        while todo:
            seed = todo.pop()
            group = {seed}
            stack = [seed]
            while stack:
                cx, cy = stack.pop()
                for nx in range(cx - 8, cx + 9):
                    for ny in range(cy - 8, cy + 9):
                        if (nx, ny) in todo:
                            todo.discard((nx, ny))
                            group.add((nx, ny))
                            stack.append((nx, ny))

            x0 = min(x for x, _ in group)
            y0 = min(y for _, y in group)
            x1 = max(x for x, _ in group)
            y1 = max(y for _, y in group)

            # Mario's tongue's sprite ends on its last line (112-119), so PUSH START's lines
            # below it keep a sprite for his scarf's tip
            if y1 - y0 < 8 and all(reg[gy][gx] == "m_tongue" for gx, gy in group):
                y0 = y1 - 7
            for by in range(y0, y1 + 1, 8):
                for bx in range(x0, x1 + 1, 8):
                    px = [[0] * 8 for _ in range(8)]
                    used = False
                    for yy in range(8):
                        for xx in range(8):
                            p = (bx + xx, by + yy)
                            if p in group:
                                px[yy][xx] = names.index(pix[p])
                                used = True
                    if used:
                        out.append((bx, by, pal, px))

    return out


def residual_sprites(target, img, skip, budget, names):
    """8x8 sprites for pixels the background shows wrong: [(x, y, OBJ palette, px)], left over.

    budget: free sprites per scanline, used up as sprites are placed.
    """
    todo = {}
    for y in range(H):
        for x in range(W):
            if (x, y) not in skip and target[y][x] != ANY and target[y][x] != img[y][x]:
                todo[x, y] = target[y][x]
    pals = {p: [names[n] for n in OBJ_COLORS[p]] for p in RESIDUAL_PALS}
    # a pixel on a line with one sprite or none to spare counts for more: the sprite that takes
    # such a line's last slot covers as many of its wrong pixels as it can
    tight = [50 if n <= 1 else 1 for n in budget]
    out, left = [], []

    def place(got, pal, x0, y0):
        cols = pals[pal]
        tile = [[0] * 8 for _ in range(8)]
        for x, y in got:
            tile[y - y0][x - x0] = cols.index(todo.pop((x, y))) + 1
        for ly in range(y0, min(H, y0 + 8)):
            budget[ly] -= 1
        out.append((x0, y0, pal, tile))

    # first the lines with one sprite to spare (PUSH START's): of every sprite that could take
    # such a line's last slot, the one that puts back the most of their wrong pixels
    while True:
        best, seen = None, set()
        for px, py in [p for p in todo if budget[p[1]] == 1]:
            for pal, cols in pals.items():
                if todo[px, py] not in cols:
                    continue
                for y0 in range(max(0, py - 7), py + 1):
                    if min(budget[y0:min(H, y0 + 8)]) <= 0:
                        continue
                    for x0 in range(max(-7, px - 7), px + 1):
                        if (pal, x0, y0) in seen:
                            continue
                        seen.add((pal, x0, y0))
                        got = [(x, y) for y in range(y0, y0 + 8) for x in range(x0, x0 + 8)
                               if todo.get((x, y)) in cols]
                        score = sum(tight[y] for _, y in got)
                        if best is None or score > best[4]:
                            best = (got, pal, x0, y0, score)

        if best is None:
            break
        place(*best[:4])

    while todo:
        px, py = min(todo, key=lambda p: (p[1], p[0]))
        best = None
        for pal, cols in pals.items():
            if todo[px, py] not in cols:
                continue
            for y0 in range(max(0, py - 7), py + 1):
                if min(budget[y0:min(H, y0 + 8)]) <= 0:
                    continue
                for x0 in range(max(-7, px - 7), px + 1):
                    got = [(x, y) for y in range(y0, y0 + 8) for x in range(x0, x0 + 8)
                           if todo.get((x, y)) in cols]
                    score = sum(tight[y] for _, y in got)
                    if best is None or score > best[4]:
                        best = (got, pal, x0, y0, score)

        if best is None:
            left.append((px, py))
            del todo[px, py]
            continue
        place(*best[:4])

    return out, left


def build_package(snaps, option, specs):
    """Everything the ROM needs for both title variants with background `option`.

    specs: {"locked"|"unlocked": {"slots", "swaps", "halves"}} (see schedule())
    """
    bg, paper = BG_OPTIONS[option]
    names = dict(C, bg=bg, paper=paper)
    inv = {v: k for k, v in names.items()}

    def rgb(p):
        return [names[n] for n in p.split(",")]

    variants = {}
    # the unlocked title first: a locked cell that shows the same colors as the unlocked one, with
    # the same palettes on its lines, takes the same slot, so the two titles share its tile (the
    # logo and Mario; Bank 1 has no room for two sets)
    for variant in ("unlocked", "locked"):
        spec = specs[variant]
        rgb_spec = {"slots": [rgb(p) for p in spec["slots"]],
                    "swaps": [(s, line, rgb(p)) for s, line, p in spec.get("swaps", ())],
                    "halves": [(s, line, rgb(p)) for s, line, p in spec.get("halves", ())]}
        sh, reg = paint(snaps[variant], variant == "unlocked")
        target = touch_up(colors(sh, reg, bg, paper, option in BLEND), variant, bg, sh, reg)
        cols = apply_merges([row[:] for row in target], CELL_MERGES, bg, sh)
        bgc = background_colors(cols, sh, reg)
        overlays = overlay_sprites(cols, sh, reg)
        budget = [10] * H
        for y0, y1, n in GAME_SPRITES[variant]:
            for ly in range(y0, y1 + 1):
                budget[ly] -= n
        for (x, y, pal, px) in overlays:
            for ly in range(max(0, y), min(H, y + 8)):
                budget[ly] -= 1

        # a wrong pixel on a line with no sprite to spare stays wrong
        weight = [1 if n > 0 else 50 for n in budget]
        lines = schedule(rgb_spec)
        force = {}
        if variant == "locked":
            U = variants["unlocked"]
            for (r, c), slot in U["choice"].items():
                ys = range(r * 8, r * 8 + 8)
                if all(bgc[y][c * 8:c * 8 + 8] == U["bgc"][y][c * 8:c * 8 + 8] and
                       lines[y][slot] is not None and lines[y][slot] == U["rows"][y][slot] for y in ys):
                    force[r, c] = slot

        img, choice, index = fit_lines(bgc, lines, inv, weight, force)
        cells = {}
        for r in range(18):
            for c in range(20):
                px = [index[r * 8 + y][c * 8:c * 8 + 8] for y in range(8)]
                cells[r, c] = (choice[r, c], TL.encode(px))
        skip = {(x, y) for y in range(H) for x in range(W)
                if reg[y][x] in OVERLAY_REGIONS and sh[y][x] in (1, 2)}
        extra, left = residual_sprites(target, img, skip, budget, names)

        # more sprites than the OAM has room for: the ones that put back the fewest pixels give
        # way, and so does every pixel no sprite could reach; the title shows the background's
        # color there, and that's what the design keeps
        room = OVERLAY_SLOTS - len(overlays)
        extra.sort(key=lambda e: (-sum(v != 0 for row in e[3] for v in row), e[1], e[0]))
        for x0, y0, pal, px in extra[room:]:
            left += [(x0 + x, y0 + y) for y in range(8) for x in range(8) if px[y][x]]
        del extra[room:]
        for x, y in left:
            target[y][x] = img[y][x]
        variants[variant] = dict(cells=cells, rows=lines, spec=rgb_spec, cols=target, overlays=overlays + extra,
                                 choice=choice, bgc=bgc)

    # Overlay tiles take the first Bank-1 slots; rows 0-5 use $8000 addressing, rows 6-17 $8800
    # (rows 6-7 sit in slots 128-255, which both addressings reach, in case the split runs late)
    slots = {}
    order = []
    for v in variants.values():
        for (x, y, pal, px) in v["overlays"]:
            t = TL.encode(px)
            if t not in slots:
                slots[t] = len(order)
                order.append(t)

    n_overlay = len(order)
    need = {}
    for v in variants.values():
        for (r, c), (p, t) in v["cells"].items():
            need.setdefault(t, set()).add("top" if r < 6 else "mid" if r < 8 else "bottom")
    free = {"low": list(range(n_overlay, 128)), "mid": list(range(128, 256)), "high": list(range(256, 384))}
    assign = {}
    for t, where in sorted(need.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        # an overlay's tile in a low slot serves the background only on rows 0-5 ($8000)
        if t in slots and where == {"top"}:
            assign[t] = slots[t]
            continue
        if "mid" in where or ("top" in where and "bottom" in where):
            pool = ["mid"]
        elif "top" in where:
            pool = ["low", "mid"]
        else:
            pool = ["high", "mid"]

        for k in pool:
            if free[k]:
                assign[t] = free[k].pop(0)
                break
        else:
            raise ValueError("title needs more Bank-1 tiles than VRAM holds")

    top = max(assign.values()) + 1
    block = bytearray(top * 16)
    for t, s in list(slots.items()) + list(assign.items()):
        block[s * 16:s * 16 + 16] = t

    maps, attrs = {}, {}
    for name, v in variants.items():
        m, a = bytearray(), bytearray()
        for r in range(18):
            for c in range(20):
                p, t = v["cells"][r, c]
                s = assign[t]
                m.append(s if r < 6 else (s - 256 if s >= 256 else s))
                a.append(0x08 | p if p else 0x08)
        maps[name], attrs[name] = bytes(m), bytes(a)

    oam = {}
    for name, v in variants.items():
        ents = bytearray()
        for (x, y, pal, px) in v["overlays"]:
            ents += bytes((y + 16, x + 8, slots[TL.encode(px)], 0x08 | pal))
        assert len(ents) <= OVERLAY_SLOTS * 4, f"{name}: {len(ents) // 4} overlay sprites"
        ents += bytes((0xF0, 0xF0, 0, 0)) * (OVERLAY_SLOTS - len(ents) // 4)
        oam[name] = bytes(ents)

    obj = [tuple(names[n] for n in OBJ_COLORS.get(i, ("white", "white", "ink"))) for i in range(8)]
    return dict(names=names, tiles=bytes(block), maps=maps, attrs=attrs, oam=oam, obj=obj, variants=variants)


def schedule(spec):
    """Per scanline, the 8 palettes the hardware holds (None where a slot is half reloaded).

    spec["swaps"]: (slot, line, palette): 4 bytes in this line's HBlank and 4 in the next's, so
    the next line shows a mix and the one after that the new palette.
    spec["halves"]: (slot, line, palette): the new palette differs in one half (colors 0-1 or
    2-3), written in this line's HBlank; it shows from the next line.
    """
    events = [(line, slot, new, 2) for slot, line, new in spec["swaps"]]
    events += [(line, slot, new, 1) for slot, line, new in spec["halves"]]
    lines = [list(spec["slots"]) for _ in range(H)]
    for line, slot, new, n in sorted(events, key=lambda e: e[0]):
        for ly in range(line + 1, H):
            lines[ly][slot] = None if ly < line + n else new
    return lines


def fit_lines(cols, lines, names, weight, force=None):
    """Per cell, the slot whose palettes (on each of its lines) show it best, or the slot `force`
    gives it ({(r, c): slot}).

    Returns (image, {(r, c): slot}, per-pixel color index).
    """
    img = [row[:] for row in cols]
    index = [[0] * W for _ in range(H)]
    choice = {}
    memo = {}

    def near(v, pal):
        key = (v, tuple(pal))
        if key not in memo:
            memo[key] = min((subst_cost(v, q, names), i) for i, q in enumerate(pal))
        return memo[key]

    for r in range(18):
        for c in range(20):
            best = None
            for slot in ([force[r, c]] if force and (r, c) in force else range(8)):
                pals = [lines[r * 8 + y][slot] for y in range(8)]
                if any(p is None for p in pals):
                    continue
                cost = sum(near(cols[r * 8 + y][c * 8 + x], pals[y])[0] * weight[r * 8 + y]
                           for y in range(8) for x in range(8))
                if best is None or cost < best[0]:
                    best = (cost, slot, pals)

            _, slot, pals = best
            choice[r, c] = slot
            for y in range(8):
                for x in range(8):
                    i = near(cols[r * 8 + y][c * 8 + x], pals[y])[1]
                    index[r * 8 + y][c * 8 + x] = i
                    img[r * 8 + y][c * 8 + x] = pals[y][i]

    return img, choice, index


def sprite_table():
    """256 bytes, tile -> OBJ palette for the game's own title sprites (OBP1 adds 4 in ColorOAM)."""
    t = bytearray(256)
    for tile in range(48, 54):
        t[tile] = 1  # Mario's blink
    # the walking characters on the maps and in the rooms (design/palettes.py CHAR_*)
    import palettes as P
    for pal, tiles in ((1, P.CHAR_CAP), (2, P.CHAR_FACE), (3, P.CHAR_BODY)):
        for tile in tiles:
            assert not t[tile]
            t[tile] = pal
    return bytes(t)
