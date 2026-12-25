#!/usr/bin/env python3
"""Put Zed's translation patch on the original ROM: picross2-en.gb, which the recorders and the build start from."""

import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "design"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "dx"))
from patchfmt import apply_ips  # noqa: E402
from sources import EN_IPS, EN_ROM, JP_ROM  # noqa: E402

EN_CRC = 0x8E0BC0FB


def main():
    with open(JP_ROM, "rb") as rom, open(EN_IPS, "rb") as patch:
        translated = apply_ips(rom.read(), patch.read())
    crc = zlib.crc32(translated)
    if crc != EN_CRC:
        sys.exit(f"The result has CRC32 {crc:08X}, not {EN_CRC:08X}: the README names the right ROM and patch.")
    with open(EN_ROM, "wb") as fp:
        fp.write(translated)
    print("wrote", EN_ROM)


if __name__ == "__main__":
    main()
