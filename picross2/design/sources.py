"""What the designs start from: the translated ROM and the recordings of it in play (picross2/tools/snap_*.py)."""

import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROMS = os.path.join(REPO, "project-data", "roms", "picross2")
JP_ROM = os.path.join(ROMS, "Picross 2 (Japan) (SGB Enhanced).gb")
EN_IPS = os.path.join(ROMS, "Picross2.ips")
EN_ROM = os.path.join(ROMS, "picross2-en.gb")
SNAPS = os.path.join(REPO, "project-data", "picross2", "snapshots")
RECORDERS = {"title_snaps": "snap_title.py", "portrait_frames": "snap_portrait.py"}


def _need(path, tool, does):
    if not os.path.exists(path):
        sys.exit(f"{path} is missing. picross2/tools/{tool} {does} (see picross2/BUILDING.md).")


def translated():
    _need(EN_ROM, "translate.py", "makes it from the original ROM and Zed's patch")
    with open(EN_ROM, "rb") as fp:
        return fp.read()


def snapshot(name):
    path = os.path.join(SNAPS, name + ".json")
    _need(path, RECORDERS[name], "records it from the translated ROM")
    with open(path) as fp:
        return json.load(fp)
