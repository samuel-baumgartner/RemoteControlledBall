"""Short Hand belt, grounded travel slot and independent mesh/assembly checks."""
from math import cos, radians, sin, sqrt, tan
from pathlib import Path
import sys

from checkpoint import App, Part, PRIOR, V, X, Y, Z, bounds, box, cyl, describe, fuses, hits, moved, read, read_stock, receipt, rotate, save, seal_keepout, select, single, stage_shape, sweep
from gate import HOME_ANGLE
from main import BENCH_PEERS, MAIN_PARTS
from opening import side_feed
from routes import hand_and_converter, terminal_dock
from sections import BOLTS, MOTOR, direct_belt, short_hand
from support import terminal_names
from relay import test_39T
from shapely.geometry import MultiPoint

U = sin(radians(22.))*Y + cos(radians(22.))*Z
W = X.cross(U)
STROKE = 3.25
K = -.5*Y + sqrt(3.)/2.*Z
J = sqrt(3.)/2.*Y + .5*Z
ANGLE = HOME_ANGLE - 22.
HAND_PULLEYS = tuple(f"HandRPart{i:03}" for i in (9, 11, 12, 13, 14, 15))
CONVERTER = (
    "StepdownOpenTray", "ConverterMountTools", "ConnectedTrialFrame", "InstalledPiece181",
    "InstalledPiece325", "InstalledPiece326", "InstalledPiece327", "IndexedMotorShaft004",
    "WSBenchMotorKeeper", "WSBenchKeeperScrew1", "WSBenchKeeperScrew2")


def block(lo, hi, t0, t1, w0, w1):
    points = [lo*X+t*U+w*W for t,w in ((t0,w0),(t1,w0),(t1,w1),(t0,w1))]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude((hi-lo)*X)


def motor_block(lo,hi,j0,j1,k0,k1):
    pivot = 72.*U
    points = [lo*X+pivot+j*J+k*K for j,k in ((j0,k0),(j1,k0),(j1,k1),(j0,k1))]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude((hi-lo)*X)


def axis_cyl(lo, hi, r, t, w):
    q = t*U+w*W
    return cyl(lo, hi, r, q.y, q.z)


def capsule(lo, hi, r, t0, t1, w):
    return fuses([axis_cyl(lo,hi,r,t0,w),axis_cyl(lo,hi,r,t1,w),
                  block(lo,hi,t0,t1,w-r,w+r)])


def across(lo, hi, r, x, t):
    return Part.makeCylinder(r,hi-lo,x*X+t*U+lo*W,W)


def slide_model(ground):
    plate = axis_cyl(37.,39.85,14.2,72.,0.)
    ear_a = block(37.,40.85,70.4,74.3,11.4,16.1)
    ear_b = block(37.,40.85,66.0,70.25,11.4,16.1)
    stem = block(38.8,45.15,58.0,62.8,1.60,6.05)
    carriage = block(44.75,47.0,57.75,62.8,1.60,6.05)
    pilot = axis_cyl(36.99,40.88,11.285,72.,0.)
    slit = block(36.99,40.89,70.25,70.40,10.9,16.15)
    ear_holes = [Part.makeCylinder(r,hi-lo,38.97*X+lo*U+14.6*W,U)
                 for lo,hi,r in ((68.70,70.27,.83),(70.37,73.1,1.07),(73.09,74.31,1.88))]
    # A clamped slide is retained by a shoulder screw in a straight frame
    # slot. The outer end of the slot bounds the nominal 72 mm station.
    slide_hole = axis_cyl(44.74,47.02,.83,60.5,3.85)
    clock_left = motor_block(35.0,39.0,-8.,-5.,21.31,23.4)
    clock_right = motor_block(35.0,39.0,5.,8.,21.31,23.4)
    clock_spoke = motor_block(37.0,39.0,-8.,8.,12.0,22.8)
    tie = motor_block(2.0,37.6,-3.5,3.5,21.40,23.8)
    slide = single(fuses([plate,ear_a,ear_b,stem,carriage,clock_left,
                         clock_right,clock_spoke,tie]).cut(
        [pilot,slit,slide_hole,*ear_holes,
         Part.makeCylinder(.84,4.0,.75*X+72.*U+22.58*K,X)]).removeSplitter(),"Hand motor carriage")
    base = fuses([
        block(46.15,49.20,53.0,57.05,6.17,11.1),
        block(47.,49.20,53.85,62.85,1.45,6.75),
        block(45.72,49.20,54.60,62.85,.85,1.49),
        block(45.72,49.20,54.60,62.85,6.17,6.78),
        block(45.72,49.20,62.80,63.32,1.32,6.35)])
    # Preserve open Main pilot/bolt routes and add a short orientation stop
    # on the guide rails outside the sliding corridor.
    slot = capsule(46.99,49.21,1.10,60.5-STROKE,60.5,3.85)
    bolt_passages = [cyl(46.14,55.,3.82,y,z) for _,y,z in __import__("opening").STATIONS]
    ground = single(ground.fuse(base.cut(bolt_passages)).cut(slot).removeSplitter(),
                    "backbone with Hand slide")
    screw = fuses([axis_cyl(45.35,47.00,.825,60.5,3.85),
                   axis_cyl(47.0,49.22,1.07,60.5,3.85),
                   axis_cyl(49.21,50.20,1.89,60.5,3.85)])
    q = 60.5*U+3.85*W
    socket = hex_x(q,49.49,50.21,1.50)
    screw = single(screw.cut(socket).removeSplitter(),"Hand guide screw")
    clamp = Part.makeCylinder(.825,1.54,38.97*X+68.73*U+14.6*W,U).fuse(
        [Part.makeCylinder(1.,2.85,38.97*X+70.25*U+14.6*W,U),
         Part.makeCylinder(1.85,1.15,38.97*X+73.09*U+14.6*W,U)])
    clamp = single(clamp.removeSplitter(),"Hand pilot clamp screw")
    rear = single(motor_block(.75,2.0,-3.5,3.5,17.0,23.8).cut(
        Part.makeCylinder(1.04,1.28,.74*X+72.*U+22.58*K,X)), "Hand rear capture")
    rear_screw = single(fuses([Part.makeCylinder(.825,4.15,.23*X+72.*U+22.58*K,X),
                  Part.makeCylinder(1.87,.56,.19*X+72.*U+22.58*K,X)]).cut(
                      hex_x(72.*U+22.58*K,.18,.60,1.5)), "Hand rear capture screw")
    return ground, slide, screw, clamp, rear, rear_screw


def hex_x(q, lo, hi, af):
    r = af/sqrt(3.)
    points = [q+lo*X+r*(cos(radians(60*i))*Y+sin(radians(60*i))*Z) for i in range(6)]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude((hi-lo)*X)


def hand_output(stock):
    static = {f"HandRPart{i:03}" for i in range(20,24)}
    return {n:stock[n] if n in static else rotate(stock[n],V(),ANGLE)
            for n in terminal_names() if n.startswith("HandR")}


def native_belt(stock):
    return rotate(stock["HandRPart010"],V(),ANGLE)


def drawer_relief(drawer, motor):
    # Outer polygons are stock, with no internal screw openings in the CAD
    # front cap. Sweep each full case section plus 0.15 mm assembly allowance.
    cutters = []
    for n in ("HandRPart","HandRPart001","HandRPart002"):
        s = motor[n]
        lo,hi,*_ = bounds(s)
        edge = max(s.slice(X,(lo+hi)/2), key=lambda w:w.Length)
        face = Part.Face(moved(edge,(lo-.03-(lo+hi)/2)*X))
        vertices = [v.Point for v in face.Vertexes]
        points = [(p.y+d*U.y,p.z+d*U.z) for p in vertices for d in (0.,-STROKE)]
        rim = MultiPoint(points).convex_hull.buffer(.15,join_style="mitre").exterior.coords
        profile = Part.Face(Part.makePolygon([V(lo-.009,y,z) for y,z in rim]))
        cutters.append(profile.extrude((hi-lo+.018)*X))
    cut = drawer.cut(cutters).removeSplitter()
    # The left-crossing original toe remains. Bridge the local relief on the
    # X-positive side, under the rear motor face at X=2.00.
    links = [box(.15,1.96,4.05,7.78,54.3,57.40),
             box(1.15,3.0,3.95,5.48,53.75,55.37)]
    return single(cut.fuse(links).removeSplitter(),"relieved Main drawer")


def main(output):
    names = set(BENCH_PEERS + MAIN_PARTS + CONVERTER + MOTOR + HAND_PULLEYS + terminal_names())
    names |= {"HandRPart010","MainRotor","SideRStator","InstalledPiece226",
              "InstalledPiece012","InstalledPiece160","BatteryStock","InstalledV79V78BatterySaddle",
              "CNCShield1Stock","CNCShield1OpenTray","CNCShield1Access","CNCShield2Access"}
    doc, stock = read_stock(names)
    App.closeDocument(doc.Name)
    frame = stage_shape("RightBackboneOpenMain")
    bed,cap = (read(PRIOR / (n+".brep")) for n in ("OutputBed","OutputCap"))
    sleeves = {f"Main locator {i}":stage_shape(f"MainLocator{i}") for i in (1,2)}
    ground, slide, screw, clamp, rear, rear_screw = slide_model(frame)
    motor,pulleys,axis = short_hand(stock)
    belt = native_belt(stock)
    drawer = drawer_relief(stock["MainDrawer"],motor)
    terminal = hand_output(stock)
    hand = motor | pulleys | terminal | {"Hand loop":belt}
    peers = select(stock, BENCH_PEERS + tuple(n for n in CONVERTER if n != "ConverterMountTools") + (
        "MainStator","MainPinion","MainBenchBearingCap","MainRearKeeper","SideRStator",
        "CNCShield1Stock","CNCShield1OpenTray","BatteryStock","InstalledV79V78BatterySaddle"
    )) | {"Main drawer":drawer,"terminal bed":bed,"terminal cap":cap} | sleeves
    mounts = {"ground":ground,"motor slide":slide,"slide screw":screw,"pilot clamp screw":clamp,"rear keeper":rear,"rear screw":rear_screw}
    base_peers = select(stock, BENCH_PEERS) | {"opened frame":ground, "terminal bed":bed,
                                             "terminal cap":cap}
    moving = motor | pulleys | {"carriage":slide, "shoulder clamp":screw, "pilot clamp":clamp,"rear keeper":rear,"rear screw":rear_screw}
    slide_peers = peers | {"ground":ground}
    def keeper_reactions():
        return {
            "motor_axial_rear_press":hits(moved(motor["HandRPart002"],-.01*X),{"rear keeper":rear}),
            "motor_axial_front_press":hits(moved(motor["HandRPart"],.01*X),{"carriage":slide}),
            "front_case_signed_clock_reaction":{str(a):hits(
                rotate(motor["HandRPart"],axis,a),{"carriage":slide}) for a in (-1.,0.,1.)},
            "rear_tool_on_bench":hits(axis_cyl(-30.,.19,.87,(72.*U+22.58*K).dot(U),
                                              (72.*U+22.58*K).dot(W)),peers|hand),
        }
    proof = {
        "center_at_installed_mm":axis.Length,
        "motor_supported_front_and_rear_and_clocked":keeper_reactions(),
        "old_negative_X_main_drawer_difference":round(stock["MainDrawer"].common(
            box(-5.,0.,-110.,110.,-108.,108.)).cut(drawer).Volume,8),
        "axis_YZ_mm":[axis.y,axis.z],
        "motor_stator_clock_deg":30.,
        "timing_index_deg":ANGLE,
        "belt_stock_teeth":92,
        "belt_stock_length_mm":184.,
        "slide_nominal_travel_mm":STROKE,
        "path_difference_2_to_1_span_mm":2*STROKE,
        "Main_drawer_relief_mm3":stock["MainDrawer"].Volume-drawer.Volume,
        "new_mounts_at_seat_against_retained_geometry":{
            n:h for n,s in mounts.items() if (h:=hits(s,peers | hand))},
        "motor_and_input_assembly_at_seat":{
            n:h for n,s in (motor|pulleys|{"belt":belt}).items() if (h:=hits(s,peers | mounts))},
        "slide_motion_without_belt":{n:sweep(s,-STROKE*U,slide_peers) for n,s in moving.items()},
        "mount_screw_plus_X_tool":hits(axis_cyl(50.20,95.,.9,60.5,3.85),peers | hand | mounts),
        "mount_screw_index_and_turned_tool":[hits(bit,{"screw":screw}) for bit in (
            hex_x(60.5*U+3.85*W,49.51,50.21,1.46),
            rotate(hex_x(60.5*U+3.85*W,49.51,50.21,1.46),60.5*U+3.85*W,30.))],
        "planar_72_mm_hard_stop_at_plus_0p01":hits(moved(slide,.01*U),{"ground":ground}),
        "hard_stop_outward_by_0p07_mm":hits(moved(screw,.07*U),{"ground":ground}),
        "carriage_X_0p01_press":hits(moved(slide,.01*X),{"ground":ground}),
        "nominal_bearing_and_key_probes":{
            "input D":{str(a):hits(rotate(motor["HandRPart005"],axis,a),{"20T":pulleys["HandRPart009"]})
                       for a in (-5.,0.,5.)},
            "output dog":{str(a):hits(rotate(terminal["HandRCaptiveHub"],V(),a),{
                n:terminal[n] for n in ("HandRPart018","HandRPart019","HandRLowerJaw")})
                          for a in (-5.,0.,5.)},
            "bench_39T_before_housing":test_39T(stock["PitchRPart012"],stock["PitchRPart021"]),
        },
        "rigid_belt_side_feed_with_sleeves_motor_and_input_out":{
            "v116_padded_feed_cover":hits(side_feed(),base_peers),
            "exact_belt_with_rotating_terminal_at_index":hits(belt,terminal),
            "exact_belt_with_input_at_index":hits(belt,pulleys),
            "exact_belt_with_main_sleeves_in_after_feed":hits(belt,sleeves),
        },
        "indexed_gear_flange_and_shaft_axial_bench_options":{
            n:{str(d):hits(moved(s,d*X),{
                "belt":belt,"backbone":ground,"terminal bed":bed,"terminal cap":cap})
                for d in (-5.,-2.,-.5,0.,.5,2.,5.)}
            for n,s in (pulleys|{"Hand shaft":motor["HandRPart005"]}).items()},
        "changed_operating_V2_keepout": {n:h for n,s in (
            mounts | motor | pulleys | {"exact belt":belt}).items() if (h:=hits(s,seal_keepout()))},
    }
    # Save only complete supported subassemblies after their own acceptance.
    solids = {"HandGroundTrial":ground,"HandMotorSlideTrial":slide,"HandSlideScrewTrial":screw,
              "HandPilotClampTrial":clamp,"HandRearKeeperTrial":rear,"HandRearKeeperScrewTrial":rear_screw,"MainDrawerHandReliefTrial":drawer,"HandR184mmBelt":belt}
    proof["reopened_trial_geometry"] = save(output, solids)
    receipt(output,"hand",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
