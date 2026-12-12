"""Test a keyed hand-removable web insert in the linked HandL chassis passage."""
from pathlib import Path
import sys

from exact_left import (ANCHOR, BELT, CARRIER, FRAME, LeftShapes, Part, V, bounds,
                        box, check, localize, moved, summary, volume)
from frame_link import search
from integrate import WORK, digest, doc, read, write

# The straight +X release preserves the world-normal seating face at the closed end.
# The stepped YZ aperture provides distinct opposed shear faces.
X_SEAT = -54.9
OPENING_STOPS = (-49.15,-47.4,-45.2,-42.1,-37.)
# Main rectangle in world YZ and a narrower upper key.
PROFILE = ((10.45,26.16,15.05,28.36),(11.00,28.10,14.50,29.10))
FIT = .02
PROTECTED = ("HandLPart020","HandLPart021","HandLPart022","HandLPart023",
             "HandLPart024","HandLPart025","HandLPart026","HandLPart027",
             "HandLPart030","PitchLPart021","PitchLPart022","PitchLPart023","PitchLPart012")


def keyed_prism(clearance, opening):
    parts = [box((X_SEAT,y0+clearance,z0+clearance),(opening,y1-clearance,z1-clearance))
             for y0,z0,y1,z1 in PROFILE]
    cut = parts[0].fuse(parts[1]).removeSplitter()
    assert cut.isValid() and len(cut.Solids)==1
    return cut


def altered_loop(remaining, belt, source):
    [feature] = [f for f in doc(source)["features"] if f["type"]=="move"
                 and "HandLPart009" in f["bodies"] and f["angle"]=="HandLInput * 1"]
    u = V(0,*feature["origin"][1:])
    u.normalize()
    w = V(0,-u.z,u.y)
    x = sum(q[0] for q in bounds(belt))/2
    return search(remaining,belt,x,u,w,WORK/"bridge")


def trial(source, topology, output):
    geo = LeftShapes(source)
    frame, belt = geo[FRAME],geo[BELT]
    trials = []
    for stop in OPENING_STOPS:
        pocket = keyed_prism(0.,stop)
        fit = keyed_prism(FIT,stop)
        plug = frame.common(fit).removeSplitter()
        remaining = frame.cut(pocket).removeSplitter()
        row = {"X_open_mm":stop,"frame_valid":remaining.isValid(),"frame_solids":len(remaining.Solids),
               "plug_valid":plug.isValid(),"plug_solids":[summary(s) for s in plug.Solids]}
        trials.append(row)
        print("HandL axial web insert", stop, row, flush=True)
        if row["frame_valid"] and row["frame_solids"]==1 and row["plug_valid"] and len(plug.Solids)==1:
            break
    else:
        write(output,{"source_sha256":digest(source),"key_profile_yz_mm":PROFILE,"boolean_trials":trials,
                      "disposition":"No valid one-piece insert remained in the tested original web."})
        return
    exact = Part.makePolygon([*(V(*p) for p in topology["fixed_frame_linking_curve"]["nodes_mm"]),
                             V(*topology["fixed_frame_linking_curve"]["nodes_mm"][0])])
    original_curve_gap = exact.Length - remaining.common(exact).Length
    assert original_curve_gap>1.
    local = localize(remaining,bounds(pocket),pad=.30)
    assert local.isValid()
    row = {
        "source_sha256":digest(source),"preferred_motion":"straight positive X on a support",
        "key_profile_yz_mm":PROFILE,"release_axis_bounds_mm":[X_SEAT,stop],"side_fit_mm":FIT,
        "removed_ground_volume_mm3":volume(frame)-volume(remaining),
        "replaced_web_stock_mm3":volume(plug),"pocket_leaves_single_ground_solid":True,
        "original_exact_fixed_loop_length_opened_mm":original_curve_gap,
        "protected_parts":{n:check(pocket,geo[n]) for n in PROTECTED},
        "operating_part_subset_of_source":volume(plug.cut(frame)) < 2e-7,
        "protected_belt_at_installed_seat":check(plug,belt),
        "seating_and_shear_reactions":{},"boolean_trials":trials,
    }
    for label, delta in (
        ("negative X seating", (-.03,0.,0.)),
        ("negative Y keyed shear",(0.,-.04,0.)),
        ("positive Y keyed shear",(0.,.04,0.)),
        ("negative Z keyed shear",(0.,0.,-.04)),
        ("positive Z keyed shear",(0.,0.,.04)),
    ):
        row["seating_and_shear_reactions"][label] = check(moved(plug,delta),local)
    # A YZ keyed-profile extrusion covers every point of the plug during
    # the +X release. Union the matched stepped pockets and continue them
    # beyond the original opening onto the proposed receiving support.
    blo,bhi=bounds(plug)
    cover_parts = [box((blo[0]+.001,y0+FIT,z0+FIT),(bhi[0]+22.,y1-FIT,z1-FIT))
                   for y0,z0,y1,z1 in PROFILE]
    cover = cover_parts[0].fuse(cover_parts[1]).removeSplitter()
    assert cover.isValid()
    carriage = {"retained frame":check(cover,localize(remaining,bounds(cover),pad=.10))}
    for name in (BELT,CARRIER,ANCHOR):
        if name==ANCHOR:
            s=moved(geo[name],(0,30,0))
        else:
            s=geo[name]
        carriage[name] = check(cover, s)
    row["release_cover_against_fixed_operands"]=carriage
    row["checked_positive_X_motion_mm"]=22.
    # Existing improved M3 axis and cap pair stay outside the removable key.
    # Use exact dimensions to assess reuse before altering a native seat.
    anchor=geo[ANCHOR]
    row["existing_anchor_to_key_at_seat"]=check(anchor,plug)
    row["existing_anchor_reuse"] = (
        "The existing screw does not cut through the insert. An added clamp lug would need a new positive load path and local clearance."
    )
    write(output,row)
    folder=WORK/"bridge"
    folder.mkdir(exist_ok=True)
    alternate=altered_loop(remaining,belt,source)
    row["alternate_fixed_frame_link"]=alternate
    row["disposition"]=(
        "Reversible full closed-belt release still blocked by a different exact fixed frame link."
        if alternate.get("absolute_linking_number")==1
        else "The bounded alternate-link search is inconclusive. A complete cut set and qualified physical pickup remain open."
    )
    plug.exportBrep(str(folder/"HandLKeyedWebInsertTrial.brep"))
    pocket.exportBrep(str(folder/"HandLKeyedWebPocketTrial.brep"))
    write(output,row)


if __name__=="__main__":
    source,topology,out=map(Path,sys.argv[1:])
    trial(source,read(topology),out)
