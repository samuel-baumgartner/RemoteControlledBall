"""Scoped OCCT transfers, solid witnesses and continuous distance bounds."""
from math import dist, isfinite
from pathlib import Path
import sys

from scope import ARCHIVE, CLOSURE, DUAL, FRAME, INTEGRATED, REMOVABLE, gap, select, swept

sys.path[:0] = [str(CLOSURE), str(DUAL), str(REMOVABLE), str(INTEGRATED)]
# Keep the release script's module name distinct from the integrated replay module.
from exact_left import LeftShapes, Part, V, bounds as optimal_bounds, box, moved, volume
from hand import witness
from integrate import WORK, digest, read, write

EPS = 2e-7
GUARD = .020
KERNEL_ERRORS = (AssertionError, RuntimeError, ValueError, OSError, Part.OCCError)


def extent(shape):
    lo, hi = optimal_bounds(shape)
    assert all(isfinite(v) for v in (*lo,*hi)), (lo,hi)
    return lo, hi


def check_shape(shape, name):
    assert not shape.isNull() and shape.isClosed() and len(shape.Solids) == 1 and shape.isValid(), name
    return shape


def check_boolean(result, operation):
    assert result.isNull() or result.isValid(), operation
    return result


def common(a, b):
    if gap(extent(a), extent(b)) > 1e-6:
        return Part.Shape()
    return check_boolean(a.common(b), "invalid OCCT common result")


def geometry_summary(shape):
    return witness(shape) | {"closed":shape.isClosed(), "valid":shape.isValid(),
        "center_mm":tuple(shape.Solids[0].CenterOfMass),
        "surface_types":dict(sorted((kind, sum(type(f.Surface).__name__ == kind for f in shape.Faces))
                                    for kind in {type(f.Surface).__name__ for f in shape.Faces}))}


def qualified(shape, row, name, frame=False):
    check_shape(shape, name)
    summary = geometry_summary(shape)
    lo, hi = extent(shape)
    errors = {"centroid_mm":dist(summary["center_mm"], row["center_of_mass"]),
              "volume_mm3":abs(volume(shape) - row["volume_mm3"]),
              "surface_area_mm2":abs(shape.Area - row["area_mm2"]),
              "maximum_bound_mm":max(abs(a-b) for key, edge in (("min",lo),("max",hi))
                                    for a,b in zip(edge,row["bbox"][key],strict=True))}
    assert errors["centroid_mm"] < .004 and errors["maximum_bound_mm"] < .004, (name,errors)
    assert errors["volume_mm3"] < (.25 if frame else max(.02, volume(shape)*.0006)), (name,errors)
    return {"geometry":summary, "native_minus_occt_absolute":errors}


def failure(exc):
    return {"status":"unresolved", "error_type":type(exc).__name__, "error_message":str(exc)}


def bind(native):
    authority = LeftShapes(ARCHIVE)
    shapes, rows = {}, {}
    scoped = {n for names in select(native["home"]).values() for n in names}
    for name, measured in native["home"].items():
        if name not in scoped:
            continue
        print("Binding",name,flush=True)
        if name == "HandLAnchorScrew001":
            measured = native["parked_anchor"]
        path = WORK / "hand" / f"{name}.step"
        step_failure = None
        if name != FRAME:
            try:
                assert path.is_file(), f"native STEP export unavailable for {name}"
                shape = Part.read(str(path))
                row = qualified(shape, measured, name)
                shapes[name] = shape
                rows[name] = row | {"method":"native staged STEP to OCCT", "transfer_sha256":digest(path)}
                continue
            except KERNEL_ERRORS as exc:
                step_failure = failure(exc)
        try:
            shape = authority[name]
            row = qualified(shape, measured, name, frame=name==FRAME)
            shapes[name] = shape
            rows[name] = row | {"method":"archived embedded STEP and staged metric parity" if name!=FRAME
                                else "sealed exact frame BREP and relief with staged metric parity",
                                "native_step_issue":step_failure}
        except (*KERNEL_ERRORS, KeyError) as exc:
            rows[name] = failure(exc) | {"native_step_issue":step_failure}
    return shapes, rows, authority


def clipped(shape, limits, pad=.10):
    lo, hi = limits
    lo, hi = tuple(x-pad for x in lo),tuple(y+pad for y in hi)
    a,b = extent(shape)
    if all(l <= x <= y <= h for l,x,y,h in zip(lo,a,b,hi,strict=True)):
        return shape
    return common(shape,box(lo,hi))


def save(shape, path):
    assert not shape.isNull() and shape.isValid(), path
    shape.exportBrep(str(path))
    assert path.stat().st_size > 0, path
    return witness(shape) | {"file":path.name}


def measure(mover, peer, path=None):
    separation = gap(extent(mover), extent(peer))
    if separation > .001:
        return {"status":"disjoint bounds", "gap_lower_mm":separation}
    distance = mover.distToShape(peer)[0]
    assert isfinite(distance) and distance >= 0, distance
    if distance > 1e-6:
        return {"status":"separated", "gap_mm":distance}
    overlap = common(mover,peer)
    if volume(overlap) > EPS:
        row = save(overlap,path) if path is not None else witness(overlap)
        return {"status":"positive", "overlap_mm3":row["volume_mm3"], "witness":row}
    return {"status":"zero solid common", "overlap_mm3":volume(overlap), "gap_mm":distance}


def offset(x, fraction):
    return tuple(v*fraction for v in x)


def travel(shape, fixed, delta, dest, label, minimum_cell=.002, max_cells=96, guard=GUARD):
    """Cover a rigid stroke with a Lipschitz bound or an explicit failed interval.

    Point distance is 1-Lipschitz in the translation. Tests around a fitted
    seat with no positive gap may exhaust the bounded budget and remain open.
    """
    distance = dist(delta, (0,0,0))
    assert distance > 0
    region = swept(extent(shape),delta)
    if (separation := gap(region,extent(fixed))) > guard:
        return {"status":"clear", "gap_lower_mm":separation,
                "method":"complete swept bounds", "length_mm":distance}
    try:
        crop = clipped(fixed,region)
        if not crop.Solids:
            return {"status":"clear","gap_lower_mm":.10,
                    "method":"complete travel box and margin contain no peer solid","length_mm":distance}
        todo = [(0., distance)]
        cells = []
        while todo:
            lo, hi = todo.pop()
            mid = (lo+hi)/2
            drift = (hi-lo)/2
            body = moved(shape,offset(delta,mid/distance))
            row = measure(body,crop,dest/f"{label}-stop.brep")
            if row["status"] == "positive":
                return {"status":"blocked","length_mm":distance, "at_mm":mid,
                        "shift_mm":offset(delta,mid/distance),"witness":row,
                        "same_pose_set_reverse":True}
            lower = row.get("gap_lower_mm",row.get("gap_mm",0.))-drift
            if lower > guard:
                cells.append({"interval_mm":[lo,hi],"gap_lower_mm":lower})
            elif hi-lo <= minimum_cell or len(todo) + len(cells) >= max_cells:
                cells.append({"interval_mm":[lo,hi],"unresolved_at_mm":mid,
                              "distance_mm":lower+drift})
            else:
                todo.extend(((mid,hi),(lo,mid)))
        assert cells[0]["interval_mm"][0]==0. and cells[-1]["interval_mm"][1]==distance
        assert all(a["interval_mm"][1]==b["interval_mm"][0] for a,b in zip(cells,cells[1:]))
        return {"status":"unresolved" if any("unresolved_at_mm" in c for c in cells) else "clear",
                "length_mm":distance,"same_pose_set_reverse":True,"intervals":cells}
    except KERNEL_ERRORS as exc:
        return failure(exc)
