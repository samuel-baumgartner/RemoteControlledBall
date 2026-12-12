"""Measure the formerly timing-out saved V8 frame/arm-gear collision pairs."""
import json
import os
from pathlib import Path
import sys
import time

import FreeCAD as App

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parallel_collision import check_pairs

root = Path(__file__).resolve().parents[1]
doc = App.openDocument(str(root / "Ball_v8.FCStd"))
names = ("PendulumFrame", "GArmGearR", "GArmGearL")
shapes = {name: doc.getObject(name).Shape.copy() for name in names}
print("Saved BREP faces:", {name: len(shape.Faces) for name, shape in shapes.items()}, flush=True)
start = time.monotonic()
pairs = [("PendulumFrame", "GArmGearR"), ("PendulumFrame", "GArmGearL")]
results = check_pairs(shapes, pairs, workers=2)
report = {"elapsed_seconds": time.monotonic() - start, "results": [
    {"pair": pair, "volume_mm3": result.volume, "seconds": result.seconds}
    for pair, result in zip(pairs, results)
]}
Path(os.environ["REMOTE_OUTPUT_DIR"]).joinpath("collision_pair_benchmark.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report), flush=True)
