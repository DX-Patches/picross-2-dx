#!/usr/bin/env python3
"""Every distinct resting and time-out frame of Mario's Easy Picross portrait (original game,
DMG), as raw tile values, to project-data/picross2/snapshots/portrait_frames.json for
design/portrait.py. Random play runs the clock out, so the last frames are the time-out."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p2cap import EN_ROM, Run, record  # noqa: E402


def raw(r):
    v = bytes(r.m[0x8000:0x9800])
    m = bytes(r.m[0x9800:0x9C00])
    img = []
    for y in range(40):
        row = []
        for x in range(8, 56):
            t = m[(y // 8) * 32 + x // 8]
            a = t * 16 + (y % 8) * 2
            b = 7 - x % 8
            row.append(((v[a] >> b) & 1) | (((v[a + 1] >> b) & 1) << 1))
        img.append(row)
    return img


def main():
    r = Run(EN_ROM, cgb=False)
    r.steps("480 start 120 down 25 a 200 up 25 a 140 a 120")
    frames, seen = [], set()
    rng = random.Random(5)
    for f in range(1400):
        if f % 7 == 0:
            r.pb.button_press(rng.choice(["up", "down", "left", "right", "a", "a", "a"]))
        elif f % 7 == 3:
            for b in ("up", "down", "left", "right", "a", "b"):
                r.pb.button_release(b)
        r.tick(1)
        if r.m[0x9801] != 0x84:
            continue
        im = raw(r)
        if str(im) not in seen:
            seen.add(str(im))
            frames.append(im)

    r.stop()
    record("portrait_frames", frames)


if __name__ == "__main__":
    main()
