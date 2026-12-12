"""Pinned sources, stable output and exact geometry helpers."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PRIOR = OUT / "motor-62-220mm-right-datum-support"
sys.path[:0] = [str(PRIOR)]
from atlas import App, Part, read_stock
from probe import V, X, Y, Z, bounds, box, cyl, hits, moved, rotate
from support import describe, fuses, single

sys.path.append(str(OUT / "motor-62-220mm-shoulder-service"))
from sweeps import clear_sweep


def read(path):
    shape = Part.Shape()
    shape.read(str(path))
    return shape


def stage_shape(name):
    return read(HERE / "geometry" / (name + ".brep"))


def save(output, shapes):
    result = {}
    for name, solid in shapes.items():
        single(solid, name)
        path = output / (name + ".brep")
        solid.exportBrep(str(path))
        result[name] = describe(read(path))
        assert result[name] == describe(solid), name
    return result


def receipt(output, phase, result):
    (output / (phase + ".json")).write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")


def select(stock, names):
    return {name: stock[name] for name in names}


def sweep(shape, travel, peers):
    try:
        return clear_sweep(shape, travel, peers)
    except AssertionError as exc:
        return {"stopped": str(exc)}


def seal_keepout():
    shape = read(OUT / "motor-62-220mm-v2-sliding-seam" / "seam-keepout.brep")
    return {f"V2 zone {i}": s for i, s in enumerate(shape.Solids, 1)}
