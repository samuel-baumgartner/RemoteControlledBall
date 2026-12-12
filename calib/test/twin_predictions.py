#!/usr/bin/env python3
"""Twin predictions for the calibration page: records every test in the twin (sim/synth_calib.js) and
runs the ESP's own analysis on it (host_test.cpp). Prints the TWIN object for calib/src/page.h.

    python3 calib/test/twin_predictions.py
"""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = Path("/tmp/calib_host_test")
DRIVES = [(250, 300), (250, 400), (250, 600), (400, 400)]
KEEP = {
    "rock": ["periodS", "lossPerHalfSwingDeg"],
    "weight": ["rollMinusDeg", "rollPlusDeg", "rollBackDeg", "degPerMm"],
    "drive": ["peakSpeedUpDeg", "cruiseTiltDeg", "cruiseSwingDeg", "peakAfterStopDeg", "calmAfterS", "curveDeg"],
    "turn": ["yawRateDps", "rollInTurnDeg", "radiusM"],
}


def analyse(csv: Path, kind: str, *args) -> dict:
    out = subprocess.run([str(BIN), str(csv), kind, *map(str, args)], capture_output=True, text=True, check=True)
    r = json.loads(out.stdout)
    return {k: r[k] for k in KEEP[kind] if k in r}


def main() -> None:
    subprocess.run(["g++", "-std=c++17", "-O2", "-o", str(BIN), str(ROOT / "calib/test/host_test.cpp")], check=True)
    twin = {}
    for floor in ["hard", "carpet"]:
        d = Path(f"/tmp/calib_synth_{floor}")
        subprocess.run(["node", str(ROOT / "sim/synth_calib.js"), str(d), floor], check=True, capture_output=True)
        twin[floor] = {
            "rock": analyse(d / "rock.csv", "rock"),
            "weight": analyse(d / "weight.csv", "weight"),
            "drive": {f"{a},{v}": analyse(d / f"drive_{a}_{v}.csv", "drive", a, v, 4) for a, v in DRIVES},
            "turn": {"300": analyse(d / "turn_300.csv", "turn", 250, 300, 4, 1, 1, 6)},
        }
    print("const TWIN = " + json.dumps(twin, indent=1) + ";")


if __name__ == "__main__":
    main()
