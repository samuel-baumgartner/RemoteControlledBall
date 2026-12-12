"""Recover the retained left operator motions in the staged native datum."""
from math import dist

from exact_geometry import (EPS, GUARD, KERNEL_ERRORS, Part, V, box, check_boolean,
                            clipped, common, extent, failure, measure, moved, offset,
                            read, save, travel, volume)
from scope import (BELT, CAP, CLAMP, CONTROLS, CORE, FRAME, KEY, LOCK, PITCH, SCREW,
                   INVENTORY, extent as native_extent, gap, swept)


def cylinder(radius, lo, hi, axis=0):
    direction = tuple(1. if i == axis else 0. for i in range(3))
    return Part.makeCylinder(radius, hi-lo, V(*offset(direction,lo)), V(*direction))


def exact_at(body, peer, delta, destination, label):
    try:
        posed = moved(body,delta)
        if gap(extent(posed),extent(peer)) > .001:
            return measure(posed,peer)
        peer = clipped(peer,extent(posed))
        if not peer.Solids:
            return {"status":"empty local peer", "gap_lower_mm":.10}
        return measure(posed,peer,destination/f"{label}.brep")
    except KERNEL_ERRORS as exc:
        return failure(exc)


def source_cover(cover, fixed, native, destination, label, exclude=()):
    """Test every screened peer against an independently constructed swept cover."""
    limit = extent(cover)
    rows = {}
    names = set(native) | set(fixed)
    for n in sorted(names - set(exclude)):
        bounds = extent(fixed[n]) if n in fixed else native_extent(native[n])
        if (floor := gap(limit,bounds)) > .001:
            continue
        if n not in fixed:
            rows[n] = {"status":"unresolved", "reason":"unqualified transfer inside cover"}
            continue
        rows[n] = exact_at(cover,fixed[n],(0,0,0),destination,f"{label}-{n}")
    return rows


def status_checks(rows):
    return [n for n,r in rows.items() if r["status"] in ("positive","blocked","unresolved")]


def moved_lock(lock):
    # Same handed motion as the v95 opened_hand_lock; reflection in X flips
    # the rotation sign about +Y while retaining axial advance.
    released = lock.copy()
    released.rotate(V(-62.34,0,0),V(0,1,0),-547.2)
    released.translate(V(0,.38,0))
    return released


def build_cover_data(native, destination, name, peers, profiles, stroke):
    """Each axial band is contained, then extended exactly by the whole stroke."""
    rows = []
    for i, (r,lo,hi) in enumerate(profiles):
        cover = cylinder(r,lo+stroke,hi)
        rows.append({"cover_bounds_mm":extent(cover),
                     "peers":source_cover(cover,peers,native,destination,f"{name}-cover-{i}",(name,))})
    return rows


def retained_operator(shapes, native, destination):
    pitch, core = shapes[PITCH], shapes[CORE]
    clamp, key, lock, screw = (shapes[n] for n in (CLAMP,KEY,LOCK,SCREW))
    release = {n:d for _,_,_,n,d in CONTROLS}
    catalog = read(INVENTORY)["staged"] | native["home"]
    catalog.pop("NominalShellEnvelope",None)
    meters = catalog.copy()
    # Neutral positive controls make the purpose of the retained screw and lock explicit.
    locked = {
        "key pull with screw seated":exact_at(key,screw,offset(release[KEY],.14/52),destination,"key-locked-control"),
        "core pull with lock seated":exact_at(core,lock,(-.20,0,0),destination,"core-locked-control"),
        "Pitch shaft pull with clamp seated":exact_at(pitch,clamp,(-.25,0,0),destination,"pitch-clamped-control"),
    }
    rows = {"neutral_retention_controls":locked, "sequence":[],
            "scope":"Operators checked with the belt indexed, all bound current peers retained at their named stage and inverse in reverse order.",
            "prior_operator_authority":"v95 left_Pitch_and_Hand and v87 left coupling service"}
    current = shapes.copy()
    motion = {n:row["delta_mm"] for row in native["arm_park"]["moved_membership"].values()
              for n in row["members"]}
    for name in current.keys() & motion.keys():
        current[name] = moved(current[name],motion[name])
    for name in motion.keys() & meters.keys():
        row = meters[name]
        meters[name] = row | {"bbox":{k:tuple(x+y for x,y in zip(v,motion[name],strict=True))
                                     for k,v in row["bbox"].items()}}
    rows["arm_park"] = {
        "source_native_forward_and_inverse":native["arm_park"]["inverse_exact"],
        "scope":"Archive-represented supported v81 arm park carried as actual relocated solids and exact bounds.",
        "missing_park_motion_source_ids":sorted(set(motion) - read(INVENTORY)["staged"].keys()),
        "shaft_trial_with_arm_seated": {
            "Pitch vs. left root steel shaft at -X1":exact_at(
                pitch,shapes["InstalledPiece159"],(-1,0,0),destination,"pitch-seated-arm-root-stop"),
            "Hand vs. left root steel shaft at -X13":exact_at(
                core,shapes["InstalledPiece159"],(-13,0,0),destination,"core-seated-arm-root-stop"),
            "Pitch vs. left root rear coupler at -X1":exact_at(
                pitch,shapes["InstalledPiece186"],(-1,0,0),destination,"pitch-seated-arm-coupler-stop"),
        },
    }
    # The screw retains nominal thread engagement. The native parameter moves
    # its stock proxy axially; v87 supplies the thread/operator prerequisite.
    for label, name in (("shoulder screw",SCREW),("shoulder key",KEY),("Pitch clamp",CLAMP)):
        print("Checking",label,flush=True)
        region = swept(extent(current[name]),release[name])
        names = sorted(n for n in meters if n != name and gap(
            region,extent(current[n]) if n in current else native_extent(meters[n])) <= GUARD)
        checks = {}
        for n in names:
            if n not in current:
                checks[n] = {"status":"unresolved","reason":"near peer transfer unavailable"}
                continue
            checks[n] = travel(current[name],current[n],release[name],destination,
                               f"{label}-{n}",minimum_cell=.0008,max_cells=192,guard=.0002)
        rows["sequence"].append({"label":label,"stroke_mm":release[name],
                                 "status":"evidence" if status_checks(checks) else "clear",
                                 "peers":checks,"open_peers":status_checks(checks)})
        current[name] = moved(current[name],release[name])

    v95_cover = [(2.001,-103.0001,-58.2999),(1.901,-115.0001,-102.9999),(3.56,-119.0001,-114.9999)]
    pitch_seed = [cylinder(*profile) for profile in v95_cover]
    pitch_missing = volume(check_boolean(pitch.cut(pitch_seed), "Pitch containment subtraction"))
    assert pitch_missing < 2e-6, pitch_missing
    p = build_cover_data(meters,destination,PITCH,current,v95_cover,-170)
    rows["sequence"].append({"label":"Pitch shaft withdrawal","stroke_mm":release[PITCH],
                             "same_pose_set_reverse":True,"source_stock_outside_cover_mm3":pitch_missing,
                             "covers":p,"open_pairs":[[i,n] for i,r in enumerate(p) for n in status_checks(r["peers"])]})
    current[PITCH] = moved(pitch,release[PITCH])
    # Pitch is transferred laterally between the shell and arm parks. Both
    # shafts stay present when the Hand core path is checked.
    escort = (0,-24.,0)
    space = swept(extent(current[PITCH]),escort)
    fixed = {n:gap(space,extent(current[n]) if n in current else native_extent(row))
             for n,row in meters.items() if n != PITCH}
    near = {n:v for n,v in fixed.items() if v <= GUARD}
    rows["Pitch_lateral_escort_between_parks"] = {
        "translation_mm":escort,"complete_swept_box_mm":space,
        "inventory_peers":len(fixed),"conservative_clearance_mm":min(fixed.values()),
        "near_or_unresolved_peers":near,"inverse_same_pose_set":True}
    if not near:
        current[PITCH] = moved(current[PITCH],escort)
    ball_axis = V(-.130526192220052, .991444861373810, 0)
    front = V(-59.55,2.695,3.20)
    entry = front + ((3.04-front.y)/ball_axis.y)*ball_axis
    pitch_tool = Part.makeCylinder(.637,(front+69*ball_axis-entry).Length,entry,ball_axis)
    hand_tool = Part.makeCylinder(.401,59.7,V(-62.34,4.4,0),V(0,1,0))
    rows["v95_tool_shape_covers"] = {
        "Pitch tilted driver at clamp feed, from Y3.04":source_cover(
            pitch_tool,shapes,meters,destination,"pitch-tool",(CLAMP,)),
        "Hand blade insertion after Pitch withdrawal":source_cover(
            hand_tool,current,meters,destination,"core-tool",(LOCK,)),
    }
    current[LOCK] = moved_lock(lock)
    restored_lock = moved(current[LOCK],(0,-.38,0))
    restored_lock.rotate(V(-62.34,0,0),V(0,1,0),547.2)
    inverse_centroid_error = dist(tuple(restored_lock.Solids[0].CenterOfMass), tuple(lock.Solids[0].CenterOfMass))
    assert inverse_centroid_error < 2e-7 and abs(volume(restored_lock)-volume(lock)) < 2e-7
    rows["core_lock"] = {"retained_open_pose":save(current[LOCK],destination/"core-lock-retained-open.brep"),
        "thread_turn_deg_about_positive_Y":-547.2,"advance_mm":.38,
        "inverse_centroid_error_mm":inverse_centroid_error,
        "source_seated_overlap":exact_at(core,lock,(0,0,0),destination,"core-lock-seated")}
    rows["core_lock"]["opened_at_locked_control_pose"] = exact_at(
        core,current[LOCK],(-.20,0,0),destination,"core-unlocked-control")
    rows["core_lock"]["axial_reinsert_at_seat"] = exact_at(
        core,current[LOCK],(0,0,0),destination,"core-unlocked-seat")
    # The v95 short D tang cover and its distal continuation are separate.
    joint = box((-63.5,-3,-3),(-61.18,3,3))
    tang = common(core,joint)
    body = check_boolean(core.cut(joint),"Hand tang extraction")
    hand_profiles = [(2.85001,-101,-63.5),(3.60001,-104,-101),(5.80001,-108,-104)]
    hand_seed = [cylinder(*profile) for profile in hand_profiles]
    initial_tang_cover = common(cylinder(2.85,-63.50,-61.18),
                               box((-63.50,-3,-2.53),(-61.18,3,2.53)))
    core_outside = {
        "body_mm3":volume(check_boolean(body.cut(hand_seed),"Hand body containment subtraction")),
        "initial_D_tang_mm3":volume(check_boolean(tang.cut(initial_tang_cover),"Hand D tang containment subtraction")),
        "round_continuation_mm3":volume(check_boolean(tang.cut(cylinder(2.85001,-63.50,-61.18)),
                                                       "Hand round tang containment subtraction")),
    }
    assert max(core_outside.values()) < 2e-6, core_outside
    h = build_cover_data(meters,destination,CORE,current,hand_profiles,-165)
    for label,cover in (("D-tang",initial_tang_cover),("tang-distal",cylinder(2.85001,-228.50,-63.50))):
        h.append({"cover_bounds_mm":extent(cover),"label":label,
                  "peers":source_cover(cover,current,meters,destination,f"core-{label}",(CORE,))})
    rows["sequence"].append({"label":"Hand core withdrawal with retained lock opened",
          "stroke_mm":release[CORE],"same_pose_set_reverse":True,"source_stock_outside_cover_mm3":core_outside,
          "covers":h,"open_pairs":[[i,n] for i,r in enumerate(h) for n in status_checks(r["peers"])]})
    current[CORE] = moved(core,release[CORE])
    rows["source_outer_shell_clear_at_park"] = {n:extent(current[n])[1][0] < extent(shapes["InstalledPiece291"])[0][0]
                                                for n in (PITCH,CORE)}
    return rows, current
