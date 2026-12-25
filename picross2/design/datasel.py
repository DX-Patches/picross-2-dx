"""The faces on DATA SELECT: Mario's and Wario's, beside each file's progress.

They are background tiles in the text rows. Each face's cells get palettes of their own, in slots of the shared theme
that only Game Select shows (written after the theme's on this screen alone, WriteDataSel). Mario takes his portrait's
colors, Wario the title's; Wario's middle cell holds seven colors, so two sprites draw his cap's brim, eyes and nose.
They sit behind the background: they show through the raw 0 pixels of his recolored tile alone, never in an empty file.
"""

import tiles as TL

BANK, TILES = 0x1C, 0x5800      # the tiles' source in the ROM
MARIO, WARIO = 3, 10            # the faces' first map columns (three each)
ROWS = (5, 11)                  # and first rows, one per file
SPRITE_TILE = 0xB0              # Wario's two sprites (VRAM bank 1, free on this screen)

HELMET, KHAKI, LINE = 0xF8D050, 0xE0B078, 0x7C4C2C
SKIN, SHADE = 0xF0B080, 0xC07048
YELLOW, TAN, BROWN = 0xF8D830, 0xD0A048, 0x885020
WHITE, PINK, ROSE = 0xF8F4E0, 0xF08098, 0xC84868

# The lower cells' colors as raw 0, 1 and 2 (3 is the box's black)
FACES = {"mario": (SHADE, HELMET, SKIN), "wario": (SHADE, TAN, SKIN)}
SPRITES = ((WHITE, PINK, ROSE), (YELLOW, YELLOW, YELLOW))


def _px(rom, tile):
    return TL.decode(rom[BANK * 0x4000 + TILES - 0x4000 + tile * 16:][:16])


def palettes(black):
    """BG 2-5 (Mario's helmet and face, Wario's cap and face) by the tiles' raw values, and the sprites' OBJ 1-2."""
    bg = [(KHAKI, HELMET, LINE, black), (*FACES["mario"], black), (TAN, YELLOW, BROWN, black), (*FACES["wario"], black)]
    return bg, [(rgb[0], *rgb) for rgb in SPRITES]


def attrs(grid):
    for row in ROWS:
        for c in range(3):
            grid[row][MARIO + c], grid[row + 1][MARIO + c] = 2, 0x08 | 3
            grid[row][WARIO + c], grid[row + 1][WARIO + c] = 4, 0x08 | 5


def build(rom):
    """(the bank-1 tiles $20-$28 as one block, the two sprites' tiles, the sprites as (x, y, tile, attributes))"""
    block = {t: [[3] * 8 for _ in range(8)] for t in range(0x20, 0x29)}     # ($28: the box's black)
    over = [[[0] * 8 for _ in range(8)] for _ in SPRITES]
    for t in range(0x20, 0x26):
        px, face = _px(rom, t), FACES["mario" if t < 0x23 else "wario"]
        for y in range(8):
            for x in range(8):
                v = px[y][x]
                if v == 3:
                    continue
                if y == 0 or t in (0x23, 0x25) and y == 1:      # the brim, Wario's sleeves
                    color = (SKIN if t < 0x23 else TAN, HELMET if t < 0x23 else YELLOW, SHADE)[v]
                elif t == 0x24 and v == 1:
                    color = WHITE
                elif t == 0x24 and y < 5:
                    color = (PINK, None, ROSE)[v]
                else:
                    color = (SKIN, SKIN, SHADE)[v]

                block[t][y][x] = face.index(color) if color in face else 0
                for sprite, rgb in zip(over, SPRITES):
                    if color in rgb and color not in face:
                        sprite[y][x] = rgb.index(color) + 1

    sprites = [((WARIO + 1) * 8 + 8, (row + 1) * 8 + 16, SPRITE_TILE + i, 0x88 | (1 + i))
               for row in ROWS for i in range(len(SPRITES))]
    return b"".join(TL.encode(block[t]) for t in sorted(block)), b"".join(TL.encode(s) for s in over), sprites
