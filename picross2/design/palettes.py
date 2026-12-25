"""Picross 2 DX (EN) - the palette themes, BG attribute maps, tile-ID LUTs, OAM sprite color tables,
and the study room's Bank-1 tiles (the title lives in title.py).
"""

import sources as S
import tiles as TL


# =============================================================================
# Palette themes
# Each theme specifies:
#   regs: (BGP, OBP0, OBP1) - the game's final steady DMG palette register values
#   bg:   8 logical 4-color palettes [white, light, dark, black]
#   obj:  8 logical 4-color palettes (OBJ0..3 for OBP0, OBJ4..7 for OBP1)
# =============================================================================


def _pad8(pals):
    out = list(pals)
    while len(out) < 8:
        out.append(out[0])
    return out


THEMES = {
    # 0: the title with Wario locked (its palettes: title.py, by build.py's title_package)
    0: {'win_attr': 0},

    # 1: How To Play Tutorial (warm parchment 5x5 board matching gameplay)
    1: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 3,
        'bg': _pad8([
            # BG0: Warm sandy-parchment 5x5 mini-Picross board matching gameplay
            (0xFFFDF6, 0xEAD6B8, 0x865A30, 0x201208),
            # BG1: Mario's portrait. Its white is both face and helmet, its light gray both the frame
            # and the helmet's shading: pale peach and tan keep the face skin-toned, not the frame
            (0xF8DCC0, 0xD8B078, 0x985830, 0x181008),
            # BG2: Right-side controls box (emerald/teal panel)
            (0xF4FCF8, 0x70C090, 0x206848, 0x0C2418),
            # BG3: Bottom tutorial text area (deep navy/ivory)
            (0xFFFCE8, 0x98B8E8, 0x385898, 0x101830),
            # BG4: Terracotta frame
            (0xFFF4DC, 0xDC9C4C, 0x944818, 0x241208),
        ]),
        'obj': _pad8([
            (0xFFF8F0, 0xFFE040, 0xE02820, 0x181008),
            (0xFFF8F0, 0xFFE040, 0xE02820, 0x181008),
            (0xFFF8F0, 0xFFE040, 0xE02820, 0x181008),
            (0xFFF8F0, 0xFFE040, 0xE02820, 0x181008),
            (0xFFF8F0, 0xFFE040, 0xE02820, 0x181008),
            (0xFFF8F0, 0xFFE040, 0xE02820, 0x181008),
            (0xFFF8F0, 0xFFE040, 0xE02820, 0x181008),
            (0xFFF8F0, 0xFFE040, 0xE02820, 0x181008),
        ]),
    },

    # 2: Game Select (Mario's side) and DATA SELECT
    2: {
        'regs': (0xD2, 0xD2, 0xE2),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: Header bar GAME SELECT (gold/crimson/navy)
            (0xFFFDF0, 0xF8D040, 0xC82820, 0x10182C),
            # BG1: Emerald-teal stone checkerboard mosaic
            (0xE8FAF0, 0x58B880, 0x1E6848, 0x0A2418),
            # BG2: Menu button bars (deep navy interior + sky-blue unselected text + white selected)
            (0xFFFDF4, 0xF0C858, 0x6CA8E8, 0x0E1A34),
            # BG3: Sculpted sandstone border blocks
            (0xFFF4DC, 0xD8A458, 0x885420, 0x201208),
        ]),
        'obj': _pad8([
            # OBJ0..3 (OBP0=$D2): Selection highlight glow (warm sunlit gold) & prompts
            (0xFFFDF0, 0xFFE850, 0xE08018, 0x181008),
            (0xFFFDF0, 0xFFE850, 0xD82020, 0x181008),
            (0xFFFDF0, 0xFFE850, 0xE08018, 0x181008),
            (0xFFFDF0, 0xFFE850, 0xE08018, 0x181008),
            # OBJ4..7 (OBP1=$E2): A->OK / B->EXIT bright gold & crimson
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
        ]),
    },

    # 3: Options / Data Erase Sub-menu
    3: {
        'regs': (0xD2, 0xD2, 0xE2),
        'win_attr': 0,
        'bg': _pad8([
            (0xF8FAFF, 0x88B8F0, 0x2858A8, 0x0C1830),
            (0xEEF4FC, 0x6890C8, 0x284880, 0x0C182C),
            (0xFFFDF4, 0xF0C850, 0xB84020, 0x1C1010),
            (0xF0F4F8, 0x98A8C0, 0x485870, 0x141C28),
        ]),
        'obj': _pad8([
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
            (0xFFFDF0, 0xFFE848, 0xD82820, 0x141020),
        ]),
    },

    # 4: Game Select (Wario Unlocked)
    4: {
        'regs': (0xD2, 0xD2, 0xE2),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: Gold/violet header
            (0xFFFDF0, 0xFFE038, 0x7820A0, 0x180828),
            # BG1: Royal amethyst checkerboard mosaic
            (0xF4ECFF, 0x9868C8, 0x4C2478, 0x180A2C),
            # BG2: Gold-trimmed emerald/purple buttons
            (0xFFFDF0, 0xF8D840, 0x287850, 0x102018),
            # BG3: Antique gold relief blocks
            (0xFFF6DC, 0xE0B848, 0x886018, 0x201408),
        ]),
        'obj': _pad8([
            (0xFFFDF0, 0xFFE838, 0x8820B0, 0x180828),
            (0xFFFDF0, 0xFFE838, 0x8820B0, 0x180828),
            (0xFFFDF0, 0xFFE838, 0x8820B0, 0x180828),
            (0xFFFDF0, 0xFFE838, 0x8820B0, 0x180828),
            (0xFFFDF0, 0xFFE838, 0xD82030, 0x180828),
            (0xFFFDF0, 0xFFE838, 0xD82030, 0x180828),
            (0xFFFDF0, 0xFFE838, 0xD82030, 0x180828),
            (0xFFFDF0, 0xFFE838, 0xD82030, 0x180828),
        ]),
    },

    # 5: Overworld Expedition Map (Mario's Picross)
    5: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: Parchment map & trail
            (0xFFF8E0, 0xD4AC5C, 0x785420, 0x1C1208),
            # BG1: Crimson header bar MARIO'S PICROSS & ? blocks
            (0xFFF8E8, 0xF8C838, 0xD02020, 0x1C0808),
            # BG2: Emerald forest stage thumbnails (1, 6, 7)
            (0xF0FCE8, 0x64C058, 0x206828, 0x082010),
            # BG3: Twilight cave & ruins stage thumbnails (2, 3, 4)
            (0xECF2FF, 0x6890D8, 0x284088, 0x0C1430),
            # BG4: Golden temple & pyramid stage thumbnails (5, 8, 9)
            (0xFFF4D8, 0xE8A840, 0x905018, 0x241008),
        ]),
        'obj': _pad8([
            # OBJ0..3: Walking Explorer Mario (warm peach, Mario crimson, ink)
            (0xFFF8E8, 0xF8C090, 0xE02820, 0x181008),
            (0xFFF8E8, 0xFFE048, 0xD82020, 0x181008),
            (0xFFF8E8, 0xF8C090, 0xE02820, 0x181008),
            (0xFFF8E8, 0xF8C090, 0xE02820, 0x181008),
            # OBJ4..7: A->OK prompt
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
        ]),
    },

    # 6: Overworld Expedition Map (Wario's Picross)
    6: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: Twilight indigo-slate map & golden trail
            (0xF4F2FF, 0x8C88C4, 0x3C3474, 0x100C28),
            # BG1: Wario gold & royal purple header bar
            (0xFFFCE0, 0xF8D830, 0x7820A0, 0x180828),
            # BG2: Emerald swamp/forest thumbnails
            (0xECFCF0, 0x58B870, 0x1C6038, 0x082014),
            # BG3: Royal amethyst dungeon thumbnails
            (0xF8ECFF, 0xA868D8, 0x542088, 0x18082C),
            # BG4: Molten gold/crimson castle thumbnails
            (0xFFF4DC, 0xE89838, 0x983020, 0x240C08),
        ]),
        'obj': _pad8([
            # OBJ0..3: Walking Wario (yellow helmet, Wario purple, ink)
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
        ]),
    },

    # 7: Easy Picross 15x15 Gameplay (warm sandstone & parchment)
    7: {
        'regs': (0xE1, 0xE5, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: Warm ivory marble 15x15 Picross tablet + deep espresso carved squares
            (0xFFFDF6, 0xE6DAC6, 0x7A5A3A, 0x1C1208),
            # BG1: Mario's portrait. Its white is both face and helmet, its light gray both the frame
            # and the helmet's shading: pale peach and tan keep the face skin-toned, not the frame
            (0xF8DCC0, 0xD8B078, 0x985830, 0x181008),
            # BG2: Warm carved terracotta stone side pillars & antique-bronze timer frame
            (0xFFF4DC, 0xDC9C4C, 0x944818, 0x241208),
            # BG3: Warm sandy-parchment alternating clue strips + espresso numbers
            (0xFFFDF6, 0xEAD6B8, 0x865A30, 0x201208),
        ]),
        'obj': _pad8([
            # OBJ0..3 (OBP0=$E5): Mario crimson chisel & highlighted numerals. The lanes under the cursor's row and
            # column are BG3's two paper shades, so they don't show (themes 8 and 9 too)
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            # OBJ4..7 (OBP1=$E1): Row/col pointer triangles & dialog arrow
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
        ]),
    },

    # 8: Mario's Picross 2x2 Quadrant Gameplay (warm stone & parchment)
    8: {
        'regs': (0xE1, 0xE5, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: Warm ivory marble 15x15 Picross tablet + deep espresso carved squares
            (0xFFFDF6, 0xE6DAC6, 0x7A5A3A, 0x1C1208),
            # BG1: 2x2 Quadrant mini-map (active ivory quadrant on warm bronze/emerald stone)
            (0xFFFCE8, 0x60B078, 0x1E643C, 0x0C2418),
            # BG2: Warm carved terracotta stone side pillars & timer frame
            (0xFFF4DC, 0xDC9C4C, 0x944818, 0x241208),
            # BG3: Warm sandy-parchment alternating clue strips + espresso numbers
            (0xFFFDF6, 0xEAD6B8, 0x865A30, 0x201208),
        ]),
        'obj': _pad8([
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
            (0xFFFDF6, 0xEAD6B8, 0xCC1820, 0x180808),
        ]),
    },

    # 9: Wario's Picross 2x2 Quadrant Gameplay (Wario amethyst & gold)
    9: {
        'regs': (0xE1, 0xE5, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: Pearl-ivory 15x15 tablet with royal purple carved cells
            (0xFCFAFF, 0xD4C8EC, 0x582888, 0x180828),
            # BG1: Wario 2x2 Quadrant mini-map (gold & royal purple)
            (0xFFFCE0, 0xF8D038, 0x682498, 0x1C0828),
            # BG2: Carved amethyst-stone side pillars & timer frame
            (0xF8ECFF, 0x9C6CC8, 0x4C2078, 0x160824),
            # BG3: Warm golden-amber alternating clue strips + ink
            (0xFFFDF4, 0xF4DC84, 0x7C4C14, 0x1C1004),
        ]),
        'obj': _pad8([
            (0xFFFDF4, 0xF4DC84, 0xD81858, 0x180818),
            (0xFFFDF4, 0xF4DC84, 0xD81858, 0x180818),
            (0xFFFDF4, 0xF4DC84, 0xD81858, 0x180818),
            (0xFFFDF4, 0xF4DC84, 0xD81858, 0x180818),
            (0xFFFDF4, 0xF4DC84, 0xD81858, 0x180818),
            (0xFFFDF4, 0xF4DC84, 0xD81858, 0x180818),
            (0xFFFDF4, 0xF4DC84, 0xD81858, 0x180818),
            (0xFFFDF4, 0xF4DC84, 0xD81858, 0x180818),
        ]),
    },

    # 10: Easy Picross Study Room (tile-ID LUT)
    10: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: honey-oak floorboards; the seams share the desks' walnut so desk legs and the
            # lower desks' back edges can sit in floor cells
            (0xF8ECD0, 0xD8AC6C, 0x743818, 0x200E08),
            # BG1: Walnut desks, bookshelves & globes (cream wall #FFFDF6, matching BG2)
            (0xFFFDF6, 0xC88444, 0x743818, 0x200E08),
            # BG2: Cream study wall, framed pictures & sky-blue window
            (0xFFFDF6, 0x98C8F0, 0x4874A4, 0x182438),
            # BG3: Golden-ivory Picross plaques in display cases
            (0xFFFCE8, 0xF8D048, 0xC84420, 0x201008),
        ]),
        'obj': _pad8([
            # Mario from above: khaki pith helmet and outfit, as on the title
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
        ]),
    },

    # 11: Stage Room - Emerald Forest (DE=$00E8, tile-ID LUT)
    11: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            # BG0: Emerald forest canopy & foliage
            (0xE8FCE0, 0x60B848, 0x1E6820, 0x08200C),
            # BG1: Carved ivory-marble Picross stone monuments (tile id < $80)
            (0xFFFCE8, 0xE4CE94, 0x947034, 0x201408),
            # BG2: Sunlit meadow clearing floor
            (0xF4FCE0, 0x98D858, 0x488828, 0x14280C),
            # BG3: Tree trunks / mossy rocks
            (0xF4ECD0, 0xB88C4C, 0x6C4418, 0x1C1008),
        ]),
        'obj': _pad8([
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
        ]),
    },

    # 12: Stage Room - Desert / Sunset Ruins (DE=$00F8, tile-ID LUT)
    12: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            (0xFFF4DC, 0xE49C44, 0x984818, 0x281008),
            (0xFFFDF4, 0xD8E4F0, 0x5878A0, 0x142038),
            (0xFFF8E0, 0xF0C468, 0xA87024, 0x281808),
            (0xFFF0D4, 0xD07838, 0x803814, 0x240C08),
        ]),
        'obj': _pad8([
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
        ]),
    },

    # 13: Stage Room - Twilight Cave / Mountain (DE=$0108, tile-ID LUT)
    13: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            (0xE8F2FF, 0x6090D8, 0x204488, 0x0C1834),
            (0xFFFCE8, 0xE8D090, 0x987430, 0x201408),
            (0xEEF4FF, 0x88ACD8, 0x3C5C94, 0x101C38),
            (0xE8F0F8, 0x7088B0, 0x304468, 0x0C1428),
        ]),
        'obj': _pad8([
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
        ]),
    },

    # 14: Stage Room - Wario Amethyst Dungeon (DE=$0118, tile-ID LUT)
    14: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            (0xF4ECFF, 0x9868C8, 0x482078, 0x140828),
            (0xFFFCE0, 0xF0D058, 0x987018, 0x241808),
            (0xF0E8FC, 0xB088D8, 0x603890, 0x180C2C),
            (0xECE4F8, 0x8060A8, 0x3C2060, 0x100820),
        ]),
        'obj': _pad8([
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
        ]),
    },

    # 15: Stage Room - Wario Castle Courtyard (DE=$0128, tile-ID LUT)
    15: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            (0xF0ECFF, 0x7878B8, 0x342C6C, 0x100C24),
            (0xFFFCE0, 0xF8D448, 0xA06C14, 0x241408),
            (0xF4F0FC, 0x9894C8, 0x4C4480, 0x14102C),
            (0xEAE6F8, 0x7068A0, 0x302858, 0x0C081C),
        ]),
        'obj': _pad8([
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
            (0xFFFDF0, 0xFFE848, 0x8020A8, 0x180820),
        ]),
    },

    # 16: Stage Room - Ancient Pyramid / Temple (DE=$00D8 default, tile-ID LUT)
    16: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            (0xFFF8E0, 0xDCB454, 0x885C1C, 0x241408),
            (0xF0FCF8, 0x78C8B8, 0x247870, 0x0C2424),
            (0xFFFCE4, 0xECDC88, 0x988030, 0x241C08),
            (0xFFF2D8, 0xCC9844, 0x7C4C18, 0x201008),
        ]),
        'obj': _pad8([
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xF8ECC0, 0xD0A050, 0xD0A050, 0x302010),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
            (0xFFFDF0, 0xFFE848, 0xD02020, 0x181008),
        ]),
    },

    # 17: Wario Unlock / Cutscene / Ending
    17: {
        'regs': (0xE1, 0xD1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            (0xFFFCE8, 0xF8D830, 0x7820A0, 0x180828),
            (0xFFF8E4, 0xF8C088, 0x985020, 0x201008),
            (0xF4ECFF, 0x9868C8, 0x482078, 0x140824),
            (0xFFFDF0, 0xF8D848, 0xC82820, 0x180810),
        ]),
        'obj': _pad8([
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0x7820A0, 0x180820),
            (0xFFFCE8, 0xFFE038, 0xD82020, 0x180820),
            (0xFFFCE8, 0xFFE038, 0xD82020, 0x180820),
            (0xFFFCE8, 0xFFE038, 0xD82020, 0x180820),
            (0xFFFCE8, 0xFFE038, 0xD82020, 0x180820),
        ]),
    },

    # 18: Mario Trophy / Credits / Ending
    18: {
        'regs': (0xE1, 0xE1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            (0xFFFDF4, 0xF8D448, 0xD02420, 0x181020),
            (0xFFF8E8, 0xF8C090, 0x985824, 0x201008),
            (0xECF4FF, 0x78B0F0, 0x2458A8, 0x0C1838),
            (0xFFFCE8, 0xF0C048, 0x885818, 0x201408),
        ]),
        'obj': _pad8([
            (0xFFFDF0, 0xFFE040, 0xE02420, 0x181008),
            (0xFFFDF0, 0xFFE040, 0xE02420, 0x181008),
            (0xFFFDF0, 0xFFE040, 0xE02420, 0x181008),
            (0xFFFDF0, 0xFFE040, 0xE02420, 0x181008),
            (0xFFFDF0, 0xFFE040, 0xE02420, 0x181008),
            (0xFFFDF0, 0xFFE040, 0xE02420, 0x181008),
            (0xFFFDF0, 0xFFE040, 0xE02420, 0x181008),
            (0xFFFDF0, 0xFFE040, 0xE02420, 0x181008),
        ]),
    },

    # 19: Quick Picross, Mario's (its palettes: quick_theme)
    19: {'win_attr': 0},

    # 20: Quick Picross, Wario's
    20: {'win_attr': 0},

    # 21: Nintendo / Jupiter Intro Logo
    21: {
        'regs': (0xE1, 0xE1, 0xE1),
        'win_attr': 0,
        'bg': _pad8([
            (0xF8FAFF, 0x70A8F0, 0x2058B8, 0x0C1C48),
            (0xF8F8F8, 0x90A8C8, 0x405878, 0x101828),
        ]),
        'obj': _pad8([
            (0xF8FAFF, 0x70A8F0, 0x2058B8, 0x0C1C48),
        ]),
    },

    # 22: the title with Wario unlocked (as 0)
    22: {'win_attr': 0},
}


def _raw_e1(logical_px):
    swap = (1, 0, 2, 3)
    return [[swap[v] for v in row] for row in logical_px]


# =============================================================================
# BG Attribute Maps (32x18) for RLE themes
# =============================================================================


def _grid(default=0):
    return [[default] * 32 for _ in range(18)]


def _fill(g, r0, r1, c0, c1, val):
    for r in range(r0, r1):
        for c in range(c0, c1):
            g[r][c] = val


def build_howto_attr_map():
    g = _grid(0)
    _fill(g, 0, 5, 0, 5, 1)       # Mario portrait
    _fill(g, 5, 6, 0, 7, 4)       # Timer bar
    _fill(g, 0, 12, 12, 20, 2)    # Controls panel right
    _fill(g, 12, 18, 0, 20, 3)    # Bottom tutorial text box
    return g


def build_gamesel_attr_map(scx):
    """Game Select: Mario's runs at SCX=160 (col 20 mod 32), Wario's at SCX=0.
    Visible screen columns vc=0..19 map to tilemap column mc=(vc+scx/8)%32, so every button lines up exactly.
    """
    g = _grid(1)                  # Unified emerald / Wario sculpted stone checkerboard mosaic (no spill)
    # Header bar GAME SELECT spans rows 0..1 across all 32 cols
    _fill(g, 0, 2, 0, 32, 0)
    # 2-row button bars: r=4..5, r=8..9, r=12..13, visible cols vc=5..14
    for r0 in (4, 8, 12):
        for r in (r0, r0 + 1):
            for vc in range(5, 15):
                g[r][(vc + scx // 8) % 32] = 2
    return g


def build_gamesel_both_attr_map(side):
    """Game Select with both sides in one theme: Mario's (BG0-2) in map columns 20-31, Wario's
    (BG3-5) in 8-19, and columns 0-7 in `side`'s layout ('mario' at SCX 160, 'wario' at SCX 0;
    the engine switches them while they're off screen)."""
    m, w = build_gamesel_attr_map(scx=160), build_gamesel_attr_map(scx=0)
    g = _grid(1)
    for r in range(18):
        for c in range(32):
            mine = c >= 20 or (c < 8 and side == 'mario')
            g[r][c] = m[r][c] if mine else w[r][c] + 3
    return g


def build_datasel_attr_map():
    """DATA SELECT (both of its maps, $9800 and $9C00, have this layout): the header, the frame,
    and the save slots' text rows (5-6, 11-12) in BG6, whose dark gray reads on the black."""
    g = _grid(1)
    _fill(g, 0, 2, 0, 32, 0)
    for r0 in (5, 11):
        _fill(g, r0, r0 + 2, 3, 17, 6)
    return g


def build_overworld_attr_map():
    """Overworld Map (bounds taken from grid_overworld.png, no spill):
    - r00..01: Crimson/Gold header MARIO'S / WARIO'S PICROSS (BG1)
    - 9 3x4 stage thumbnails: r=4..6, 8..10, 12..14; c=3..6, 8..11, 13..16
    - 3 '?' bonus stage boxes: in the map's own colors (BG0), as their cells hold its ground too
    """
    g = _grid(0)                  # Parchment / Indigo map
    _fill(g, 0, 2, 0, 20, 1)      # Header bar MARIO'S / WARIO'S PICROSS (2 full rows)

    # Row 1 thumbnails (r=4..6)
    _fill(g, 4, 7, 3, 7, 2)       # Stage 1: Forest (emerald)
    _fill(g, 4, 7, 8, 12, 3)      # Stage 2: Cave (twilight blue)
    _fill(g, 4, 7, 13, 17, 3)     # Stage 3: Ruins (twilight blue)

    # Row 2 thumbnails (r=8..10)
    _fill(g, 8, 11, 3, 7, 2)      # Stage 6: Jungle (emerald)
    _fill(g, 8, 11, 8, 12, 4)     # Stage 5: Pyramid (golden sandstone)
    _fill(g, 8, 11, 13, 17, 3)    # Stage 4: Cavern (twilight blue)

    # Row 3 thumbnails (r=12..14)
    _fill(g, 12, 15, 3, 7, 2)     # Stage 7: Oasis (emerald)
    _fill(g, 12, 15, 8, 12, 4)    # Stage 8: Temple (golden sandstone)
    _fill(g, 12, 15, 13, 17, 4)   # Stage 9: Great Pyramid (golden sandstone)
    return g


def build_gameplay_attr_map():
    """Easy Picross 15x15 Gameplay (theme 7):
    - c00 and c19: outer terracotta carved stone pillars (BG2)
    - r00..r04, c01..c06: top-left Explorer Mario portrait (BG1)
    - r05, c01..c06: timer bar frame (BG2)
    - r00..r05, c07..c18: top column clue strips (BG3)
    - r06..r17, c01..c06: left row clue strips (BG3)
    - r06..r17, c07..c18: 15x15 ivory Picross marble tablet (BG0)
    """
    g = _grid(0)
    _fill(g, 0, 18, 0, 1, 2)
    _fill(g, 0, 18, 19, 20, 2)
    _fill(g, 0, 5, 1, 7, 1)
    _fill(g, 5, 6, 1, 7, 2)
    _fill(g, 0, 6, 7, 19, 3)
    _fill(g, 6, 18, 1, 7, 3)
    return g


def build_quick_attr_map():
    """Quick Picross (the maps' "?" boxes, screen $12; themes 19 Mario, 20 Wario): Easy's
    layout and palettes with a 10x10 grid: pillars BG2, the portrait (its own attributes, added in
    build.py) and the timer bar BG2, the clue strips, the awning and the GOT IT! panel BG3, the
    grid (rows 6-11, columns 7-13) and the title bar and message box (rows 12-17) BG0."""
    g = _grid(3)
    _fill(g, 0, 18, 0, 1, 2)
    _fill(g, 0, 18, 19, 20, 2)
    _fill(g, 0, 5, 1, 7, 1)
    _fill(g, 5, 6, 1, 7, 2)
    _fill(g, 6, 12, 7, 14, 0)
    _fill(g, 12, 18, 1, 19, 0)
    return g


def build_gameplay_30x30_attr_maps():
    """Mario's and Wario's 30x30 puzzles (themes 8 and 9), one map per quarter's layout, by screen ID.

    The screen turns around the grid as the quarter changes: the little map (BG1, timer included)
    sits in the corner nearest that quarter, with the column clues beside it and the row clues
    below or above it (BG3). Pillars BG2, grid BG0.
    """
    maps = {}
    for screen, top, left in ((0x08, True, True), (0x09, False, True), (0x0A, True, False), (0x0B, False, False)):
        g = _grid(0)
        _fill(g, 0, 18, 0, 1, 2)
        _fill(g, 0, 18, 19, 20, 2)
        box_r = (0, 6) if top else (12, 18)
        box_c = (1, 7) if left else (13, 19)
        _fill(g, *box_r, *box_c, 1)
        _fill(g, *box_r, *((7, 19) if left else (1, 13)), 3)
        _fill(g, *((6, 18) if top else (0, 12)), *box_c, 3)
        maps[screen] = g

    return maps


def build_ending_attr_map():
    """Credits and STAGE CLEAR!! (themes 17, 18): the staff names on black (rows 0-7, BG0), the
    scene below (BG1), each band the full width: the scenes change and slide under fixed cells,
    so any column of its own would show as a block."""
    g = _grid(0)
    _fill(g, 8, 18, 0, 32, 1)
    return g


def build_textbox_attr_map():
    """STAGE CLEAR!! and Wario's How to Play: as the credits, but the text box (rows 3-10,
    columns 2-17) all in BG0, so its border keeps one color."""
    g = build_ending_attr_map()
    _fill(g, 8, 11, 2, 18, 0)
    return g


def build_intro_attr_map():
    g = _grid(0)
    _fill(g, 0, 2, 0, 20, 1)
    _fill(g, 16, 18, 0, 20, 1)
    return g


# =============================================================================
# 256-byte Tile-ID LUTs for Scrolling Rooms (Easy Study Room $0E, Stage Rooms $0F)
# =============================================================================

def build_easy_room_lut():
    """256B LUT for Easy Picross Study Room ($0E):
    - $00..$7F: Picross puzzle plaques in display cases -> BG3 (gold/ivory)
    - $80..$B7, $C6..$CF: desks, globes -> BG1 (walnut)
    - $EC,$EB,$EA,$E1,$E0,$D7,$D6,$D2,$D1,$D0: left bookshelf -> BG1 (walnut)
    - $9F,$9E,$9B,$9A,$98,$97: right window pane -> BG2 (sunlit sky-blue window)
    - $B8..$C5: floorboards -> BG0 (honey oak)
    - $C0, $D3..$FF (wall, paintings, left window pane): BG2 (cream & sunlit sky blue)
    """
    lut = [0] * 256
    for t in range(0x00, 0x80):
        lut[t] = 3
    for t in range(0x80, 0xB8):
        lut[t] = 1
    for t in range(0xB8, 0xC6):
        lut[t] = 0
    lut[0xC0] = 2
    for t in range(0xC6, 0xD0):
        lut[t] = 1
    for t in range(0xD0, 0x100):
        lut[t] = 2

    # Left bookshelf tiles + desk map corner ($B9) & globe bronze meridian top ($D3) -> walnut/bronze (BG1)
    for t in (0xEC, 0xEB, 0xEA, 0xE1, 0xE0, 0xD7, 0xD6, 0xD3, 0xD2, 0xD1, 0xD0, 0xB9):
        lut[t] = 1

    # Right window pane tiles + ocean-blue globe tile ($C7) -> sky/ocean blue (BG2)
    for t in (0x9F, 0x9E, 0x9B, 0x9A, 0x98, 0x97, 0xC7):
        lut[t] = 2

    # Desk legs on the floor and the lower desks' back edges (floor above them) use the floor palette
    for t in (0xAD, 0xAC, 0xAB, 0xAA, 0xA9, 0xA8, 0xA7, 0xA6, 0xA5, 0xA4, 0xA3,
              0x86, 0x85, 0x84, 0x83, 0x82):
        lut[t] = 0

    # the globe's corner cells: the desk's palette from VRAM bank 1, the ball in sprites (build_globe)
    for t in (0xC8, 0xBB, 0xBA):
        lut[t] = 0x08 | 1

    # the EXIT sign by the door: its board ($0D-$0F) in the signs' own walnut (SIGN_BOARD), its arrow tip ($FF) and
    # the floor under the post's knob ($80, $81) in the floor's palette, the same walnut on the oak floor
    for t in (0x0D, 0x0E, 0x0F):
        lut[t] = 4
    for t in (0xFF, 0x80, 0x81):
        lut[t] = 0
    return bytes(lut)


def build_stage_room_lut():
    """256B LUT for Stage Clearing Rooms ($0F, all 6 biomes):
    - $00..$7F: standing carved stone Picross monuments -> BG1 (ivory/gold marble)
    - $80..$FF: the room's scenery -> BG0 (the forest's lit grass is among its own cells, signs.py)
    """
    lut = [0] * 256
    for t in range(0x00, 0x80):
        lut[t] = 1
    # the EXIT sign's board: the signs' own walnut (SIGN_BOARD); in the comic page its middle tile
    # also fills the map past the room's edge, which the room never shows
    for t in (0x0D, 0x0E, 0x0F):
        lut[t] = 4
    return bytes(lut)


# The stage rooms' own cells over the shared LUT (rooms.asm) come from signs.py: each EXIT sign's post and arrow tip,
# the tablets' top faces, the comic page's cells and the sea in Wario's beach (room 7: the sea, its wave rows and the
# water below, in BG3). BG5 here is theme 16's shared sign palette (the scene's two light colors, then the signs'
# walnut and dark brown); signs.py puts each room's own over it in themes 11-15.
SEA_TILES = tuple(range(0x80, 0x8A))


def _sign_post(theme):
    scene = THEMES[theme]['bg'][0]
    return (scene[0], scene[1], SIGN_BOARD[2], SIGN_BOARD[3])


# Wario's beach (theme 16, which the pyramid rooms share; BG3 is the sea's alone): the water
# (raw 2) blue, its light ripples (raw 0) and the foam (raw 1)
SEA = (0xF4FCFF, 0x8CD0F0, 0x2C80C8, 0x0C2C5C)


# =============================================================================
# 256-byte OAM Sprite Attribute Tables (bits 0..1 -> OBJ0..3; bit4 selects +4)
# =============================================================================

# Mario's and Wario's walking sprites (maps and rooms) are 3x3 tiles; each tile row gets its own
# OBJ palette so the hat, the face and the clothes have their own colors (OBJ 1, 2, 3). The tile
# map is in title.sprite_table(), which these screens share with the title and Easy Picross.
# (the back view's middle row, $07 and $15, is his helmet's brim and his shirt: no skin)
CHAR_CAP = (0x00, 0x01, 0x04, 0x05, 0x08, 0x09, 0x0A)
CHAR_FACE = (0x03, 0x11, 0x18, 0x19, 0x1A, 0x1C, 0x1D, 0x2E)
CHAR_BODY = (0x07, 0x0B, 0x0C, 0x0D, 0x13, 0x15, 0x17, 0x23, 0x27, 0x28, 0x29, 0x2A, 0x2B, 0x2C, 0x2D)

# OBP0 is $D1 on these screens: raw 1, 2, 3 show shades 0, 1, 3 (shade 2 is unused)
MARIO_OBJ = [(0xF8F0D0, 0xD0A050, 0xD0A050, 0x302010),   # helmet: ivory, khaki
             (0xF0B080, 0xC07048, 0xC07048, 0x302010),   # face: skin, its shade
             (0xF8F0D0, 0xD0A050, 0xD0A050, 0x302010)]   # gloves ivory, khaki outfit
WARIO_OBJ = [(0xF8D830, 0xD0A048, 0xD0A048, 0x180820),   # cap: yellow, tan
             (0xF0B080, 0xF08098, 0xF08098, 0x180820),   # face: skin, pink nose
             (0xF8F4E0, 0xF8D830, 0xF8D830, 0x502878)]   # gloves, yellow shirt, purple overalls


# Wario's rooms 1-7 (room index 0-6 in his table; themes 15 and 14) each get their own scene colors in BG0,
# lightest to darkest
WARIO_ROOMS = [
    ("street corner",   (0xFFF0E4, 0xD8907C, 0x843C30, 0x201010)),
    ("shopping street", (0xEAFAF6, 0x74C0B8, 0x206A6C, 0x0C2024)),
    ("sewer",           (0xEEF0DC, 0xA8AE74, 0x566034, 0x161A08)),
    ("museum hall",     (0xFFF8EA, 0xDCC4A0, 0x84644A, 0x201810)),
    ("alley",           (0xE8F0FF, 0x7C9CD4, 0x2E4A84, 0x0C1428)),
    ("comic page",      (0xFFFDF8, 0xF2B4A4, 0xB83838, 0x180C0C)),
    ("park",            (0xF0FCE0, 0x8CC864, 0x2F7034, 0x0C200C)),
]


def build_puzzle_spr_table():
    """The puzzles, How to Play and the plain screens: all OBJ 0/4 but Mario's lids ($7E-$82, OBJ 5) and How to Play's
    mouth ($83, OBJ 6). In the pause menu's red lists those numbers are digits, so ColorOAM takes another table
    there."""
    t = bytearray(256)
    for tile in range(0x7E, 0x83):
        t[tile] = 1
    t[0x83] = 2
    return bytes(t)


# Game Select's two sides share theme 2: Wario's colors (theme 4's) in BG3-5, DATA SELECT's
# slot text in BG6 (the buttons' colors on the frame's black)
_gs = list(THEMES[2]['bg'])
_gs[3:6] = THEMES[4]['bg'][0:3]
_gs[6] = (_gs[2][0], _gs[2][1], _gs[2][2], _gs[1][3])
THEMES[2]['bg'] = _gs


def _char_obj(theme, pals):
    obj = list(THEMES[theme]['obj'])
    obj[1:4] = pals
    THEMES[theme]['obj'] = obj


# Every EXIT sign's board ($0D-$0F: raw 2 the board, raw 1 its letters, raw 0 the row above them) in one walnut brown
# with cream letters, in the study room and all the stage rooms alike (BG4)
SIGN_BOARD = (0xF8ECD0, 0x9C5C34, 0x743818, 0x200E08)
for _tid in range(10, 17):
    _bg = list(THEMES[_tid]['bg'])
    _bg[4] = SIGN_BOARD
    if _tid >= 11:
        _bg[5] = _sign_post(_tid)
    if _tid == 16:
        _bg[3] = SEA
    THEMES[_tid]['bg'] = _bg

# Screens that share this table but have no walking character keep OBJ 1-3 equal to OBJ 0
for _tid in (5, 10, 11, 12, 13, 16):
    _char_obj(_tid, MARIO_OBJ)
for _tid in (6, 14, 15):
    _char_obj(_tid, WARIO_OBJ)

# The credits' walking Mario and Wario: tiles $5x are the head row, $6x the face and arms, $7x
# the legs, two tiles a frame for $x0-$x9 ($xA-$xF are leaves, stars and signs). The back views
# ($x6-$x9, arms $5F and $6F) are clothes in the middle row, not face.
END_ROWS = {0x50: 1, 0x60: 2, 0x70: 3}


def build_ending_spr_table():
    t = [0] * 256
    for base, pal in END_ROWS.items():
        for tile in range(base, base + 10):
            t[tile] = pal
    for tile in (0x5F, 0x66, 0x67, 0x68, 0x69, 0x6F):
        t[tile] = 3
    return bytes(t)


_char_obj(18, MARIO_OBJ)
_char_obj(17, WARIO_OBJ)
# the scenes' stars, leaves and signs (OBJ 0) in the scenes' sepia, as the original's grays
for _tid in (17, 18):
    _obj = list(THEMES[_tid]['obj'])
    _obj[0] = (0xFFF8E8, 0xF0D8A0, 0xA08060, 0x1C1010)
    THEMES[_tid]['obj'] = _obj
# the next mark (OBJ 4) of STAGE CLEAR!! Mario, who takes theme 18's palettes, as red as Wario's
THEMES[18]['obj'][4] = THEMES[17]['obj'][4]
# the names' black and the scene's black meet at row 8: one black for both
for _tid, _black in ((18, 0x1C1010), (17, 0x1C1018)):
    _bg = [list(p) for p in THEMES[_tid]['bg']]
    _bg[0][3] = _bg[1][3] = _black
    THEMES[_tid]['bg'] = [tuple(p) for p in _bg]


def build_gamesel_spr_table():
    t = [0] * 256
    t[0x2F] = 0   # Selection highlight bar behind text -> warm gold OBJ0
    for i in range(0x30, 0x80):
        t[i] = 1  # Prompt text / cursors -> OBJ1
    return bytes(t)


def quick_theme(tid):
    """Theme 19/20 from Easy's (7): its palettes, with the cursor, the lanes and the digits in OBJ 5 (OBP1 $E1: raw 1,
    2, 3 show shades 0, 2, 3) or OBJ 1 (OBP0; build.py's lady_palettes moves that one), and one backdrop and one brown
    for the board (BG0) and what stands beside it (BG3)."""
    t = THEMES[tid]
    t['regs'] = THEMES[7]['regs']
    t['bg'] = list(THEMES[7]['bg'])
    t['bg'][0] = t['bg'][3] = (0xFFFDF6, 0xEAD6B8, 0x7A5A3A, 0x1C1208)
    obj = list(THEMES[7]['obj'])
    obj[1] = obj[5] = (0xFFFDF6, 0xEAD6B8, 0x7A5A3A, 0x180808)
    t['obj'] = obj


# The study room's globe sits where the desk, its stand and the wall meet (cells $C8, $BB, $BA
# and $C6's left column): no 4-color palette holds the ball and the wood around it. Those cells
# take the desk's palette (BG1) from VRAM bank 1, and three sprites over them draw the ball's own
# pixels (shine, ocean blue, navy outline) in OBJ 6, moved with the room's scroll (layers.asm).
GLOBE_CELLS = {(13, 8): 0xC8, (13, 9): 0xBB, (14, 9): 0xBA, (15, 8): 0xC6}
ROOM_TILES, ROOM_MAP = 0x74000, 0x75000      # the room's tiles $80-$FF and its map, 32 wide, in the ROM
GLOBE_OBJ = (0xFFFDF6, 0x98C8F0, 0x4874A4)
GLOBE_TILE = 0xF0  # its sprites' tiles in VRAM bank 1 ($8F00, unused by the room)
GLOBE_PAL = 6


def build_globe():
    """(bank-1 BG tiles [(addr, 16 bytes)], sprite tiles bytes, anchors [(map x, y, tile, attr)])."""
    rom = S.translated()
    bgp = THEMES[10]["regs"][0]

    def shade(x, y):
        tid = rom[ROOM_MAP + (y // 8) * 32 + x // 8]
        px = TL.decode(rom[ROOM_TILES + (tid - 0x80) * 16:][:16])
        return (bgp >> (2 * px[y % 8][x % 8])) & 3

    # the ball's inside: white and light gray reached from its middle without crossing a line
    inside, todo = {(113, 67)}, [(113, 67)]
    while todo:
        x, y = todo.pop()
        for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if p not in inside and shade(*p) in (0, 1):
                inside.add(p)
                todo.append(p)

    ball = {p: (1 if shade(*p) == 1 else 0) for p in inside}   # 1 blue, 0 shine
    for (x, y) in list(inside):
        for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if p not in ball and shade(*p) == 2:
                ball[p] = 2                                      # navy outline and lines
    bg1 = THEMES[10]['bg'][1]
    tiles, sprites, anchors = [], bytearray(), []
    for (c, r), tid in sorted(GLOBE_CELLS.items()):
        logical = [[shade(c * 8 + x, r * 8 + y) for x in range(8)] for y in range(8)]
        spr = [[0] * 8 for _ in range(8)]
        for y in range(8):
            for x in range(8):
                k = ball.get((c * 8 + x, r * 8 + y))
                if k is not None:
                    spr[y][x] = k + 1
                    logical[y][x] = 0                            # under the sprite: cream

        if tid != 0xC6:
            tiles.append((0x8000 + tid * 16, TL.encode(_raw_e1(logical))))
        t = GLOBE_TILE + len(anchors)
        sprites += TL.encode(spr)
        anchors.append((c * 8 + 8, r * 8 + 16, t, 0x08 | GLOBE_PAL))

    assert bg1 == (0xFFFDF6, 0xC88444, 0x743818, 0x200E08)
    return sorted(tiles), bytes(sprites), anchors
