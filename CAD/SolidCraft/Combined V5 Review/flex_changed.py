"""Replay the twenty outward-bounded flex spans against the changed peers."""
from pathlib import Path
import json
import os
import sys

OWN = Path(__file__).resolve().parent
WORK = Path(os.environ["SC_RUNTIME"])
FRAME = "ConnectedTrialFrame"
CHANGED = (FRAME, "InstalledPiece327", "InstalledV79V78BatterySaddle", "BatteryMountScrew")

WIRED = OWN.parent / "solidcraft-220-v3-wired-integration"
sys.path.insert(0, str(WIRED))
from flex import D, I, Part, Span, anchor, bounds, certify, mapped, peer_region

REGION = (-77, -34, -63, 25, -112, -46)


def operand(n):
    path = WORK / ("frame-753-after.brep" if n == FRAME else f"operating/{n}.step")
    solid = Part.read(str(path))
    assert solid.isValid() and len(solid.Solids) == 1, n
    return solid.Solids[0]


def changed_flex(indices):
    installed = {n: operand(n) for n in CHANGED}
    fixed = [(n, s, bounds(s), 0.) for n, s in peer_region(installed, REGION).items()]
    female = {"V78XT60Female": operand("V78XT60Female")}
    for i in indices:
        row = certify(i, {"female": female}, {"Female": {}}, fixed)
        row["changed_peers_before_region_clip"] = sorted(installed)
        row["exact_changed_peers_in_region"] = [r[0] for r in fixed]
        row["qualification"] = "Changed-peer flex delta. Retained holder and other unchanged peer coverage is from the wired V4 certificate."
        (WORK / f"flex-changed-{i:02}.json").write_text(json.dumps(row, indent=2) + "\n")
        print(i, len(row["accepted"]), len(row["unresolved_or_positive"]), flush=True)


def delta_bounds():
    """Anchor the previous proof and cover all new material in world Y."""
    ws = OWN.parent / "solidcraft-220-v4-ws-clearance"
    combined = OWN.parent / "solidcraft-220-v4-combined-service"
    additions = {
        "frame_boss": Part.read(str(ws / "ws-left-anchor-boss.step")).BoundBox.YMin,
        "former_pilot_fill": Part.read(str(ws / "ws-left-pilot-fill.step")).BoundBox.YMin,
        "saddle_pad": 15.16,
        "relocated_stock_screw": operand("BatteryMountScrew").BoundBox.YMin,
    }
    source = [r for r in mapped("selected-routes.json") if r["stage"] in ("open", "unplug")]
    corrections = json.loads((WIRED / "route-adjustments.json").read_text())["B_vertex_2_Y_midspan_mm"]
    rows = []
    for i, (first, last) in enumerate(zip(source, source[1:])):
        old = json.loads((combined / "receipts" / f"v4-flex-span-{i:02}.json").read_text())
        assert not old["unresolved_or_positive"]
        poses = [(r["female_pose"][0], r["female_pose"][-1]) for r in (first, last)]
        covers = {}
        for lane in "AB":
            span = Span(lane, anchor(lane, first["name"]), anchor(lane, last["name"]),
                        poses, corrections.get(str(i), 0.) if lane == "B" else 0.)
            # The solved root changes X only. An interior circular fillet is
            # inside its corner triangle, and all straight sections are
            # inside their endpoint segment. Both sleeves fit in a 2 mm band.
            waypoints = span.points(D(I(0., 1.)), D(0.))
            upper = (I(max(point[1].val.hi for point in waypoints)) + 2.002).hi
            gaps = {n: (I(limit) - upper).lo for n, limit in additions.items()}
            assert min(gaps.values()) > 0, (i, lane, gaps)
            covers[lane] = {"padded_harness_y_upper_mm": upper, "minimum_Y_gap_by_addition_mm": gaps}
        rows.append({"span": i, "names": old["names"], "lane_covers": covers,
                     "inherited_accepted_cells": len(old["accepted"])})
    assert len(rows) == 20 and sum(r["inherited_accepted_cells"] for r in rows) == 744
    result = {"changed_material_Y_lower_mm": additions, "spans": rows,
              "coverage": "All 20 forward and reverse spans. Frame, cradle and saddle cuts remove stock; all new stock is enclosed by the listed additions.",
              "minimum_added_material_gap_mm": min(g for r in rows for a in r["lane_covers"].values()
                                                   for g in a["minimum_Y_gap_by_addition_mm"].values())}
    (WORK / "flex-all-delta-bounds.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["--delta"]:
        delta_bounds()
    else:
        changed_flex(list(map(int, sys.argv[1:])))
