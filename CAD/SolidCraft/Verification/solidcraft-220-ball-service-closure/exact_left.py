"""Exact local HandL solid checks from the native installed operands."""
from functools import lru_cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "solidcraft-220-ball-integrated"))
from focused_occt import Operands, V, Part, moved, volume
from integrate import OUT, WORK, digest, write

FRAME_SOURCE = OUT / "solidcraft-220-v5-wired-ws-integrated/frame-753-wired-ws.brep"
FRAME_CUT = OUT / "solidcraft-220-close-hand-operation/HandLPhaseRelief.step"
ANCHOR_SOURCE = OUT / "motor-62-220mm-hand-belt-openable-eye/HandLAnchorScrew001-shorter-head.brep"
FRAME = "ConnectedTrialFrame"
BELT = "HandLPart010"
JOURNALS = ("HandLPart018", "HandLPart019")
CARRIER = "HandLPart031"
ANCHOR = "HandLAnchorScrew001"


def bounds(shape):
    b = shape.optimalBoundingBox(False, False)
    return ((b.XMin,b.YMin,b.ZMin),(b.XMax,b.YMax,b.ZMax))


def distance_floor(a, b):
    return max(max(x-v, u-y) for x,y,u,v in zip(*bounds(a), *bounds(b), strict=True))


def box(lo, hi):
    return Part.makeBox(*(b-a for a,b in zip(lo,hi,strict=True)), V(*lo))


def localize(body, local_bounds, pad=.1):
    lo, hi = local_bounds
    return body.common(box([a-pad for a in lo], [b+pad for b in hi]))


def check(a, b, measure_clearance=True):
    floor = distance_floor(a, b)
    if floor > .001:
        return {"gap_lower_mm": floor, "method": "disjoint exact axis bounds"}
    common = a.common(b)
    assert common.isNull() or common.isValid()
    overlap = volume(common)
    if overlap > 2e-7:
        return {"overlap_mm3": overlap, "witness_bounds_mm": bounds(common)}
    if measure_clearance:
        return {"overlap_mm3": overlap, "gap_mm": a.distToShape(b)[0]}
    return {"overlap_mm3": overlap}


class LeftShapes:
    def __init__(self, source):
        self.operands = Operands(source)

    @lru_cache
    def __getitem__(self, name):
        if name == FRAME:
            old = Part.read(str(FRAME_SOURCE))
            frame = old.cut(Part.read(str(FRAME_CUT))).removeSplitter()
            assert abs(volume(old) - volume(frame) - 1.9017) < .002
            assert frame.isValid() and len(frame.Solids) == 1
            return frame
        if name == ANCHOR:
            return Part.read(str(ANCHOR_SOURCE))
        return self.operands[name]


def summary(body):
    return {"bounds_mm": bounds(body), "center_mm": tuple(sum((s.CenterOfMass*s.Volume for s in body.Solids),V()) / volume(body)),
            "volume_mm3": volume(body), "solid_count": len(body.Solids),
            "valid": body.isValid()}


OUTPUT_BEARINGS = tuple(f"HandLPart{i:03}" for i in range(20, 28))
OUTPUT_NEST = (*JOURNALS, *OUTPUT_BEARINGS, "HandLCaptiveHub", "HandLCaptiveLock",
               "HandLPart016", "HandLPart017", "PitchLPart021", "PitchLPart022",
               "PitchLPart023", "PitchLPart012")


def packet_checks(model, report):
    geo = LeftShapes(model)
    frame = geo[FRAME]
    packet = (*OUTPUT_NEST, BELT)
    result = {"archive_sha256": digest(model), "frame_authority_sha256": digest(FRAME_SOURCE),
              "frame_running_cut_sha256": digest(FRAME_CUT),
              "assumptions": [
                  "Grant supported outer Hand and Pitch shafts, the left Pitch cartridge, the lower cap and screws, and Hand input timing parts clear before checking these rigid groups.",
                  "The checks grant both anchors out. The exact frame and upper carrier remain fixed.",
                  "Endpoint obstructions reject the stated leg and its reverse. Open endpoint samples carry no continuous or global-topology claim."],
              "packet_geometry": {n:summary(geo[n]) for n in packet}, "trials": []}
    for label, vector, names, peers in (
        ("right-bench direction, belt and output nest together", (0,2,0), packet, (FRAME,CARRIER)),
        ("radial lower exit, belt and output nest together", (0,-2,0), packet, (FRAME,CARRIER)),
        ("inboard axial feed, belt and output nest together", (3.34,0,0), packet, (FRAME,CARRIER)),
        ("outboard axial feed, belt and output nest together", (-3.34,0,0), packet, (FRAME,CARRIER)),
        ("belt and both timing halves, bronze retained on support", (0,2,0),
         (*JOURNALS,BELT), (FRAME,CARRIER,*OUTPUT_BEARINGS)),
        ("outboard fixed carrier lip granted away", (0,-2,0), (JOURNALS[1],), (FRAME,BELT)),
    ):
        checks = {}
        for name in names:
            position = moved(geo[name], vector)
            for peer in peers:
                if peer in (FRAME,CARRIER) and distance_floor(position, geo[peer]) <= .001:
                    operand = localize(geo[peer],bounds(position),pad=.15)
                    if not operand.Solids:
                        continue
                else:
                    operand = geo[peer]
                witness = check(position, operand, measure_clearance=False)
                if witness.get("overlap_mm3",0)>2e-7:
                    checks[f"{name} | {peer}"] = witness
                    if label != "outboard fixed carrier lip granted away":
                        break
            if checks and label != "outboard fixed carrier lip granted away":
                break
        result["trials"].append({"motion":label,"translation_mm":vector,
                                  "moving":list(names),"fixed":list(peers),"positive_witnesses":checks})
        print("HandL packet", label, len(checks), flush=True)
        write(report,result)
    # Section the carrier lip without modifying the installed carrier. The
    # section locates a possible replaceable part, and is only a material budget.
    lip_box = box((-59.57,-9.,-9.),(-59.39,9.,9.))
    lip = geo[CARRIER].common(lip_box)
    positive = result["trials"][-1]["positive_witnesses"]
    assert 51.0 < positive[f"{JOURNALS[1]} | {FRAME}"]["overlap_mm3"] < 51.1
    assert 32.6 < positive[f"{JOURNALS[1]} | {BELT}"]["overlap_mm3"] < 32.7
    result["carrier_lip_section"] = {"section_box_mm":bounds(lip_box),"common_mm3":volume(lip),
        "separate_lip_alone_does_not_open_radial_route":True}
    result["qualified_complete_release"] = False
    write(report,result)


if __name__ == "__main__":
    packet_checks(*(Path(s) for s in sys.argv[1:]))
