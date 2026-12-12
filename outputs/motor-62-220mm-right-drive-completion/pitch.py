"""Generated right Pitch tooth profiles and an independently grounded split relay."""
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt
from pathlib import Path
import sys

import numpy as np
from shapely.affinity import rotate as planar_rotate, translate
from shapely.geometry import Polygon

from checkpoint import App, OUT, Part, PRIOR, V, X, Y, Z, bounds, box, cyl, fuses, hits, moved, read, read_stock, receipt, rotate, save, seal_keepout, select, single, stage_shape, sweep
from main import BENCH_PEERS, MAIN_PARTS
from routes import minus_y_round_cover

sys.path.append(str(OUT / "motor-62-220mm-left-pitch-repack"))
from involute import profile

Q = V(0.,-40.87,0.)
Q0 = V(0.,-37.336603,16.623327)
M = V(0.,-62.2,33.)
M1 = (M-Q).Length/30.
ALPHA = atan2(Q.z-M.z,Q.y-M.y)
PITCH_DRIVE = ("PitchRPart", *[f"PitchRPart{i:03}" for i in range(1,24)])


def disk(lo, hi, radius, center=Q):
    return cyl(lo,hi,radius,center.y,center.z)


def section(shape, q, x):
    loops = sorted(shape.slice(X,x),key=lambda w:w.Length,reverse=True)
    assert len(loops)==2, len(loops)
    wire, bore = loops
    points = wire.discretize(Deflection=.00025)
    poly = Polygon([(p.y-q.y,p.z-q.z) for p in points])
    assert poly.is_valid, "native section outline"
    deviation = max(edge.Length for edge in wire.Edges)
    return poly,bore,len(wire.Edges),deviation


def pair_proof(a, b, counts, distance, angle, samples=125, rotate_b=0., margin=.00055):
    teeth_a,teeth_b = counts
    ar = max(hypot(*p) for p in a.exterior.coords)
    br = max(hypot(*p) for p in b.exterior.coords)
    dy,dz = cos(angle),sin(angle)
    period = 2*pi/teeth_a
    interpolation = .5*(ar+br*teeth_a/teeth_b)*period/(samples-1) + margin
    result = {}
    for error in (-.025,0.,.025):
        least,worst = float("inf"),0.
        for phase in np.linspace(0.,period,samples):
            aa = planar_rotate(a,phase,(0.,0.),use_radians=True)
            bb = planar_rotate(b,rotate_b-phase*teeth_a/teeth_b,(0.,0.),use_radians=True)
            bb = translate(bb,(distance+error)*dy,(distance+error)*dz)
            gap = aa.distance(bb)
            least = min(least,gap)
            if not gap:
                worst = max(worst,aa.intersection(bb).area)
        result[str(error)] = {
            "sampled_minimum_gap_mm":round(least,7),
            "maximum_sampled_common_mm2":round(worst,7),
            "continuous_lower_gap_mm":round(least-interpolation,7),
        }
    return {"signed_phase_law":f"-{teeth_a}/{teeth_b}","samples_per_tooth_period":samples,
            "half_step_motion_and_section_error_mm":round(interpolation,7),
            "spacing_tolerance_rows":result}


def native_index(stock):
    out,_,n1,e1 = section(stock["PitchRPart012"],V(),49.777)
    relay,_,n2,e2 = section(stock["PitchRPart011"],Q0,49.777)
    # Search one native tooth pitch with the output held at its source index.
    # Configurations are measured with exact polygonal slice data.
    step = 2*pi/83
    angles = np.linspace(0.,step,121)
    scored = []
    for theta in angles:
        candidate = translate(planar_rotate(relay,theta,(0.,0.),use_radians=True),Q.y,Q.z)
        gap = out.distance(candidate)
        penalty = candidate.intersection(out).area if not gap else 0.
        scored.append((gap-penalty,theta))
    _,theta = max(scored)
    relay = planar_rotate(relay,theta,(0.,0.),use_radians=True)
    evidence = pair_proof(relay,out,(83,39),40.87,0.,147)
    evidence["neutral_native_83T_clock_delta_deg"] = degrees(theta)
    evidence["native_section_edges_and_longest_segments"] = [[n2,e2],[n1,e1]]
    # With both gear axes on the Y line, moving the relay directly outward
    # preserves the line and requires no compensating index angle.
    departure = []
    for d in np.linspace(0.,1.80,181):
        moved_outline = translate(relay,Q.y-d,0.)
        gap = moved_outline.distance(out)
        departure.append([round(d,5),round(gap,7),
                          round(moved_outline.intersection(out).area,7) if not gap else 0.])
    return theta,evidence | {"minus_Y_first_1p80_mm_samples":departure,
                             "outward_gap_lower_bound_mm":round(min(r[1] for r in departure)-.00555,7),
                             "tip_circle_separation_at_1p80_mm":
                                 42.67-max(hypot(*p) for p in relay.exterior.coords)-
                                 max(hypot(*p) for p in out.exterior.coords)}


def d_key(lo, hi, radius, flat):
    shape = disk(lo,hi,radius)
    return shape.cut(box(lo-.01,hi+.01,Q.y-radius-.02,Q.y-flat,Q.z-radius-.02,Q.z+radius+.02))


def gear(stock, name, ctr, src, count, lo, hi, clock, bore_shift=0.):
    _,bore,_,_ = section(stock[name],src,(lo+hi)/2.)
    bore = moved(bore,(lo-(lo+hi)/2.)*X+ctr-src)
    if bore_shift:
        bore = rotate(bore,ctr,bore_shift)
    outline = Polygon(profile(count,M1)[0])
    outline = planar_rotate(outline,clock,(0.,0.),use_radians=True)
    # Source involute sections use about 70 straight edges per tooth. The
    # 3D solid uses the same outline with an exact cylindrical/D bore wire.
    points = [V(lo,ctr.y+y,ctr.z+z) for y,z in outline.exterior.coords]
    rim = Part.makePolygon(points)
    solid = single(Part.Face([rim,bore]).extrude((hi-lo)*X),name)
    return solid,outline


def journal(stock, theta):
    phase = degrees(theta)
    shaft = moved(rotate(stock["PitchRPart018"],Q0,phase),Q-Q0)
    # Mirror the v109 reduced D end and removable Ø4.98 running journal.
    # Keep the entire native 83T D land on the uninterrupted main shaft.
    phase_axis = rotate(d_key(44.83,48.74,1.75,1.32),Q,phase)
    cut = 48.68
    spindle = single(shaft.cut(disk(44.,cut,3.2)).fuse(phase_axis).cut(
        disk(44.80,47.43,.625)).removeSplitter(),"Pitch relay shaft")
    blank = fuses([disk(45.08,cut,2.49),disk(44.62,45.10,3.23)])
    pocket = rotate(d_key(44.82,cut+.012,1.765,1.335),Q,phase)
    end = single(blank.cut([pocket,disk(44.61,44.86,.84),
                            disk(44.60,44.715,1.45)]).removeSplitter(),"Pitch keyed sleeve")
    from hand import hex_x
    retainer = single(fuses([disk(44.70,47.42,.625),disk(44.30,44.72,1.40)]).cut(
        hex_x(Q,44.29,44.57,.90)).removeSplitter(),"Pitch M1.6 hex retainer")
    return spindle,end,retainer


def carrier(frame):
    base = fuses([box(44.98,48.58,-42.0,-35.85,-34.2,-3.2),
                  box(54.48,57.55,-42.0,-35.85,-34.2,-3.2),
                  box(44.98,57.55,-43.8,7.1,-35.75,-30.65)])
    # Split Y-side receiver caps release the relay with both bronze bushes
    # supported on a travelling two-fork bench arbor.
    rings = [disk(lo,hi,5.05) for lo,hi in ((45.15,48.50),(54.55,57.45))]
    beds = [s.common(box(44.,58.,Q.y,-31.,-9.,9.)) for s in rings]
    reliefs = [disk(lo-.01,hi+.01,4.035) for lo,hi in ((45.15,48.50),(54.55,57.45))]
    base = single(base.fuse(beds).cut(reliefs).removeSplitter(),"Pitch straddle support")
    caps = {f"PitchRelayCap{i}":single(s.common(box(44.,58.,-50.,Q.y,-9.,9.)).cut(c),
                                     "Pitch relay cap")
            for i,(s,c) in enumerate(zip(rings,reliefs,strict=True),1)}
    ground = single(frame.fuse(base).removeSplitter(),"grounded straddle support")
    return ground,base,caps


def main(output):
    names = set(BENCH_PEERS + MAIN_PARTS + PITCH_DRIVE) | {
        "CNCShield1Stock","CNCShield1OpenTray","InstalledV79V78BatterySaddle",
        "SideRStator","SideRRotor","InstalledPiece226","PitchRPart024"}
    doc, stock = read_stock(names)
    App.closeDocument(doc.Name)
    ground = stage_shape("RightBackboneOpenMain")
    bed,cap = (read(PRIOR / (n+".brep")) for n in ("OutputBed","OutputCap"))
    print("Measuring native 83T and 39T profiles",flush=True)
    theta, second = native_index(stock)
    # Aim a first-stage input tooth at the relay and center a relay gap on
    # the opposing radial line. Clock only the key bore with the known shaft.
    print("Generating Pitch 18T and 42T at the measured motor center",flush=True)
    a, ap = gear(stock,"PitchRPart009",M,M,18,51.05,54.3,ALPHA)
    b, bp = gear(stock,"PitchRPart010",Q,Q0,42,51.05,54.3,ALPHA+pi-pi/42,degrees(theta))
    first = pair_proof(ap,bp,(18,42),(M-Q).Length,ALPHA,145,margin=.00002)
    c = moved(rotate(stock["PitchRPart011"],Q0,degrees(theta)),Q-Q0)
    shaft,sleeve,screw = journal(stock,theta)
    train = {"PitchRGenerated18T":a,"PitchRGenerated42T":b,"PitchRIndexed83T":c,
             "PitchRRelayShaft":shaft,"PitchRRelayIndexJournal":sleeve,"PitchRJournalM1p6Screw":screw}
    bushes = {n:moved(stock[n],Q-Q0) for n in ("PitchRPart016","PitchRPart017")}
    frame,root,caps = carrier(ground)
    fixed = select(stock,BENCH_PEERS + ("MainDrawer","MainPinion","CNCShield1Stock",
                          "CNCShield1OpenTray","InstalledV79V78BatterySaddle",
                          "SideRStator","SideRRotor","InstalledPiece226")) | {
                          "output bed":bed,"output cap":cap,"backbone":ground}
    data = {
        "18_42_centers_mm":(M-Q).Length,
        "18_42_generated_module_mm":M1,
        "83_39_centers_mm":Q.Length,
        "18_42_toothed_pair":first,
        "83_39_native_toothed_pair":second,
        "signed_gear_ratio_internal":"(+83/91) = (-18/42) * (-83/39)",
        "external_signed_ratio_relative_to_shoulder":"-42/47",
        "opposed_D_key_perturbations": {
            "input motor":{str(d):hits(rotate(a,M,d),{"stock rotor":stock["PitchRPart005"]}) for d in (-5.,0.,5.)},
            "42 relay":{str(d):hits(rotate(b,Q,d),{"rotating relay":shaft}) for d in (-5.,0.,5.)},
            "83 relay":{str(d):hits(rotate(c,Q,d),{"rotating relay":shaft}) for d in (-5.,0.,5.)},
            "removable journal":{str(d):hits(rotate(sleeve,Q,d),{"rotating relay":shaft}) for d in (-5.,0.,5.)},
        },
        "bench_neutral_train_contacts":{
            n:h for n,s in train.items() if (h:=hits(s,fixed|caps|{"grounded support":root}|bushes))},
        "carrier_and_cap_seated_contacts":{
            n:h for n,s in ({"carrier":root}|caps).items() if (h:=hits(s,fixed|train|bushes))},
        "carrier_release_cover_with_Main_and_Pitch_motor_out":{
            n:hits(minus_y_round_cover(lo,hi,r,Q.y,Q.z,65.),{
                **select(stock,BENCH_PEERS),"carrying frame":frame,"outboard bed":bed,"outboard cap":cap})
            for n,(lo,hi,r) in {"83 actual tip":(48.799,50.751,28.48),
                    "42 padded tip":(51.049,54.301,28.816)}.items()},
        "plain_bush_contact_at_0p06_mm":{
            n:{str(tuple(d)):hits(moved(s,d),{"grounded support":root,**caps}) for d in (.06*Y,-.06*Y,.06*Z,-.06*Z)}
            for n,s in bushes.items()},
        "exact_indexed_member_contacts": {
            "first mesh":hits(a,{"42T":b}),
            "second mesh":hits(c,{"39T":stock["PitchRPart012"]}),
            "axial screw seat":hits(moved(screw,.02*X),{"detachable sleeve":sleeve}),
        },
    }
    data["reopened_trial_solids"] = save(output,train | {"PitchStraddleTrial":frame} | caps)
    receipt(output,"pitch",data)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
