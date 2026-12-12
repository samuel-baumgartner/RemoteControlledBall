"""Measure the complete guarded belt-span cut and exact service stops."""
from math import hypot
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent / "solidcraft-220-ball-service-closure"
sys.path.insert(0, str(BASE))
from exact_left import (BELT, CARRIER, FRAME, JOURNALS, LeftShapes, Part, V, bounds, box,
                        check, localize, moved, summary, volume)
from bridge_trial import PROTECTED
from integrate import digest, doc, read, write

GUARD = .040


def capsule(x, u, radius):
    a = V(x, 0, 0)
    b = a + 72*u
    w = V(0, -u.z, u.y)
    return Part.Wire([
        Part.makeLine(a-radius*w,b-radius*w),
        Part.Arc(b-radius*w,b+radius*u,b+radius*w).toShape(),
        Part.makeLine(b+radius*w,a+radius*w),
        Part.Arc(a+radius*w,a-radius*u,a-radius*w).toShape()])


def witness(shape):
    return {"solids": len(shape.Solids), "faces": len(shape.Faces), "edges": len(shape.Edges),
            "vertices": len(shape.Vertexes), "volume_mm3": volume(shape),
            "area_mm2": shape.Area, "length_mm": shape.Length,
            "bounds_mm": None if not shape.Vertexes else bounds(shape)}


def cut(source, dest):
    geo = LeftShapes(source)
    frame, belt, carrier = (geo[n] for n in (FRAME, BELT, CARRIER))
    [axis] = [f for f in doc(source)["features"] if f["type"] == "move"
              and "HandLPart009" in f["bodies"] and f["angle"] == "HandLInput * 1"]
    _, y, z = axis["origin"]
    assert abs(hypot(y,z)-72) < 2e-7
    u = V(0,y/72,z/72)
    x = sum(p[0] for p in bounds(belt))/2
    rim = capsule(x, u, 6.74)
    assert rim.isClosed() and abs(rim.Length-belt.common(rim).Length)<2e-5
    disk = Part.Face(rim)
    guard = Part.Face(capsule(x-GUARD,u,6.74+GUARD)).extrude(V(2*GUARD,0,0))
    assert guard.isValid() and len(guard.Solids) == 1
    for name, shape in (("HandLExactSpan",disk),("HandLGuardedSpan",guard)):
        shape.exportBrep(str(dest/f"{name}.brep"))
    evidence = {"source_sha256": digest(source), "working_sheet_x_mm": x,
                "perimeter_length_mm": rim.Length,
                "perimeter_in_indexed_belt_mm": belt.common(rim).Length,
                "guard_mm": GUARD, "original_exact_span": {}, "guarded_occupied": {}}
    for name, solid in ((FRAME,frame),(CARRIER,carrier)):
        local = localize(solid,bounds(guard))
        raw = local.common(disk)
        occupied = local.common(guard)
        evidence["original_exact_span"][name] = witness(raw)
        evidence["guarded_occupied"][name] = [summary(s) for s in occupied.Solids]
        print(name, evidence["original_exact_span"][name], flush=True)
    filled = localize(frame,bounds(guard)).common(guard)
    assert filled.isValid()
    filled.exportBrep(str(dest/"HandLCompleteGuardedFrameOccupancy.brep"))
    grand = frame.cut(guard).removeSplitter()
    assert grand.isValid()
    evidence["fixed_remainder"] = witness(grand)
    evidence["uncovered_span"] = witness(localize(grand,bounds(guard)).common(disk))
    assert all(evidence["uncovered_span"][k] == 0 for k in ("solids","faces","edges","vertices"))
    evidence["installed_protected_operands"] = {}
    for name in dict.fromkeys((*JOURNALS,*PROTECTED,"HandLPart030","HandLPart009",BELT,CARRIER)):
        shape = geo[name]
        evidence["installed_protected_operands"][name] = check(filled,shape)
    evidence["reopened_positive_loop_controls"] = {}
    prior = read(BASE/"receipts/HandL-keyed-bridge-trial.json")
    pocket = Part.read(str(BASE/"geometry/HandLKeyedWebPocketTrial.brep"))
    insert = Part.read(str(BASE/"geometry/HandLKeyedWebInsertTrial.brep"))
    assert insert.isValid() and len(insert.Solids) == 1 and pocket.isValid()
    for name, ground in (("HandLFrameLinkingCurve",frame),
                         ("HandLAlternateLinkAfterTrialPocket",frame.cut(pocket).removeSplitter())):
        geometry = BASE/f"geometry/{name}.brep"
        loop = Part.read(str(geometry))
        row = {"sha256": digest(geometry), "curve_mm": loop.Length,
               "outside_ground_mm": sum(abs(edge.Length-ground.common(edge).Length) for edge in loop.Edges),
               "min_belt_gap_mm": loop.distToShape(belt)[0],
               "closed":loop.isClosed(),
               "guard_opened_length_mm": loop.common(guard).Length,
               "replacement_opens_length_mm": loop.Length-grand.common(loop).Length,
               "signed_crossings": []}
        nodes = (prior["alternate_fixed_frame_link"] if "Alternate" in name else
                 read(BASE/"receipts/HandL-grounding-topology.json")["fixed_frame_linking_curve"])["nodes_mm"]
        for a, b in zip(nodes, nodes[1:]+nodes[:1], strict=True):
            if (a[0]-x)*(b[0]-x) < 0:
                t = (x-a[0])/(b[0]-a[0])
                p = V(*(i+(j-i)*t for i,j in zip(a,b)))
                row["signed_crossings"].append(
                    {"xyz_mm":tuple(p), "on_disk":Part.Vertex(p).distToShape(disk)[0] < 1e-7,
                     "sign":1 if b[0]>a[0] else -1})
        row["linking_number"] = sum(r["sign"] for r in row["signed_crossings"] if r["on_disk"])
        assert row["closed"] and abs(row["linking_number"]) == 1
        assert row["outside_ground_mm"] < 2e-6 and row["replacement_opens_length_mm"] > .05
        evidence["reopened_positive_loop_controls"][name] = row
    write(dest/"HandL-complete-span.json",evidence)

    # Grant the exact complete slice removed. Recheck the closest archived
    # journal moves against the changed frame and the unchanged belt.
    rows = []
    for name, delta, peer in (
        (JOURNALS[0], (0.,2.,0.), FRAME),
        (JOURNALS[0], (0.,-2.,0.), FRAME),
        (JOURNALS[0], (3.34,0.,0.), FRAME),
        (JOURNALS[0], (-3.34,0.,0.), FRAME),
        (JOURNALS[1], (0.,-2.,0.), FRAME),
        (JOURNALS[1], (0.,-2.,0.), BELT),
    ):
        operand = grand if peer == FRAME else belt
        posed = moved(geo[name], delta)
        local = localize(operand,bounds(posed),pad=.10)
        overlap = posed.common(local)
        row = {"moving":name,"translation_mm":delta,"peer":peer,"witness":witness(overlap)}
        assert overlap.isValid() and volume(overlap) > 2e-7
        if name == JOURNALS[0] and delta == (0.,-2.,0.):
            overlap.exportBrep(str(dest/"HandLCompleteCutMinusY2JournalStop.brep"))
        rows.append(row)
    write(dest/"HandL-after-complete-cut.json", {"source_sha256":digest(source),
          "same_fixed_frame_authority_sha256":digest(BASE/"receipts/HandL-supported-packet.json"),
          "stops":rows})


if __name__ == "__main__":
    cut(*(Path(p) for p in sys.argv[1:]))
