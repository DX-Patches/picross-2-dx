"""Game Boy tiles, 2 bits a pixel: 16 bytes to 8 rows of 8 pixel values, and rows of 8 back to bytes."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "dx"))
from rombuild import tile_bytes as encode  # noqa: E402,F401


def decode(tile):
    return [[(tile[y] >> (7 - x)) & 1 | (tile[y + 1] >> (7 - x) & 1) << 1 for x in range(8)] for y in range(0, 16, 2)]
