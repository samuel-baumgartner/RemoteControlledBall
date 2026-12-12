"""Resolve causal blockers with retained peers and a separate key-trim experiment."""
from math import cos, hypot, pi

from exact_geometry import (EPS, GUARD, Part, V, box, check_boolean, check_shape, clipped,
                            common, extent, moved, read, save, travel, volume, write)
from hand import capsule
from integrate import doc
from operators import exact_at, source_cover, status_checks
from screw_gate import screw_gate
from scope import (ARCHIVE, BELT, CAP, CAP_SCREWS, DUAL, FRAME, INPUT_STACK, LOWER, PULLEY,
                   REMOVABLE, SUPPORTED, UPPER, UPPER_STACK, extent as native_extent,
                   gap, swept)

KEY = "keyed lower support"
PRIOR = SUPPORTED/"geometry"
SEAT = LOWER[0]
JOURNAL = LOWER[1]
PACKET = (BELT,*LOWER,KEY)
STOCK_LAND = REMOVABLE/"geometry/HandL-lower-reaction-shoe-trial.brep"


def stations(label, movers, peers, displacements, destination, native=None):
    """Record exact stops and the near, zero, and excluded pairs at each point."""
    data = []
    for i, delta in enumerate(displacements):
        pairs, excluded = {}, 0
        for name in movers:
            b = extent(moved(movers[name],delta))
            for other in sorted(peers.keys() - movers.keys()):
                peer = peers[other]
                if gap(b,extent(peer))>.001:
                    excluded += 1
                    continue
                pairs[f"{name} | {other}"] = exact_at(
                    movers[name],peer,delta,destination,f"{label}-{i:02}-{name}-{other}")
            if native:
                for other in native.keys()-peers.keys()-movers.keys():
                    if gap(b,native_extent(native[other])) <= .001:
                        pairs[f"{name} | {other}"] = {"status":"unresolved",
                                                     "reason":"native extent intersects, exact transfer unavailable"}
        data.append({"translation_mm":delta,"pairs":pairs,"disjoint_exact_bound_pairs":excluded,
                     "stops":status_checks(pairs),"same_pose_reverse":True})
    return data


def continuity(label, movers, all_peers, delta, destination, native):
    near = {}
    for name, shape in movers.items():
        swept_box = swept(extent(shape),delta)
        for other in sorted(all_peers.keys()-movers.keys()):
            peer = all_peers[other]
            if gap(swept_box,extent(peer)) <= GUARD:
                near[f"{name} | {other}"] = travel(shape,peer,delta,destination,
                    f"{label}-{name}-{other}",minimum_cell=.005,max_cells=36)
        for other in native.keys()-all_peers.keys()-movers.keys():
            if gap(swept_box,native_extent(native[other])) <= GUARD:
                near[f"{name} | {other}"] = {"status":"unresolved","reason":"unqualified transfer"}
    return {"stroke_mm":delta,"near_pairs":near,"obstructed_or_open_pairs":status_checks(near),
            "inverse_same_pose_set":True}


def make_trials(shapes, after, native, destination):
    """Probe the named precursor operations while the closed belt stays indexed."""
    meters = native["home"]
    rows = {"fixed_belt":BELT,"trials":{}}
    groups = rows["trials"]
    for label, base, names, vectors in (
        ("cap-axial-seated", shapes, (CAP,), ((-.15,0,0),(-.50,0,0))),
        ("cap-axial-shafts-parked", after, (CAP,), ((-.15,0,0),(-.50,0,0),(-3,0,0))),
        ("pulley-inboard", after, (PULLEY,), ((.12,0,0),(.30,0,0),(3.5,0,0))),
        ("pulley-outboard", after, (PULLEY,), ((-.12,0,0),(-.30,0,0),(-3.5,0,0))),
        ("pulley-drive-stack-inboard", after, tuple(n for n in INPUT_STACK if n!="HandLPart011"),
         ((.25,0,0),(.50,0,0),(3.5,0,0))),
        ("pulley-drive-stack-outboard", after, tuple(n for n in INPUT_STACK if n!="HandLPart011"),
         ((-.25,0,0),(-.50,0,0),(-3.5,0,0))),
        ("upper-journal-plus-Y", after, (UPPER,), ((0,.25,0),(0,.50,0),(0,2,0))),
        ("upper-stack-plus-Y", after, UPPER_STACK, ((0,.25,0),(0,.50,0),(0,2,0))),
    ):
        print("Checking",label,flush=True)
        movers = {n:base[n] for n in names}
        samples = stations(label,movers,base,vectors,destination,meters)
        groups[label] = {"moving":names,"retained":sorted(base.keys()-movers.keys()),"stations":samples}
    for label, names, delta in (
        ("pulley-inboard-first", (PULLEY,), (.12,0,0)),
        ("pulley-outboard-first", (PULLEY,), (-.12,0,0)),
        ("upper-stack-plus-Y-first", UPPER_STACK, (0,.25,0)),
    ):
        print("Continuous first precursor leg",label,flush=True)
        groups[label] = continuity(label,{n:after[n] for n in names},after,delta,destination,meters)
    rows["cap_screw_release"] = {}
    for index, name in enumerate(CAP_SCREWS):
        print("Checking",name,"negative Y split cap screw",flush=True)
        shape = after[name]
        z = (-1 if index == 0 else 1)*10.32
        start=(0.,0.,0.)
        stroke=(0,-8.,0)
        center=V(-57.39,0,z)
        # Circular shank and a filled head envelope bound all thread clocks.
        # No modeled helix is inferred from the smooth shank.
        seed = [Part.makeCylinder(r, hi-lo, center+V(0,lo,0), V(0,1,0))
                for r,lo,hi in ((1.00001,-2.81001,3.72001),(1.72001,-3.87001,-2.80999))]
        measured = volume(check_boolean(shape.cut(seed),"split screw circular containment"))
        assert measured < 2e-6,(name,measured)
        spans = [Part.makeCylinder(r, hi-lo+8, center+V(0,lo-8,0),V(0,1,0))
                 for r,lo,hi in ((1.00001,-2.81001,3.72001),(1.72001,-3.87001,-2.80999))]
        socket_faces = [f for f in shape.Faces if type(f.Surface).__name__=="Plane"
                        and abs(f.CenterOfMass.y+3.32)<.001]
        tool = Part.makeCylinder(.70,21.13,center+V(0,-25,0),V(0,1,0))
        solid_nose = Part.makeCylinder(.70,.25,center+V(0,-3.87,0),V(0,1,0))
        rows["cap_screw_release"][name] = {
            "axis":"negative Y out of native head face","head_diameter_mm":3.44,
            "shank_diameter_mm":2.0,"socket_floor_faces":len(socket_faces),
            "nominal_socket_nose_probe":exact_at(solid_nose,shape,start,destination,f"{name}-socket"),
            "driver_straight_approach_cover":source_cover(tool,after,meters,destination,f"{name}-driver",(name,)),
            "cylindrical_stock_outside_covers_mm3":measured,
            "continuous_rotation_agnostic_covers":{
                k:source_cover(s,after,meters,destination,f"{name}-{k}",(name,))
                for k,s in zip(("shank","head"),spans,strict=True)
            },
            "exact_signed_stations":stations(f"{name}-withdraw", {name:shape},after,
                (start,(0,-.25,0),(0,-1,0),(0,-4,0),stroke,(0,.25,0)),destination,meters),
            "withdrawal_and_reseat_qualified":False,
        }
    trial_park = after | {n:moved(after[n],(0,-8,0)) for n in CAP_SCREWS}
    rows["conditional_parked_screws_upper_first"] = stations(
        "upper-parked-screws",{n:after[n] for n in UPPER_STACK},trial_park,
        ((0,.25,0),(0,.50,0)),destination,meters)
    return rows, trial_park


def base_frame(shape):
    span = Part.read(str(DUAL/"geometry/HandLGuardedSpan.brep"))
    disk = Part.read(str(DUAL/"geometry/HandLExactSpan.brep"))
    cut = check_boolean(shape.cut(span),"complete guarded span")
    opened = check_shape(cut.removeSplitter(),"four-crossing opened frame")
    assert len(common(clipped(shape,extent(span)),span).Solids) == 4
    assert len(common(clipped(shape,extent(disk)),disk).Faces) == 4
    assert not common(clipped(opened,extent(disk)),disk).Vertexes
    return opened


def phase_geometry(stroke, guard):
    """Tight analytic cover for every belt phase through a straight −Y leg.

    The outer disk offset of the parallelogram equals the union of that
    parallelogram, the four edge strips and the four vertex disks. The
    intersection of the two inner endpoint capsules is excluded throughout
    the motion by convexity.
    """
    center = [f["origin"] for f in doc(ARCHIVE)["features"] if f["type"]=="move"
              and PULLEY in f["bodies"] and f["angle"]=="HandLInput * 1"]
    [(_,cy,cz)] = center
    assert abs(hypot(cy,cz)-72.) < 2e-7
    u = V(0,cy/72.,cz/72.)
    x = -54.23-guard
    width = 3.18+2*guard
    r = 20/pi
    ro = r+.80+guard
    ri = (r-.48)*cos(.39/r)-guard
    start = Part.Face(capsule(x,u,ri)).extrude(V(width,0,0))
    if stroke == 0:
        outer = Part.Face(capsule(x,u,ro)).extrude(V(width,0,0))
        return check_shape(outer.cut(start).removeSplitter(),"full phase cover")
    a = V(x,0,0)
    b = V(x,cy,cz)
    c = b + V(0,-stroke,0)
    d = a + V(0,-stroke,0)
    polygon = (a,b,c,d)
    def prism(points):
        return Part.Face(Part.makePolygon([*points,points[0]])).extrude(V(width,0,0))
    outer = prism(polygon)
    pieces = []
    for p,q in zip(polygon,(*polygon[1:],a),strict=True):
        v = q-p
        perpendicular = V(0,-v.z,v.y)*(ro/v.Length)
        pieces.append(prism([p+perpendicular,q+perpendicular,q-perpendicular,p-perpendicular]))
        pieces.append(Part.makeCylinder(ro,width,p,V(1,0,0)))
    outer = check_shape(outer.fuse(pieces).removeSplitter(),"outer swept convex cover")
    inner = common(start,moved(start,(0,-stroke,0)))
    return check_shape(outer.cut(inner).removeSplitter(),"swept phase cover")


def support(shapes, destination, receipts):
    frame = base_frame(shapes[FRAME])
    land = check_shape(Part.read(str(STOCK_LAND)),"sealed lower reaction land")
    old = check_shape(Part.read(str(PRIOR/"HandL-keyed-lower-support-trial.brep")),"sealed keyed support")
    slot = Part.read(str(PRIOR/"HandL-key-slot-cutting-envelope.brep"))
    ground = check_shape(frame.cut([land,slot]).removeSplitter(),"retained frame with source key slot")
    belt = shapes[BELT]
    trim = .10
    tongue = box((-51.9,-13.,-3.2),(-50.85,-6.6-trim,-2.65))
    trial = check_shape(land.fuse(tongue).removeSplitter(),"trimmed key with original reaction land")
    assert volume(check_boolean(land.cut(trial),"trimmed land retention")) < EPS
    removal = check_boolean(old.cut(trial),"tongue trim stock")
    assert volume(check_boolean(trial.cut(old),"no added key material"))<EPS
    row = {"trim_mm":trim,"trim_plane_y_mm":-6.6-trim,"new_fasteners":0,
           "trimmed_material":save(removal,destination/"key-tip-removed.brep"),
           "trimmed_key":save(trial,destination/"trimmed-key.brep"),
           "near_reaction_land_removed_mm3":volume(land.cut(trial)),
           "old_indexed_at_seat":exact_at(old,belt,(0,0,0),destination,"key-stock-indexed"),
           "trimmed_indexed_at_seat":exact_at(trial,belt,(0,0,0),destination,"key-trimmed-indexed"),
           "phase_geometry_source":"pinned 92T 2 mm pitch cover and native drive axes"}
    current = phase_geometry(0,0.)
    row["index_belt_outside_operating_cover_mm3"] = volume(check_boolean(belt.cut(current),"belt cover containment"))
    assert row["index_belt_outside_operating_cover_mm3"] < 2e-6
    row["trimmed_key_against_all_belt_phases"] = exact_at(trial,current,(0,0,0),destination,"trimmed-key-phase")
    row["stock_key_against_all_belt_phases"] = exact_at(old,current,(0,0,0),destination,"stock-key-phase")
    row["trimmed_key_against_frame"] = exact_at(trial,ground,(0,0,0),destination,"key-seat")
    reactions = {}
    for axis,sign in ((0,-1),(0,1),(1,-1),(1,1),(2,-1),(2,1)):
        label = ("-" if sign<0 else "+")+"XYZ"[axis]
        delta = tuple(.08*sign if i==axis else 0. for i in range(3))
        reactions[label] = {"stock":exact_at(old,ground,delta,destination,f"reaction-stock-{label}"),
                            "trimmed":exact_at(trial,ground,delta,destination,f"reaction-trimmed-{label}")}
    row["0p08_mm_key_shear_and_axial_retention"] = reactions
    row["journal_land_reactions"] = {}
    for label,delta in (("-Y",(0,-.03,0)),("+Y",(0,.03,0)),("-Z",(0,0,-.03)),("+Z",(0,0,.03))):
        row["journal_land_reactions"][label] = {
            k:exact_at(shapes[JOURNAL],p,delta,destination,f"journal-{k}-reaction-{label}")
            for k,p in (("land",land),("trimmed",trial))}
    row["screened_belt_relief"] = {}
    for stroke in (.25,2.):
        print("Checking full belt phase/translation cover",stroke,flush=True)
        label = str(stroke).replace(".","p")
        cover = phase_geometry(stroke,.02)
        row["screened_belt_relief"][label] = {
          "stroke_mm":stroke,"cover_axial_and_radial_guard_mm":.02,
          "frame_material_in_cover":exact_at(cover,ground,(0,0,0),destination,f"phase-belt-swept-{label}-frame"),
          "stationary_protected_land_in_cover":exact_at(cover,land,(0,0,0),destination,f"phase-belt-swept-{label}-land"),
          "stationary_trimmed_key_in_cover":exact_at(cover,trial,(0,0,0),destination,f"phase-belt-swept-{label}-key"),
          "moving_key_relative_to_belt":"common rigid translation: use the seated relative pose",
          "method":"conservative full-stroke all-phase solid; intersected material is a guarded cut budget"}
        write(receipts/"HandL-lower-retention.json",row)
    row["qualified_support_capture"] = False
    write(receipts/"HandL-lower-retention.json",row)
    return ground, old, trial


def run(shapes, after, native, geometry, receipts):
    trials, parked = make_trials(shapes,after,native,geometry)
    trials["split_screw_nominal_seat_release"] = screw_gate(after,native,geometry)
    write(receipts/"HandL-precursor-trials.json",trials)
    ground, old, trimmed = support(shapes,geometry,receipts)
    # Reproduce only the first obstructed station as a matched control, then
    # change the prerequisite state with actual posed solids rather than deletion.
    delta = ((0,-.25,0),)
    meters = native["home"]
    movers = {n:shapes[n] for n in PACKET if n != KEY}
    controls = stations("packet-source",movers|{KEY:old},shapes|{FRAME:ground},delta,geometry,meters)[0]
    conditional = stations("packet-trimmed-counterfactual",movers|{KEY:trimmed},parked|{FRAME:ground},
                           delta,geometry,meters)[0]
    retained_position = stations("packet-post-operator",movers|{KEY:trimmed},after|{FRAME:ground},
                                 delta,geometry,meters)[0]
    # These matched positives reject forward and inverse regardless of
    # whether the upstream conditional stages ultimately become feasible.
    expected = {(BELT,FRAME):4.3069902168,(KEY,FRAME):1.8095026213,(JOURNAL,FRAME):1.7282046811,
                 (BELT,PULLEY):3.9214986545,(BELT,UPPER):1.5532144195,
                 (SEAT,CAP_SCREWS[0]):1.5063936774,(SEAT,CAP_SCREWS[1]):1.5063936774}
    matches = {}
    for (name,peer),goal in expected.items():
        pair = f"{name} | {peer}"
        r = controls["pairs"][pair]
        assert abs(r["overlap_mm3"]-goal)<.003,(pair,r,goal)
        matches[pair] = {"sealed_mm3":goal,"replayed_mm3":r["overlap_mm3"],"absolute_error_mm3":abs(r["overlap_mm3"]-goal)}
    write(receipts/"HandL-order-controls.json",{"source_matched_prior_stops":matches,"source_station":controls,
         "shafts_parked_cap_retained_trimmed_key_station":retained_position,
         "counterfactual_8_mm_screw_park_with_retained_solids":conditional,
         "released_peers_deleted":False,"qualified_complete_release":False})
