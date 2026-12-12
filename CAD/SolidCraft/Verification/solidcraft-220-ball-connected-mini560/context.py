"""Pinned input locations and the unchanged native Stage G/H controls."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
BASE = OUT / "solidcraft-220-ball-supported-service"
CLOSURE = OUT / "solidcraft-220-ball-service-closure"
STOCK = OUT / "solidcraft-220-ball-removable-supports"
INTEGRATED = OUT / "solidcraft-220-ball-integrated"
sys.path[:0] = [str(p) for p in (BASE, CLOSURE, INTEGRATED)]

from native_geometry import GROUP, Session, dump, inspected, mount_settings, projection, settings
from integrate import WORK, archive, digest, doc, move, read, write
WIRE_NAMES = tuple(f"Mini560 {side} {kind} {i:02}" for side in "AB"
                   for kind, count in (("jacket", 5), ("pad exit", 3)) for i in range(1, count + 1))
FIXED = tuple(f"Converter {side} section {i:02}" for side in "AB" for i in (1, 2))
from replay import staged_plan

SOURCE = BASE / "internal/Ø220-Ball.sc"
DEST = HERE / "internal/Ø220-Ball.sc"
RECIPES = BASE / "receipts/Mini560-lanes.json"
WIRE = tuple(f"Converter {side} section {i:02}" for side in "AB" for i in range(1, 16))
TRAY = (*GROUP, *WIRE_NAMES)
SHELL = ("InstalledPiece291", "InstalledPiece292")
MOUNTS = ("StepdownMountScrew", "StepdownMountScrew001")
MODE = "Service with tilted pack"
