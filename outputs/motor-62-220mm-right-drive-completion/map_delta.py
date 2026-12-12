"""Write the neutral-coordinate delta map and bind named shapes to content hashes."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent

def row(obj, path, group, action, angle=None, pivot=None):
    file = HERE / path
    with file.open("rb") as handle:
        sha = file_digest(handle,"sha256").hexdigest()
    result = {"object_id":obj,"action":action,"world_neutral_BREP":path,
              "SHA256":sha,"group":group}
    if angle is not None:
        result["world_X_rotation_deg"] = angle
        result["rotation_axis_point_mm"] = pivot
    return result


def geom(obj, source, group, action="replace", angle=None, pivot=None):
    return row(obj,"geometry/"+source+".brep",group,action,angle,pivot)


def main(target):
    stock = "motor-62-220mm-screwless-integrated-review/Ø220-V2-Left-Pitch-WS-REVIEW.FCStd"
    sha = "aa1f9e92972990d624ec23228abcb5e47bbb32151328f145586df95d9406c985"
    main_group, hand, pitch = "MainDrive", "HandRCassette", "PitchRCassette"
    r_housing = "ChassisContext"
    p_home = [0.,-62.2,33.]
    p_relay = [0.,-40.87,0.]
    h_axis = [0.,26.9716747259457,66.7572375288087]
    x_axis = [0.,0.,0.]
    baseline = [
        geom("AxialRightBayFrame","RightBackboneBatteryReceiver",r_housing),
        *(geom(f"MainLocator{i}",f"MainLocator{i}",main_group,"add") for i in (1,2)),
        *[row(o,f"../motor-62-220mm-right-datum-support/{p}.brep",hand,"replace")
          for o,p in (("HandRPart031","OutputBed"),("HandRPart030","OutputCap"))],
        *(geom(f"RightOutputAnchor{i}",f"RightOutputAnchor{i}",hand,"add") for i in (1,2)),
        *(geom(f"RightOutputCapM2_{i}",f"RightOutputCapM2_{i}",hand,"add") for i in (1,2)),
        geom("BatteryMountScrew001","RightBatteryM2p5Screw","BatteryPackage"),
        geom("RightBatteryOffsetNut","RightBatteryOffsetNut","BatteryPackage","add"),
    ]
    routes = [
        geom("MainDrawer","MainDrawerHandReliefTrial",main_group),
        *(geom(n,n+"Short",hand,angle="HandRInput" if n=="HandRPart005" else None,pivot=h_axis)
          for n in ("HandRPart", *(f"HandRPart{i:03}" for i in range(1,7)))),
        *(geom(n,n+"Short",hand,angle="HandRInput",pivot=h_axis)
          for n in (f"HandRPart{i:03}" for i in (9,11,12,13,14,15))),
        geom("HandRPart010","HandR184mmBelt",hand),
        *(geom(f"HandRPart{i:03}",f"HandROpenFlangeJournal{i:03}",hand,angle="fold_drive_r",pivot=x_axis)
          for i in (18,19)),
        geom("HandROutputRemovableInboardFlange","HandROutputRemovableInboardFlange",hand,
             "add","fold_drive_r",x_axis),
        *[geom(o,p,hand,"add") for o,p in (
            ("HandRSlide","HandMotorSlideTrial"),("HandRSliderShoulderScrew","HandSlideScrewTrial"),
            ("HandRSliderPilotClamp","HandPilotClampTrial"),("HandRRearKeeper","HandRearKeeperTrial"),
            ("HandRRearKeeperScrew","HandRearKeeperScrewTrial"))],
        geom("PitchRPart009","PitchRWorking18T",pitch,angle="PitchRInput",pivot=p_home),
        geom("PitchRInputFaceSpacer","PitchRInputFaceSpacer",pitch,"add","PitchRInput",p_home),
        geom("PitchRRelayFaceSpacer","PitchRRelayFaceSpacer",pitch,"add","-PitchRInput * 18 / 42",p_relay),
        *(geom(o,p,pitch,angle="-PitchRInput * 18 / 42",pivot=p_relay) for o,p in (
            ("PitchRPart010","PitchRWorking42T"),("PitchRPart011","PitchRIndexed83T"),
            ("PitchRPart018","PitchRLeadRelievedRelayShaft"),("PitchRPart020","PitchRPart020Relayed"))),
        *(geom(n,n+"Relayed",pitch) for n in ("PitchRPart016","PitchRPart017")),
        geom("PitchRRemovableJournal","PitchRRecessedIndexJournal",pitch,"add","-PitchRInput * 18 / 42",p_relay),
        geom("PitchRJournalM1p6Screw","PitchRRecessedM1p6Retainer",pitch,"add","-PitchRInput * 18 / 42",p_relay),
        *(geom(n,n,pitch,"add") for n in (
            "PitchSplitRelayCap1","PitchSplitRelayCap2","PitchStockMotorKeeper","PitchStockMotorKeeperM2")),
        *(geom(f"PitchRelayCapM1p6_{i}{j}",f"PitchRelayCapM2_{i}{j}",pitch,"add")
          for i in (1,2) for j in (1,2)),
    ]
    base_suppress = ["HandRPart028","HandRPart029","HandRAnchorScrew","HandRAnchorScrew001"]
    trial_suppress = ["HandRPart007","HandRPart008","PitchRPart007","PitchRPart008","PitchRPart019",
                      "PitchRPart024","PitchRAnchorScrew","PitchRAnchorScrew001",
                      "PitchRServiceInsert1","PitchRServiceInsert2"]
    trial = [geom("AxialRightBayFrame","RightBackboneFullDriveTrial",r_housing)] + baseline[1:] + routes
    data = {
        "schema": "freecad-world-neutral-right-delta-v1",
        "sole_assembly_input": {"path_relative_to_outputs":stock,"sha256":sha},
        "coordinates":"World XYZ in millimetres at zero drive and service controls",
        "application": ("For a static lookup use each named world BREP directly. For integration, localize it to its "
            "existing parent and attach the indicated X-axis motion about its world pivot. Keep original source "
            "placement expressions for retained members, the external shoulder and the eight Motion laws. "
            "The belt BREP represents the installed index and is a flexible component."),
        "merge_scope": {
            "substantiated_checkpoint_geometry":baseline,
            "checkpoint_superseded_ids":base_suppress,
            "whole_right_drive_trial_geometry":trial,
            "whole_trial_superseded_ids": base_suppress+trial_suppress,
            "whole_trial_status":("Checked assembled geometry. A datum-preserving Main and Hand release "
                                   "order remains open. See proof-ledger.json."),
        },
        "external_siblings": ["left Hand shorter-head remedy", "XT60 and measured harness consolidation",
                              "loaded physical battery and Shield 1 service"],
        "bench_fixtures": [geom(n,n,"BenchTools","optional") for n in (
            "V96RightIndexedHandle","V96WidenedPlatform","RightTerminalBenchForkTrial")],
    }
    target.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"delta-map.json")
