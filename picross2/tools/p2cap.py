"""PyBoy capture helpers for Picross 2 DX work: scripted input, screen shots, VRAM dumps and recordings."""

import json
import os
import warnings

import numpy as np

warnings.filterwarnings("ignore")
from pyboy import PyBoy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EN_ROM = os.path.join(ROOT, "project-data/roms/picross2/picross2-en.gb")
SNAPS = os.path.join(ROOT, "project-data/picross2/snapshots")
DX_ROM = os.path.join(ROOT, "project-data/picross2/build/picross2-dx.gbc")
BTN = {"a", "b", "start", "select", "up", "down", "left", "right"}
WARIO_UNLOCK = (0x03 * 0x4000 + 0x2F52, bytes([0x38, 0x05]))


def wario_rom(src, dst):
    """Copy of src with Wario's title unlock forced on, for previews only."""
    rb = bytearray(open(src, "rb").read())
    off, old = WARIO_UNLOCK
    assert rb[off:off + 2] == old
    rb[off:off + 2] = b"\0\0"
    open(dst, "wb").write(rb)
    return dst


def record(name, data):
    """Write a recording for the designs, which read it by this name (design/sources.py)."""
    os.makedirs(SNAPS, exist_ok=True)
    path = os.path.join(SNAPS, name + ".json")
    with open(path, "w") as fp:
        json.dump(data, fp)
    print("wrote", path)


class Run:
    def __init__(self, rom, cgb=True):
        self.pb = PyBoy(rom, window="null", cgb=cgb, sound_emulated=False)
        self.pb.set_emulation_speed(0)
        self.m = self.pb.memory
        self.cgb = cgb

    def tick(self, n=1):
        for _ in range(n):
            self.pb.tick(1, True)

    def press(self, btn, hold=4, after=12):
        self.pb.button_press(btn)
        self.tick(hold)
        self.pb.button_release(btn)
        self.tick(after)

    def steps(self, seq):
        for s in seq.split() if isinstance(seq, str) else seq:
            if s.isdigit():
                self.tick(int(s))
            elif s in BTN:
                self.press(s)
            elif s.startswith("hold:"):
                self.pb.button_press(s[5:])
            elif s.startswith("rel:"):
                self.pb.button_release(s[4:])
            else:
                raise ValueError(s)

    def frame(self):
        return np.array(self.pb.screen.ndarray[:, :, :3])

    def vram(self, bank=0):
        if not self.cgb:
            bank = 0
        return bytes(self.m[bank, 0x8000:0xA000]) if self.cgb else bytes(self.m[0x8000:0xA000])

    def io(self, reg):
        return self.m[0xFF00 + reg]

    def stop(self):
        self.pb.stop(save=False)
