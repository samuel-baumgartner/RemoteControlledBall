"""Merge only the independently authored right-side operands and replay interfaces."""
import json
from pathlib import Path
import sys

from checkpoint import App, OUT, PRIOR, Part, V, X, Y, Z, bounds, box, cyl, fuses, hits, moved, read, read_stock, receipt, rotate, save, seal_keepout, select, single, stage_shape
from clearance import ws_checks
from continuity import FIXED_WS, WS
from hand import CONVERTER, HAND_PULLEYS, MOTOR, U, STROKE, hand_output, short_hand
from hand_stack import OUT_JOURNALS
from integration import LEFT_SHELL, RIGHT_SHELL, V96, CAP_R, GEAR_R, PINION_R, platform_fixture, shoulder, transport
from main import BENCH_PEERS, MAIN_PARTS
from opening import STATIONS, side_feed
from pitch import Q, Q0, PITCH_DRIVE
from probe import BOLTS, CAP, KEEPER, MAIN_MOTOR, PINION
from routes import axis_cover, hex_y, terminal_dock, y_cylinder
from side_port import area_probe, native_seats
from stock import world
from support import terminal_names


def merge():
    main = stage_shape("RightBackboneOpenMain")
    hand = stage_shape("HandGroundTrial")
    pitch = stage_shape("PitchGroundedStraddleTrial")
    add = hand.cut(main)
    remove = main.cut(hand)
    ground = single(pitch.fuse(add).cut(remove).removeSplitter(),"right bay with Hand and Pitch mounts")
    return ground, {"Hand_added_mm3":round(add.Volume,6),"Hand_removed_mm3":round(remove.Volume,6)}


def converter(stock, peers):
    tray = stock["StepdownOpenTray"]
    tool = Part.makeCylinder(.9,87.55,V(10.65,55.57,37.45),Z)
    head = Part.makeCylinder(1.72,13.50,V(10.65,55.57,35.95),Z)
    pose = V()
    route = {}
    for d in (6.*Z,2.2*Y,74.*Z):
        route[str(tuple(d))] = transport(moved(tray,pose),d,peers)
        pose += d
    return {"slim_1p8_tool":hits(tool,peers),"original_screw_12mm_lift_cover":hits(head,peers),
            "board_and_two_root_screws_removed_first":route,
            "sealed_driver_coverage_reference":hits(stock["ConverterMountTools"],peers)}


def delta_parts(stock):
    motor,pulleys,axis = short_hand(stock)
    terminal = {n:stock[n] for n in OUT_JOURNALS}
    terminal.update({n:stage_shape(f"HandROpenFlangeJournal{i:03d}") for n,i in zip(OUT_JOURNALS,(18,19),strict=True)})
    hand_static = {n:stage_shape(p) for n,p in {
        "HandRSlide":"HandMotorSlideTrial","HandRSliderShoulderScrew":"HandSlideScrewTrial",
        "HandRSliderPilotClamp":"HandPilotClampTrial","HandRRearKeeper":"HandRearKeeperTrial",
        "HandRRearKeeperScrew":"HandRearKeeperScrewTrial",
        "HandROutputRemovableInboardFlange":"HandROutputRemovableInboardFlange"}.items()}
    pitch = {n:stage_shape(p) for n,p in {
        "PitchRPart009":"PitchRWorking18T","PitchRPart010":"PitchRWorking42T",
        "PitchRInputFaceSpacer":"PitchRInputFaceSpacer","PitchRRelayFaceSpacer":"PitchRRelayFaceSpacer",
        "PitchRPart011":"PitchRIndexed83T","PitchRPart018":"PitchRLeadRelievedRelayShaft",
        "PitchRRemovableJournal":"PitchRRecessedIndexJournal",
        "PitchRJournalM1p6Screw":"PitchRRecessedM1p6Retainer",
        "PitchSplitRelayCap1":"PitchSplitRelayCap1","PitchSplitRelayCap2":"PitchSplitRelayCap2",
        "PitchStockMotorKeeper":"PitchStockMotorKeeper",
        "PitchStockMotorKeeperM2":"PitchStockMotorKeeperM2",
        **{f"PitchRelayCapM2_{i}{j}":f"PitchRelayCapM2_{i}{j}"
           for i in (1,2) for j in (1,2)},
    }.items()}
    for n in ("PitchRPart016","PitchRPart017","PitchRPart020"):
        pitch[n] = moved(stock[n],Q-Q0)
    return motor|pulleys|terminal|{"HandRPart010":stage_shape("HandR184mmBelt")},hand_static,pitch


def main(output):
    doc,stock = read_stock()
    ground,merge_readback = merge()
    hand,hand_static,pitch = delta_parts(stock)
    bed,cap = (read(PRIOR/(n+".brep")) for n in ("OutputBed","OutputCap"))
    main_drawer = stage_shape("MainDrawerHandReliefTrial")
    sleeves = {n:stage_shape(n) for n in ("MainLocator1","MainLocator2")}
    anchors = {n:stage_shape(n) for n in ("RightOutputAnchor1","RightOutputAnchor2")}
    cap_screws = {f"RightOutputCapM2_{i}":stage_shape(f"RightOutputCapM2_{i}") for i in (1,2)}
    battery = {"RightBatteryOffsetNut":stage_shape("RightBatteryOffsetNut"),
               "BatteryMountScrew001":stage_shape("RightBatteryM2p5Screw")}
    delta = {"AxialRightBayFrame":ground,"MainDrawer":main_drawer,
             "HandRPart031":bed,"HandRPart030":cap,
             **sleeves,**hand,**hand_static,**pitch,**anchors,**battery,**cap_screws}
    placements = {}
    for n in delta:
        obj = doc.getObject(n)
        if obj:
            p = obj.getGlobalPlacement()
            placements[n] = {"stock_neutral_xyz":tuple(p.Base),"stock_neutral_rotation_quaternion":p.Rotation.Q,
                             "stock_expression_engine":list(obj.ExpressionEngine)}
    right_without_drives = select(stock,BENCH_PEERS) | {"right backbone":ground}
    installed = select(stock,BENCH_PEERS + ("ConnectedTrialFrame","SideRStator","SideRRotor",
                        "MainPinion","MainStator","InstalledPiece226","InstalledPiece224",
                        "CNCShield1Stock","CNCShield1OpenTray","CNCShield1Access","BatteryStock",
                        "InstalledV79V78BatterySaddle","InstalledV79V78LowerShieldTray",
                        "PitchRPart012","PitchRPart013","PitchRPart014","PitchRPart015",
                        "PitchRPart","PitchRPart001","PitchRPart002","PitchRPart004","PitchRPart005"))
    # The new toothed rim leaves both original shaft axes and the v95
    # external index intact. Use the v92 band covers, avoiding a full
    # cylindrical sweep that would incorrectly carry the stepped head
    # through the inboard pole.
    doc.Motion.SeamTwist = -22.
    doc.Motion.SeamWithdrawal = 120.85
    doc.Motion.RightShellWithdrawal = 133.
    doc.recompute()
    parks = {n:world(doc.getObject(n)) for n in (LEFT_SHELL,RIGHT_SHELL)}
    shoulder_peers = select(stock,("InstalledPiece224","InstalledPiece067","InstalledPiece226",
                                    "InstalledPiece001")) | parks | {
                                    "new coaxial support":ground,"output bed":bed,"output cap":cap}
    keyed_peers = shoulder_peers | {key:hand[key] for key in OUT_JOURNALS}
    lock = stock["HandRCaptiveLock"].copy()
    lock.rotate(V(62.34,0,0),Y,360*.38/.25)
    lock.translate(.38*Y)
    keyed_peers.update({"native open captive screw":lock,"native captive hub":stock["HandRCaptiveHub"]})
    tang = cyl(61.18,63.5,2.85,0.,0.).common(box(61.18,63.5,-3.,3.,-2.53,2.53))
    hand_covers = [cyl(lo,hi+165.,r,0.,0.) for r,lo,hi in (
        (2.85001,63.50,101.),(3.60001,101.,104.),(5.80001,104.,108.))]
    shaft_witness = {
        "Hand_outward_and_reverse_mm":165.,
        "Hand_indexed_tang":hits(tang,keyed_peers),
        "Hand_three_exact_step_covers": [hits(s,keyed_peers) for s in hand_covers],
        "Pitch_outward_and_reverse_mm":170.,
        "Pitch_indexed_stepped_shaft":transport(stock["InstalledPiece160"],170.*X,
            {n:s for n,s in keyed_peers.items() if n!="native open captive screw"} |
            {"native seated captive screw":stock["HandRCaptiveLock"]}),
    }
    proof = {
        "native_Hand_and_Pitch_shaft_axial_index_transports":shaft_witness,
        "merge_from_pinned_world_datums":merge_readback,
        "replaced_source_pose_readback":placements,
        "installed_clearances_against_measured_stock_peers":{
            n:h for n,s in delta.items() if (h:=hits(s,installed))},
        "new_backbone_against_all_new_moving_or_detachable_parts":hits(
            ground,{n:s for n,s in delta.items() if n!="AxialRightBayFrame"}),
        "refreshed_V2_operating_keepouts":{n:h for n,s in delta.items() if (h:=hits(s,seal_keepout()))},
        "post_merge_Main_bore_and_thrust_mm2":area_probe(Part.makeCompound(list(sleeves.values())),native_seats(
            stock["AxialRightBayFrame"],*[stock[n] for n in BOLTS])),
        "post_merge_Main_pinion_thrust":hits(moved(stock["MainPinion"],-.10*X),{"new backbone":ground}),
        "converter_tray_and_slim_tool_after_mounts":converter(stock,
            (hand|hand_static|pitch|right_without_drives|
             {n:stock[n] for n in CONVERTER[2:]})),
        "continuous_padded_Hand_side_feed_with_Main_locators_removed":hits(
            side_feed(),right_without_drives|{"terminal bed":bed,"terminal cap":cap}),
    }
    stage_main = right_without_drives | {"terminal bed":bed,"terminal cap":cap} | {
        n:s for n,s in hand.items() if n.startswith("HandRPart0") and int(n[-2:]) >= 16}
    handbench = {n:s for n,s in hand_static.items() if "Flange" not in n}
    proof["v97_packets_after_new_mounts_against_named_peers"] = {}
    for label,names,d in (("keeper screws",KEEPER[1:],-24.*X),("keeper",KEEPER[:1],-26.*X),
                           ("motor",MAIN_MOTOR,-68.*X),("cap screws",CAP[1:],22.*Z),
                           ("cap",CAP[:1],65.*Z),("pinion stack",PINION,65.*Z)):
        proof["v97_packets_after_new_mounts_against_named_peers"][label] = {
            n:transport(stock[n],d,stage_main|handbench|sleeves) for n in names}
    drawer_ref = Path(__file__).with_name("drawer.json")
    proof["Main_drawer_indexed_negative_X_route"] = json.loads(drawer_ref.read_text())[
        "candidate_continuous_straight_exit"]["inboard_X75"]
    receipt(output,"combined_local",proof)
    print("Screening complete candidate over WS motion and with shells parked",flush=True)
    proof["continuous_WS_against_new_operands"] = ws_checks(stock,delta)
    proof["shell_parks_bounds"] = {n:bounds(s) for n,s in parks.items()}
    physical_names = set()

    def leaves(group):
        for obj in group.Group:
            if obj.Name in stock:
                physical_names.add(obj.Name)
            elif hasattr(obj,"Group"):
                leaves(obj)

    leaves(doc.PhysicalAssembly)
    App.closeDocument(doc.Name)
    physical = json.loads((V96/"proof-ledger.json").read_text())["right_bay"]
    left = {n:stock[n] for n in physical["stationary_members"].keys()-parks.keys() if n in stock}
    left.update(parks)
    left |= {n:stock[n] for n in physical_names if stock[n].BoundBox.XMax <= 1e-7 and n not in parks}
    left |= {n:box(*b) for n,b in physical["stationary_members"].items() if n not in stock}
    platform,handle,reads = platform_fixture(stock,ground)
    carried_delta = {n:s for n,s in delta.items() if n!="BatteryMountScrew001"}
    carried_delta.update({"platform":platform,"handle":handle})
    proof["new_parts_loaded_v96_full_route"] = {n:
        [transport(s,16.*X,left),transport(moved(s,16.*X),-100.*Z,left),
         transport(moved(s,16.*X-100.*Z),-180.*Y,left)] for n,s in carried_delta.items()}
    proof["loaded_fixture"] = reads
    proof["v95_shoulder_against_final_changed_shapes"] = shoulder(stock,
        {"right backbone":ground,"output bed":bed,"output cap":cap,**sleeves,**hand_static,**pitch},parks)
    reopened = stage_shape("RightBackboneFullDriveTrial")
    proof["named_backbone_reopen_comparison"] = {
        "replay_volume_delta_mm3":round(abs(ground.Volume-reopened.Volume),8),
        "reopened_solid_count":len(reopened.Solids),
        "reopened_valid":reopened.isValid(),
    }
    receipt(output,"combined",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
