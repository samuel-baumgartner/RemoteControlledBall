"""Replay the accepted Main, output and battery subassemblies on the pinned V2 bay."""
from pathlib import Path
import json
import sys

from checkpoint import App, OUT, Part, PRIOR, V, X, Y, Z, bounds, box, cyl, fuses, hits, moved, read, read_stock, receipt, save, seal_keepout, select, single, stage_shape, sweep
from clearance import ws_checks
from continuity import FIXED_WS, WS, inherited_motion
from main import BENCH_PEERS, MAIN_PARTS
from probe import BOLTS
from routes import X_PINS, anchor, hand_and_converter, terminal_dock, y_cylinder
from stock import world
from support import terminal_names

LEFT_SHELL = "InstalledPiece291"
RIGHT_SHELL = "InstalledPiece292"
CAP_R = "InstalledPiece226"
GEAR_R = "InstalledPiece224"
PINION_R = "InstalledPiece220"
STUB_PACKET = ("InstalledPiece001", "InstalledPiece067", "ShoulderRCouplingScrew")
CAP_SCREWS = ("CapRServiceScrewUpper","CapRServiceScrewLower")
V96 = OUT / "motor-62-220mm-axial-bay-release"
SOURCE = OUT / "motor-62-220mm-screwless-integrated-review"


def transport(shape, travel, peers):
    b = bounds(shape)
    limits = tuple(v + (min(0., t) if i % 2 == 0 else max(0.,t))
                   for i,v in enumerate(b) for t in [tuple(travel)[i//2]])
    active = {n:s for n,s in peers.items() if all(
        limits[i] < bounds(s)[i+1]-1e-8 and bounds(s)[i] < limits[i+1]-1e-8 for i in (0,2,4))}
    if not active or not hits(box(*limits),active):
        return {"covered_bounds_mm":limits,"exact_cover_common":{},"reverse_same_swept_set":True}
    return sweep(shape,travel,active)


def platform_fixture(stock,ground):
    # Widen the v96 deck for the original Z=-77 foot of the v116 spine.
    pad = box(2.,56.,0.,28.,-82.,-77.)
    bridge = stock["AxialBayBridge"].common(box(.50,10.25,-67.1,-61.45,-9.1,9.1))
    handle = single(fuses([bridge,box(4.,8.,-94.,-66.6,-2.1,2.1),
                            box(.8,11.5,-99.,-93.9,-3.25,3.25)]),"bridge register handle")
    # Pilot engagement and independent underfoot support do not require the
    # hand to carry the bay weight during the horizontal transfers.
    return pad,handle,{
        "positive_platform_foot_press_at_0p01_mm":hits(moved(pad,.01*Z),{"frame foot":ground}),
        "two_pilot_neutral":hits(handle,{"frame":ground}),
        "two_pilot_Y_press_at_0p01_mm":hits(moved(handle,.01*Y),{"frame":ground}),
        "two_pilot_XZ_index_witnesses":{
            str(tuple(d)):hits(moved(handle,d),{"frame":ground})
            for d in (.06*X,-.06*X,.06*Z,-.06*Z)},
    }


def shoulder(stock, solids, parks):
    checks = {}
    peer = parks | solids | select(stock,BENCH_PEERS)
    pinion_park = moved(stock[PINION_R],-8.20*X)
    engagement = cyl(27.8,58.3,2.32,-24.0887018289189,-26.7532137171862)
    mandrel = engagement.cut(box(27.79,58.31,-26.419,-21.758,-24.6332137171862,-24.4))
    for n in STUB_PACKET:
        part = stock[n]
        if n == "ShoulderRCouplingScrew":
            # A retracted transverse screw remains with the supported stub.
            surfaces = [face for face in part.Faces if isinstance(face.Surface,Part.Cylinder)]
            radial = max(surfaces,key=lambda face:face.Area).Surface.Axis
            outward = V(0.,part.BoundBox.Center.y,part.BoundBox.Center.z)
            if radial.dot(outward) < 0.:
                radial = -radial
            part = moved(part,.27*radial)
        checks[n] = {
            "outward":transport(part,10.20*X,peer|select(stock,(CAP_R,GEAR_R,PINION_R))),
            "lower":transport(moved(part,10.20*X),-120.*Z,peer|select(stock,(CAP_R,GEAR_R,PINION_R))),
            "side_escort":transport(moved(part,10.20*X-120.*Z),140.*Y,peer),
        }
    checks["pinion"] = {
        "keyed_park":transport(stock[PINION_R],-8.20*X,peer|select(stock,(GEAR_R,CAP_R))),
        "park_to_bench_after_bay_transfer":transport(pinion_park,35.*X,solids|select(stock,BENCH_PEERS)),
        "mandrel_after_CapR_off":transport(mandrel,35.*X,solids|select(stock,BENCH_PEERS)),
    }
    for n,distance,side in [(CAP_R,24.,-140.),(GEAR_R,14.,0.)]+[(n,12.,0.) for n in CAP_SCREWS]:
        staged = peer | {PINION_R:pinion_park}
        if n == CAP_R or n in CAP_SCREWS:
            staged[GEAR_R] = stock[GEAR_R]
        if n in CAP_SCREWS:
            staged[CAP_R] = stock[CAP_R]
        q = stock[n]
        checks[n] = {"outward":transport(q,distance*X,staged),
                     "lower":transport(moved(q,distance*X),-120.*Z,staged)}
        if side:
            checks[n]["side_escort"] = transport(moved(q,distance*X-120.*Z),side*Y,staged)
    checks["gear_face"] = hits(moved(stock[GEAR_R],-.50*X),{"backbone":solids["right backbone"]})
    return checks


def main(output):
    doc, stock = read_stock()
    ground = stage_shape("RightBackboneBatteryReceiver")
    bed,cap = (read(PRIOR / (n+".brep")) for n in ("OutputBed","OutputCap"))
    sleeves = {f"Main locator {i}":stage_shape(f"MainLocator{i}") for i in (1,2)}
    hardware = {f"output anchor {i}":anchor(x) for i,x in enumerate(X_PINS,1)}
    nut,screw = (stage_shape(n) for n in ("RightBatteryOffsetNut","RightBatteryM2p5Screw"))
    partial = {"right backbone":ground,"output bed":bed,"output cap":cap,
               "battery nut":nut, **sleeves, **hardware}
    shell = seal_keepout()
    expressions = dict(doc.Motion.ExpressionEngine)
    laws = inherited_motion(doc)
    assert expressions == json.loads((PRIOR/"atlas.json").read_text())["motion"]
    readback = {}
    for angle in (-90.,90.):
        doc.Motion.WS = angle
        doc.Motion.PitchRInput = 91.
        doc.recompute()
        readback[str(angle)] = {"WS":doc.Motion.WS.Value,"WSInput":doc.Motion.WSInput.Value,
                               "right_inboard_pitch":doc.Motion.root_drive_r.Value,
                               "right_external_relative_pitch":doc.Motion.elbow_pitch_r.Value}
        assert abs(doc.Motion.root_drive_r.Value-83.) < 1e-8
        assert abs(doc.Motion.elbow_pitch_r.Value+83.*42./47.) < 1e-8
    doc.Motion.WS = 0.
    doc.Motion.PitchRInput = 0.
    keepout_final = {n:hits(s,shell) for n,s in partial.items()}
    keepout_final["battery screw"] = hits(screw,shell)
    doc.Motion.SeamTwist = -22.
    doc.Motion.SeamWithdrawal = 120.85
    doc.Motion.RightShellWithdrawal = 133.
    doc.recompute()
    parks = {n:world(doc.getObject(n)) for n in (LEFT_SHELL,RIGHT_SHELL)}
    parked_bounds = {n:bounds(s) for n,s in parks.items()}
    fixture_names = {"left shell-sled pads","right shell-sled pads","v81 left support envelope"}
    replay_ref = json.loads((V96/"proof-ledger.json").read_text())["right_bay"]
    left = {n:stock[n] for n in replay_ref["stationary_members"].keys()-fixture_names-parks.keys()
            if n in stock}
    # The v113 left delta includes newer parts and caps. Include every
    # physical solid wholly left of X0 rather than relying on v96's list.
    physical = set()

    def leaves(group):
        for obj in group.Group:
            if obj.Name in stock:
                physical.add(obj.Name)
            elif hasattr(obj,"Group"):
                leaves(obj)

    leaves(doc.PhysicalAssembly)
    left |= {n:stock[n] for n in physical-parks.keys()
             if -1e-5 >= stock[n].BoundBox.XMax and n not in left}
    left |= {n:box(*replay_ref["stationary_members"][n]) for n in fixture_names}
    left.update(parks)
    App.closeDocument(doc.Name)

    platform,handle,fixture = platform_fixture(stock,ground)
    carried = select(stock,tuple(n for n in replay_ref["members"]
                    if n in stock and n in physical and n != "AxialRightBayFrame"
                    and n not in {"HandRPart028","HandRPart029","HandRPart030","HandRPart031",
                                  "HandRAnchorScrew","HandRAnchorScrew001"}))
    # This replay loads all retained drive bodies at the bench checkpoint.
    # Unverified Hand and Pitch replacements enter the candidate receipt only.
    carried[PINION_R] = moved(stock[PINION_R],-8.20*X)
    carried["v96 handle"] = handle
    carried["widened platform"] = platform
    carried.update(partial)
    left = {n:s for n,s in left.items() if n not in carried}
    print("Replaying v95 shoulder and v96 supported bay transfer",flush=True)
    transfer = {}
    for n,s in carried.items():
        transfer[n] = {
            "axial_X":transport(s,16.*X,left),
            "lower_Z":transport(moved(s,16.*X),-100.*Z,left),
            "escort_Y":transport(moved(s,16.*X-100.*Z),-180.*Y,left),
        }
    print("Rechecking terminal and independent converter service",flush=True)
    terminal = terminal_dock(stock,ground,bed,cap)
    converter = hand_and_converter(stock,ground)["converter_against_changed_Hand_and_frame_only"]
    v95 = shoulder(stock,partial,parks)
    result = {
        "base_fcstd": str(SOURCE/"Ø220-V2-Left-Pitch-WS-REVIEW.FCStd").replace(str(OUT)+"/",""),
        "motion_expression_equality_to_v113":expressions,
        "signed_laws":laws,
        "evaluated_motion_at_WS_ends":readback,
        "V2_keepout_common":keepout_final,
        "actual_terminal_shell_parks_bounds":parked_bounds,
        "connected_bench_support":fixture,
        "v95_shoulder_changed_peers":v95,
        "v96_bay_transfer_with_partial_delta_and_remaining_stock":transfer,
        "terminal_dock_and_72_mm_both_directions_with_Main_and_drives_out":terminal,
        "separate_converter_dogleg_with_checkpoint_ground_and_short_stock_Hand":converter,
    }
    result["reopened_fixture_and_terminal_hardware"] = save(output, {
        "V96WidenedPlatform":platform,"V96RightIndexedHandle":handle,
        **{"RightOutputAnchor"+str(i):s for i,s in enumerate(hardware.values(),1)}})
    receipt(output,"integration",result)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
