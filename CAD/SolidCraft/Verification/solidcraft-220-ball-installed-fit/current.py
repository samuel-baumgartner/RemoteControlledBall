"""Read native installed geometry and bind each body to its saved operating law."""
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
OLD = OWN.parent / "solidcraft-220-close-installed-peers"
BASE = OWN.parent / "solidcraft-220-ball-removable-supports"
CLOSURE = OWN.parent / "solidcraft-220-ball-service-closure"
MODEL = OWN / "internal/Ø220-Ball.sc"
sys.dont_write_bytecode = True
sys.path[:0] = [str(OLD), str(CLOSURE)]
from core import (CONTROLS, GUARD, WORK, bindings, canonical, digest, doc, initial,
                  padded, read, recipe_with_occurrence, reduced, write)
from core import data as old_doc
from model import affine, evaluate, parameters
from native_geometry import Session, dump, inspected, projection, settings
from replay import row_values

STROKE_NAMES = {"SwitchPlunger", "SwitchPlunger001"}
SHELLS = ("InstalledPiece291", "InstalledPiece292")
FRAME = "ConnectedTrialFrame"


def mode_doc(mode="Operating"):
    d = doc(MODEL)
    columns = row_values(d, mode)
    config = {c["param"]: v for c, v in columns if "param" in c}
    suppression = {c["suppress"]: v == "true" for c, v in columns if "suppress" in c}
    for p in d["params"]:
        p["expr"] = config.get(p["name"], p["expr"])
    for f in d["features"]:
        f["suppressed"] = suppression.get(f["id"], f.get("suppressed", False))
    return d


def live(d):
    return {n:f for n,f in bindings(d).items() if not f["suppressed"]}


def law(d):
    from fractions import Fraction
    values = parameters(d,{})
    assert all(values[n] == 0 for n in CONTROLS)
    expressions = {p["name"]: p["expr"] for p in d["params"]}
    seed = {n: (Fraction(0),) + tuple(Fraction(k == i) for k in range(len(CONTROLS)))
            for i,n in enumerate(CONTROLS)}

    class Terms(dict):
        def __missing__(self, name):
            self[name] = affine(expressions[name], self)
            return self[name]

    terms = Terms(seed)
    result, nonlinear, unsupported = {}, {}, {}
    active = live(d)
    for f in d["features"]:
        if f["type"] != "move" or f["suppressed"]:
            continue
        names = set(f["bodies"]) & active.keys()
        expr = [f.get("angle", "0"), *f.get("translate", ["0"]*3)]
        try:
            angle, *translation = [affine(t, terms) for t in expr]
        except (AssertionError, KeyError):
            if names and names <= STROKE_NAMES:
                assert f["id"] in (42020,42021) and expr[:3] == ["0","0","0"]
                assert expr[3].startswith("min(0.39 mm, max(0 mm,")
                for name in names:
                    nonlinear[name] = {"feature_id":f["id"],"translation_xyz":expr[1:],
                                       "z_range_mm":[0.,.39],"controls":["WS"]}
            else:
                for name in names:
                    unsupported[name] = f["id"]
            continue
        if any(any(v[1:]) for v in translation):
            for name in names:
                unsupported[name] = f["id"]
        if any(angle[1:]):
            assert angle[0] == 0 and not any(v[0] for v in translation), f
            for name in names:
                result.setdefault(name, []).append((f["id"],tuple(f["origin"]),
                                                      tuple(f["rotate_axis"]),angle[1:]))
        elif angle[0] or any(v[0] for v in translation):
            # A preceding fixed placement is already included in the native neutral shape.
            for name in names & result.keys():
                unsupported[name] = f["id"]
    assert not (nonlinear.keys() & result.keys())
    return {n:tuple(m) for n,m in result.items()}, nonlinear, unsupported


def serial(moves):
    return [[fid,list(p),list(axis),[str(x) for x in c]] for fid,p,axis,c in moves]


def norm(d,name,moves,nonlinear):
    """Freeze service-only moves directly, retaining ordered rigid drive terms."""
    from core import frozen_recipe
    if nonlinear:
        return recipe_with_occurrence(d,name)
    parameters_at_entry = parameters(d,{})
    return frozen_recipe(d,name,parameters_at_entry,moves)


def stage_readback():
    with Session("installed-fit-full-inventory", source=MODEL) as sc:
        home = inspected(sc)
        names = sorted(live(mode_doc()))
        assert names == sorted(home["bodies"]) and len(names) == 563
        nominal = dump(sc,names)
    write(WORK/"native.json", {"archive_sha256":digest(MODEL), "measurements":nominal})


def main():
    stage_readback()


if __name__ == "__main__":
    main()
