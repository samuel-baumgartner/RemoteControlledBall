"""Reduce installed clashes to physical joint coordinates and query the exact solids."""
from collections import Counter, deque
from functools import lru_cache
from itertools import product
from math import radians, sin
import sys

from native_scope import FIT, MODEL
from current import CONTROLS, WORK, digest, law, mode_doc, read, reduced, write
from geometry_check import Part, V, bounds, common, scalar_box, shape, volume

TAG = "arm-neutral"
KEYS = ("shoulder", "pitch", "fold")
GUARD = .012
POS = 2e-6


def controls(side, q):
    """Inverse of the saved Side, Pitch and Hand drivetrain laws."""
    shoulder, pitch, fold = q
    side_input = 7*shoulder
    return {f"Side{side}Input":side_input,
            f"Pitch{side}Input":(6*side_input/47-pitch)*611/498,
            f"Hand{side}Input":shoulder+7*fold/10}


def ang(coeff, settings):
    return sum(float(c)*settings.get(n,0) for n,c in zip(CONTROLS,coeff,strict=True))


def physical(side, setting):
    s,p,h = [setting.get(f"{n}{side}Input",0) for n in ("Side","Pitch","Hand")]
    return s/7, 6*s/47-498*p/611, (10/7)*(h-s/7)


def wrap(angle):
    return (angle+180)%360-180


def unit(index):
    return tuple(float(j == index) for j in range(3))


def factors(side, rows):
    return [(fid, pivot, axis, tuple(round(ang(c,controls(side,unit(i))),13) for i in range(3)))
            for fid,pivot,axis,c in rows]


def apply(obj, rows, q):
    out = obj.copy()
    for _,pivot,axis,c in rows:
        deg = wrap(sum(x*y for x,y in zip(c,q,strict=True)))
        if abs(deg)>1e-11:
            out.rotate(V(*pivot), V(*axis), deg)
    return out


def radial_bound(obj, pivot, axis):
    axis = V(*axis)
    return max(axis.cross(V(*xyz)-V(*pivot)).Length for xyz in product(*zip(*bounds(obj))))


def displacement(obj, rows, q, half):
    """An upper bound on point displacement from the midpoint of a joint cell."""
    # Innermost factors telescope first. Use the midpoint shape at each
    # intervening axis, plus the bound on its accumulated displacement.
    out = obj.copy()
    drift = 0.
    for fid,pivot,axis,c in rows:
        half_span = sum(abs(v)*x for v,x in zip(c,half,strict=True))
        drift = drift + 2*radial_bound(out,pivot,axis)*sin(radians(min(180,half_span))/2)
        out = apply(out, [(fid,pivot,axis,c)],q)
    return drift


def exact(first, second, margin):
    """Solid common and clearance using an exact crop wide enough for the requested bound."""
    ba,bb = bounds(first), bounds(second)
    lo = [max(x,y) for x,y in zip(ba[0],bb[0],strict=True)]
    hi = [min(x,y) for x,y in zip(ba[1],bb[1],strict=True)]
    gap = max(l-h for l,h in zip(lo,hi,strict=True))
    if gap > margin:
        return {"distance_floor_mm":gap,"method":"AABB axial separation"}, None, None
    crop = scalar_box(lo,hi,margin)
    def clipped(obj, b):
        if any(x<l-margin or y>h+margin for x,y,l,h in zip(*b,lo,hi,strict=True)):
            return common(obj,crop)
        return obj
    aa,bb = clipped(first,ba),clipped(second,bb)
    if not aa.Solids or not bb.Solids:
        return {"distance_floor_mm":margin,"method":"empty exact crop"},None,None
    inter = common(aa,bb)
    mm3 = volume(inter)
    if mm3>POS:
        return {"overlap_mm3":mm3,"bounds_mm":bounds(inter),"solid_count":len(inter.Solids)},inter,None
    if mm3>2e-8:
        return {"subthreshold_overlap_mm3":mm3},None,None
    return {"distance_floor_mm":min(margin,aa.distToShape(bb)[0]),"method":"exact crop distance"},None,None


def inscribed_radius(inter):
    """Return a demonstrated ball radius in one connected common solid."""
    if inter is None:
        return 0.
    for solid in sorted(inter.Solids,key=lambda s:-s.Volume):
        cm = solid.CenterOfMass
        bbox = solid.BoundBox
        candidates = [cm,bbox.Center]
        for xyz in product((.25,.5,.75),repeat=3):
            candidates.append(V(*(lo+r*(hi-lo) for lo,hi,r in zip(
                (bbox.XMin,bbox.YMin,bbox.ZMin),(bbox.XMax,bbox.YMax,bbox.ZMax),xyz))))
        for p in candidates:
            if solid.isInside(p,1e-7,False):
                depth = min(shell.distToShape(Part.Vertex(p))[0] for shell in solid.Shells)
                if depth > GUARD:
                    return depth
    return 0.


class Case:
    def __init__(self,key):
        self.key = key
        plan = read(FIT/"receipts/positive-poses-plan.json")[key]
        self.names = plan["pair"]
        self.old_input = plan["controls_deg"]
        self.side = next(n[4] for n in self.old_input if n.startswith("Side"))
        archived_laws,_,_ = law(mode_doc())
        original = [archived_laws.get(n,()) for n in self.names]
        self.full = [factors(self.side,r) for r in original]
        self.moves = [factors(self.side,r) for r in reduced(*original)]
        # The rotor and its shoulder descend from a common X rotation, but
        # they are encoded by different affine features in the saved model.
        self.relative_root_rotor = (
            all(len(r)==1 and r[0][1:3]==((0.,0.,0.),(1.,0.,0.)) for r in self.moves)
            and self.moves[0][0][3] != self.moves[1][0][3])
        if self.relative_root_rotor:
            self.moves = [[(fid,o,a,(0.,c[1],0.))] if c[1] else []
                          for [(fid,o,a,c)] in self.moves]
        self.active = [any(c[i] for r in self.moves for _,_,_,c in r) for i in range(3)]
        self.obj = [shape(TAG,n) for n in self.names]
        raw = physical(self.side,self.old_input)
        short = [wrap(v) if active else 0. for v,active in zip(raw,self.active,strict=True)]
        if self.relative_root_rotor:
            short[1] = wrap((-47/42)*raw[1])/(-47/42)
        self.raw = raw
        self.short = tuple(short)
        self.native = read(FIT/f"receipts/witness-native-{key.replace(':','-')}.json")
        assert self.native["qualified"] and self.native["native_exact_neutral_return"]
        assert self.native["controls_deg"] == self.old_input

    @lru_cache(maxsize=350)
    def at(self,q,margin=.065):
        moved = [apply(obj,rows,q) for obj,rows in zip(self.obj,self.moves,strict=True)]
        try:
            return exact(*moved, margin)
        except (AssertionError, Part.OCCError, RuntimeError):
            try:
                return exact(*moved, margin+.003)
            except (AssertionError, Part.OCCError, RuntimeError):
                return {"open_exact_kernel": "invalid exact crop or common on both pads"}, None, None

    def drift(self,q,half):
        return sum(displacement(obj,rows,q,half) for obj,rows in zip(self.obj,self.moves,strict=True))

    def archive(self):
        proof = read(FIT/"receipts"/self.native["proof"])
        row = next(r for r in proof["results"] if r["pair_id"] == self.key)
        actual,_,_ = self.at(self.short)
        old = row["witness"]["overlap_mm3"]
        assert abs(actual["overlap_mm3"]-old) < max(1e-5,old*2e-6), (self.key,self.short,old,actual)
        return {"archived_motor_commands_deg":self.old_input,"archived_joint_deg":self.raw,
                "normalized_joint_deg":self.short,
                "equivalent_short_motor_commands_deg":controls(self.side,self.short),
                "archived_overlap_mm3":old,"normalized_exact_witness":actual,
                "pair_relative_features":self.moves,"full_native_laws_in_joint_coordinates":self.full}


def describe_candidates(case):
    """Try source working travel, pure-axis departures and short witness paths."""
    short = case.short
    candidates = {("normalized_archived_path",short)}
    for i,is_active in enumerate(case.active):
        if is_active:
            candidates.update((f"{KEYS[i]}_axis",tuple(a*v for a in unit(i))) for v in
                              ({0:(90,-90,180,-180),1:(50,-90,180,-180),2:(35,-35,180,-180)}[i]))
    active = sum(case.active)
    # Historical geometry ranges. Shoulder stations are signed samples only.
    grid = [(0.,-30.,30.,-60.,60.,-90.,90.,-120.,120.,-150.,150.,180.),(0.,10.,25.,40.,50.),(0.,-17.5,17.5,-35.,35.)]
    if case.active[0]:
        grid[1] = (0.,25.,50.)
        grid[2] = (0.,-35.,35.)
    historical = list(product(*(g if a else (0.,) for g,a in zip(grid,case.active,strict=True))))
    historical.sort(key=lambda q: (max(map(abs,q)),sum(abs(v) for v in q),q))
    historical_positive = []
    for q in historical:
        row,_,_ = case.at(q)
        if "overlap_mm3" in row:
            historical_positive.append((q,row))
    for q,_ in historical_positive[:3]:
        if any(q):
            candidates.add(("historical_travel_positive",q))
    if active > 1:
        # Outside the historical working travel use several mixed rays and
        # retain the shortest observed nonzero contact independently per case.
        for gain in (.25,.5,.75):
            for axis in range(3):
                if case.active[axis]:
                    q = tuple(a*(gain if i!=axis else 1.) for i,a in enumerate(short))
                    candidates.add(("mixed_witness_perturbation",q))
    return sorted(candidates),historical,historical_positive


def sample(case):
    arc = case.archive()
    candidates, historical, hits = describe_candidates(case)
    results = []
    for kind,target in candidates:
        stops = []
        for i in range(1,25):
            t = i/24
            q = tuple(x*t for x in target)
            row,_,_ = case.at(q)
            if "overlap_mm3" in row:
                stops.append((t,q,row))
                break
        if stops:
            t,q,row = stops[0]
            results.append({"kind":kind,"target_joint_deg":target, "sample_t":t,"joint_deg":q,**row})
    results.sort(key=lambda r: (max(map(abs,r["joint_deg"])),sum(map(abs,r["joint_deg"]))))
    assert results
    neutral,_,_ = case.at((0.,0.,0.))
    return {"pair_id":case.key,"pair":case.names,"side":case.side,
            "neutral":neutral, "archived":arc,
            "historical_travel_joint_samples_deg":historical,
            "historical_travel_positive_samples":hits,
            "historical_travel": {"pitch_deg":[0,50],"fold_deg":[-35,35],
                "shoulder_angles_tested_deg":[-150,-120,-90,-60,-30,0,30,60,90,120,150,180] if case.active[0] else []},
            "ray_first_positive_samples":results}


def segment(case,target,upper,levels=11,max_queries=110):
    """Cover an approach ray with guarded clear, overlap, or explicit open cells."""
    leaves = []
    queries = 0
    todo = deque([(0.,upper,0)])
    while todo:
        a,b,level = todo.popleft()
        t = (a+b)/2
        q = tuple(x*t for x in target)
        half = tuple(abs(x)*(b-a)/2 for x in target)
        if queries >= max_queries:
            leaves.append([a,b,"open_budget",None])
            continue
        drift = case.drift(q,half)
        row,inter,_ = case.at(q,round(max(.065,drift+GUARD+.001),9))
        queries += 1
        clearance = row.get("distance_floor_mm",0)
        if clearance > drift+GUARD:
            leaves.append([a,b,"guarded_clear",clearance-drift-GUARD])
            continue
        r = inscribed_radius(inter)
        if r > drift+GUARD:
            leaves.append([a,b,"positive_interval",r-drift-GUARD])
            continue
        if level == levels:
            leaves.append([a,b,"open_resolution",row])
            continue
        todo.extend(((a,t,level+1),(t,b,level+1)))
    leaves.sort(key=lambda r:r[0])
    assert all(l[1] == r[0] for l,r in zip(leaves,leaves[1:]))
    lead = next((r[0] for r in leaves if r[2]!="guarded_clear"),upper)
    unsafe = next((r[:2] for r in leaves if r[2]=="positive_interval"),None)
    return {"target_joint_deg":target, "tested_t":[0.,upper],"certified_clear_prefix_t":[0.,lead],
            "first_positive_interval_t":unsafe,"leaf_counts":dict(Counter(r[2] for r in leaves)),
            "cells":leaves,"kernel_queries":queries}


def unsafe_window(case, pose, direction):
    """Prove overlap in a two-way local window on a linked command path."""
    exact_hit,solid,_ = case.at(tuple(pose))
    if solid is None:
        return {"joint_deg":pose,"exact":exact_hit,"qualified":False}
    radius = inscribed_radius(solid)
    high = .02
    low = 0.
    for _ in range(20):
        scale = (high+low)/2
        drift = case.drift(pose,tuple(abs(x)*scale for x in direction))
        if drift+GUARD < radius:
            low = scale
        else:
            high = scale
    if low == 0.:
        return {"joint_deg":pose,"exact":exact_hit,"ball_radius_mm":radius,"qualified":False}
    return {"joint_deg":pose,"exact":exact_hit,"ball_radius_mm":radius,"qualified":True,
            "relative_linked_parameter_interval":[-low,low],
            "joint_endpoints_deg":[[a+b*s for a,b in zip(pose,direction,strict=True)] for s in (-low,low)],
            "joint_direction_per_parameter_deg":direction}


def finish(case,data):
    best = data["ray_first_positive_samples"][0]
    trial = [best]
    nominal = next((r for r in data["ray_first_positive_samples"] if r["kind"]=="historical_travel_positive"),None)
    if nominal and nominal != best:
        trial.append(nominal)
    data["approach_certificates"] = []
    data["archived_witness_unsafe_window"] = unsafe_window(case,case.short,case.short)
    for aim in trial:
        target = tuple(aim["target_joint_deg"])
        # Refine the first observed transition. Only the interval procedure
        # below proves that earlier portions clear.
        lo,hi = max(0.,aim["sample_t"]-1/24),aim["sample_t"]
        for _ in range(10):
            m = (lo+hi)/2
            row,_,_ = case.at(tuple(x*m for x in target))
            if "overlap_mm3" in row:
                hi=m
            else:
                lo=m
        q = tuple(x*hi for x in target)
        row,_,_ = case.at(q)
        upper = min(1.,aim["sample_t"]+1/24)
        cert = segment(case,target,upper)
        cert.update({"path_kind":aim["kind"],"threshold_bracket_t":[lo,hi],
                     "positive_joint_deg":q,"positive_exact":row,
                     "native_readback_target_joint_deg":aim["joint_deg"]})
        data["approach_certificates"].append(cert)
    return data


def main(stage,key):
    case = Case(key)
    result_file = WORK/f"motion-{key.replace(':','-')}.json"
    if stage == "sample":
        result = sample(case)
    elif stage == "finish":
        result = finish(case,read(result_file))
    else:
        raise ValueError(stage)
    write(result_file,{"archive_sha256":digest(MODEL),**result})
    print(key,stage, result["neutral"], result["ray_first_positive_samples"][0], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
