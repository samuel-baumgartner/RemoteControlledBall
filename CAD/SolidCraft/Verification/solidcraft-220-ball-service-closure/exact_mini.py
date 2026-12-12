"""Measure shortened Mini560 parks against placed G and H geometry."""
from functools import lru_cache
from math import acos, cos, dist, hypot, pi, sin
from pathlib import Path
import sys

from exact_left import (LeftShapes, FRAME, Part, V, bounds, box, check, localize,
                        moved, volume)
from native_geometry import GROUP, FORK
from integrate import MINI, OUT, WORK, digest, doc, read, write

STAGED_H = OUT / "solidcraft-220-v6-combined-service/receipts/H-all-peer.json"
WIRE = MINI / "continuous-replay.json"
WIRE_NAMES = tuple(f"Mini560 {lane} {kind} {i:02}" for lane in "AB"
                   for kind, count in (("jacket", 5), ("pad exit", 3))
                   for i in range(1, count+1))


def swept_bounds(shape, delta):
    lo, hi = bounds(shape)
    return (tuple(v + min(0, d) for v, d in zip(lo, delta, strict=True)),
            tuple(v + max(0, d) for v, d in zip(hi, delta, strict=True)))


def bound_gap(a, b):
    return max(max(x-v, u-y) for x,y,u,v in zip(*a, *b, strict=True))


def path_check(shape, peer, direction):
    """Certify positive-clearance intervals by a translation Lipschitz bound."""
    floor = bound_gap(swept_bounds(shape, direction), bounds(peer))
    if floor > .001:
        return {"status": "clear", "lower_mm": floor}
    span = hypot(*direction)
    queue = [(0.,1.)]
    floor = float("inf")
    samples = 0
    while queue:
        lo, hi = queue.pop()
        mid = (lo + hi) / 2
        current = moved(shape, tuple(x*mid for x in direction))
        gap = current.distToShape(peer)[0]
        samples += 1
        lower = gap - (hi-lo)*span/2 - .001
        if lower > 0:
            floor = min(floor, lower)
            continue
        if gap < .001:
            witness = check(current, peer)
            if witness.get("overlap_mm3", 0) > 2e-7:
                return {"status": "blocked", "fraction": mid, **witness}
        if hi - lo < .001 or samples >= 256:
            return {"status": "unresolved", "fraction": mid, "exact_distance_mm": gap,
                    "translation_interval_radius_mm": (hi-lo)*span/2}
        queue.extend(((mid, hi), (lo, mid)))
    return {"status": "clear", "lower_mm": floor, "distance_stations": samples}


class StageGeometry:
    def __init__(self, model):
        self.model = model
        self.state = read(WORK / "inventory.json")["staged"]
        self.transfers = read(WORK / "transfer.json")
        self.binding = read(WORK / "transfer-bound.json")

    @lru_cache
    def shape(self, name, seated=False):
        path = WORK / "stage-g" / f"{name}{'-seated' if seated else ''}.step"
        if name == FRAME:
            return LeftShapes(self.model)[FRAME]
        expected = self.binding["seated" if seated else "entry"][name]
        shape = Part.read(str(path))
        assert shape.isValid() and len(shape.Solids) == 1 and shape.isClosed(), name
        bbox = tuple(expected["bbox"][key] for key in ("min","max"))
        assert max(abs(a-b) for p,q in zip(bounds(shape),bbox,strict=True)
                   for a,b in zip(p,q,strict=True)) < .004, name
        assert abs(volume(shape)-expected["volume_mm3"]) < max(.02, volume(shape)*.0005), name
        return shape


def toolkit(geo):
    for name, pose, travel in (
        (FORK[0], (0.,155.,5.), (0.,-155.,0.)),
        (FORK[0], (0.,0.,5.), (0.,0.,-5.)),
        *((name, (0.,205.,0.), (0.,-205.,0.)) for name in FORK[1:]),
    ):
        yield name, "fork pickup", moved(geo.shape(name, True), pose), travel
    ledger = read(STAGED_H)
    for row in ledger["legs"].values():
        phase, name = row["phase"], row["moving"]
        assert all(r["status"] == "clear" for r in row["pairs"].values())
        travel = tuple(row["travel_mm"])
        if phase == "clamp":
            offset = (0.,0.,0.)
        elif phase == "driver park" or name == "WSAxialClamp":
            offset = (0.,3.6,0.)
        else:
            offset = tuple(a+b for a,b in zip(row["from_terminal_mm"],(0.,110.,0.),strict=True))
        shape = geo.shape(name, name in FORK)
        yield name, phase, moved(shape,offset), travel


def chord_rows(model, pose):
    features = {r["name"]:r for r in doc(model)["features"]}
    lanes = read(WIRE)["wire_route"]
    result = {}
    for lane,r in lanes.items():
        last = features[f"Converter {lane} section 15"]
        pad = tuple(a+b for a,b in zip(r["pad_mm"],pose,strict=True))
        root = features[f"Converter {lane} section 01"]["base"]
        installed = r["nominal_male_to_pad_mm"]
        # Retain the formed conductor at the board and the stock last
        # upstream bend. Both ends of the flexible segment point along +X.
        jacket_exit = tuple(a+b for a,b in zip(r["jacket_exit_mm"],pose,strict=True))
        free_length = float(last["height"]) + r["guide_to_pad_mm"] - r["formed_unjacketed_end_mm"]
        dx = jacket_exit[0] - last["base"][0]
        need = dist(last["base"],jacket_exit)
        # For an R8 centerline and +X tangent at both ends, the tangent's
        # polar angle cannot exceed min(s,L-s)/R. On L < pi*R, integration
        # implies dx >= 2R sin(L/2R). The same bound limits transverse shift.
        angle = free_length/16.
        signed_x_floor = 16.*sin(angle) if free_length < pi*8 else None
        max_transverse = 16.*(1.-cos(angle)) if free_length < pi*8 else None
        jacket_stock = installed - r["formed_unjacketed_end_mm"]
        chord = tuple(b-a for a,b in zip(root,jacket_exit,strict=True))
        jacket_distance = hypot(*chord)
        angles = [acos(max(-1.,min(1.,sum(a*b for a,b in zip(chord,tangent,strict=True))/jacket_distance)))
                  for tangent in (features[f"Converter {lane} section 01"]["axis"], (1.,0.,0.))]
        assert jacket_distance > 8.*sum(angles)
        constrained_floor = jacket_distance + 8.*sum(a-sin(a) for a in angles)
        result[lane] = {"installed_male_to_pad_mm": installed,
                        "installed_flexible_jacket_length_mm":jacket_stock,
                        "R8_jacket_length_lower_bound_mm":constrained_floor,
                        "R8_signed_jacket_deficit_mm":constrained_floor-jacket_stock,
                        "root_and_end_tangent_angles_rad":angles,
                        "fixed_male_chord_mm": dist(root,pad),
                        "fixed_male_signed_chord_deficit_mm": dist(root,pad)-installed,
                        "fixed_last_bend_and_formed_end_free_length_mm": free_length,
                        "fixed_last_bend_jacket_chord_mm": need,
                        "fixed_last_bend_signed_chord_deficit_mm": need-free_length,
                        "fixed_last_bend_R8_max_transverse_mm": max_transverse,
                        "fixed_last_bend_R8_min_axial_mm": signed_x_floor,
                        "actual_axial_mm": dx,
                        "actual_transverse_mm": hypot(*(a-b for a,b in zip(
                            jacket_exit[1:],last["base"][1:],strict=True)))}
    return result


def main(model, report):
    geo = StageGeometry(model)
    kit = list(toolkit(geo))
    local = {n:geo.shape(n) for n in (*GROUP,*WIRE_NAMES)}
    fork = geo.shape(FORK[0], True)
    stock = check(local[GROUP[0]], fork)
    assert 392.58 < stock["overlap_mm3"] < 392.62, stock
    result = {"archive_sha256": digest(model), "stock_early_H_fork_tray": stock,
              "scope": "Rigid converter tray, keeper, screws, PCB, component envelope and stock separated distal wire solids versus indexed H group. Exact independent R8 fixed-guide tests. No claim of a physically connected trajectory.",
              "source_H_peer_ledger_sha256": digest(STAGED_H), "parks": []}
    for dy,z in ((2.2,6.),(2.2,10.),(2.2,18.),(2.2,30.),(2.2,80.),
                 (50.2,10.),(46.2,14.),(44.2,18.)):
        pose = (0.,dy,z)
        moved_group = {n:moved(s,pose) for n,s in local.items()}
        hit = {}
        tested = 0
        minimum = float("inf")
        for peer, phase, shape, travel in kit:
            for name, solid in moved_group.items():
                row = path_check(shape,solid,travel)
                tested += 1
                if row["status"] != "clear":
                    hit[f"{phase} | {peer} | {name}"] = row
                else:
                    minimum = min(minimum,row["lower_mm"])
        radial_lower = min(hypot(bounds(solid)[0][1],bounds(solid)[0][2]) for solid in moved_group.values())
        result["parks"].append({"park_xyz_mm": pose, "H_pairs":tested,
            "radial_lower_from_YZ_bounds_mm":radial_lower,
            "H_minimum_clear_lower_mm": minimum, "H_unqualified_pairs": hit,
            "wires": chord_rows(model,pose)})
        print("Mini560", pose, "H blocked/unresolved", len(hit), "minimum qualified pair", minimum, flush=True)
        write(report, result)

    # Changing only the second linear leg keeps the sealed +Z6/+Y2.2 and
    # early part of the vertical corridor. Check a new +Y48 mm side exit
    # after reaching Z10 against all native entry bodies whose bounds can
    # meet the moving rigid packet.
    start = {n:moved(s,(0.,2.2,10.)) for n,s in local.items()}
    vector = (0.,48.,0.)
    all_relevant = {}
    reportable = set(geo.transfers["names"])
    aabb_minimum = float("inf")
    for name,body in start.items():
        for peer, row in geo.state.items():
            if peer in local or peer == "NominalShellEnvelope":
                continue
            native_bounds = tuple(row["bbox"][k] for k in ("min","max"))
            floor = bound_gap(swept_bounds(body,vector),native_bounds)
            if floor > .003:
                aabb_minimum = min(aabb_minimum,floor)
                continue
            assert peer in reportable, (name,peer)
            p = localize(geo.shape(peer),swept_bounds(body,vector),pad=.01)
            if not p.Solids:
                continue
            all_relevant[f"{name} | {peer}"] = path_check(body,p,vector)
    result["side_exit_at_Z10"] = {
        "from_xyz_mm":[0.,2.2,10.],"translation_mm":vector,"fixed_peer_inventory":len(geo.state),
        "cartesian_exclusions_minimum_mm":aabb_minimum,"near_pair_results":all_relevant,
        "external_support":"A parked receiving fixture and guide-release hardware remain to be modeled and checked."}
    write(report,result)


if __name__ == "__main__":
    main(*(Path(s) for s in sys.argv[1:]))
