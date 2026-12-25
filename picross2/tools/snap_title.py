#!/usr/bin/env python3
"""Capture the original (translated) title screen, locked and unlocked, for design/title.py.

Writes project-data/picross2/snapshots/title_snaps.json: VRAM bank 0 tiles, BG map and BGP.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p2cap import EN_ROM, ROOT, Run, record, wario_rom


def capture(rom):
    r = Run(rom, cgb=False)
    r.tick(480)
    snap = {
        "vram": list(bytes(r.m[0x8000:0x9800])),
        "bgmap": list(bytes(r.m[0x9800:0x9C00])),
        "bgp": r.io(0x47),
    }
    r.stop()
    return snap


def main():
    tmp = os.path.join(ROOT, "project-data/picross2/work/en_wario_unlocked.gb")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    record("title_snaps", {"locked": capture(EN_ROM), "unlocked": capture(wario_rom(EN_ROM, tmp))})


if __name__ == "__main__":
    main()
