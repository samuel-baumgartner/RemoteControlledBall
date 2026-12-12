"""Land the portable bypass on the saved V4 native frame identity."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys

from side_native import (BASE, CLI, FRAME, KEEPER, MOTOR, OWN, PINION, WORK, add_move, add_param,
                    change, digest, doc, grouped, live_names, metric, open_measure, pack, write)
from assembly import Session, component, imports, next_id, project

TARGET = FRAME[0]
TOOLS = {"SideRShaftRelief": "upper-cutter.step", "SideRBackboneWeb": "upper-web.step"}
CANDIDATE = OWN / "Ø220-Combined-V5-SideR-REVIEW.sc"
V4_IDS = {"frame":281, "frame_component":279, "keeper_relief":1677, "service_in":1683, "service_drop":1684}
TRAVEL = -4.0
STAGING = {
    "SideRPinionOutboard": ("0 mm", "mm", "After supported CapR and shoulder-gear stow, draw the indexed pinion +X20 mm."),
    "SideRPinionParkY": ("0 mm", "mm", "At +X20 mm, escort the supported indexed pinion -Y50 mm."),
    "SideRServiceY": ("0 mm", "mm", "At SideRServiceDrop=55/120, travel -Y24 mm before continuing the second drop."),
    "SideRKeeperParkY": ("0 mm", "mm", "After keeper drop, carry the old keeper +Y65 mm on support."),
    "SideRKeeperScrewExtraZ": ("0 mm", "mm", "After the native -Z18 mm unfastening, lower both supported screws another 35 mm."),
    "SideRKeeperScrewParkY": ("0 mm", "mm", "After the screw drop, carry both screws into the supported +Y135 mm tray."),

}


def import_tools(assets=TOOLS, tag="side-tools"):
    target = WORK / f"{tag}.sc"
    with Session(f"new-{tag}") as sc:
        for name, filename in assets.items():
            result = sc.execute("file.insert_step", path=str(WORK / filename), name=name, flatten=True,
                                link=False, reader="cadmpeg")
            body, = result["created_bodies"]
            if body != name:
                sc.execute("body.rename", body=body, name=name)
            assert metric(sc, [name])[name]["closed"]
        sc.save(target)
    return target


def add_tools(document, donor, ids):
    imported = imports(doc(donor))
    new = []
    for name, label in (("SideRBackboneWeb", "Continuous web over the shaft corridor"),
                        ("SideRShaftRelief", "Remove lower shaft corridor from the right chassis")):
        cid = component(document, "SideR bypass | " + label, 1)
        fid, bool_id = next_id(document), next_id(document)
        ids[name] = {"tool_feature": fid, "tool_component": cid, "combine_feature": bool_id}
        new.extend((
            {**deepcopy(imported[name]), "id": fid, "component": cid},
            {"id":bool_id, "type":"combine", "name":"SideR bypass | " + label,
             "operation":"join" if name == "SideRBackboneWeb" else "cut", "target":TARGET,
             "tools":[name], "participants":["*"], "keep_tools":False, "suppressed":False},
        ))
    index = next(i for i, row in enumerate(document["features"]) if row["id"] == V4_IDS["keeper_relief"])
    document["features"][index+1:index+1] = new


def add_service(document):
    for name, (expr, unit, comment) in STAGING.items():
        add_param(document, name, expr, unit)
        document["params"][-1]["comment"] = comment
    add_move(document, (PINION,), "SideR | pull and park the indexed pinion on the fork",
             ("SideRPinionOutboard", "SideRPinionParkY", 0))
    add_move(document, MOTOR, "SideR | shift the intact motor around the parked pack",
             (0, "-SideRServiceY", 0))
    add_move(document, KEEPER[:1], "SideR | park the supported keeper",
             (0, "SideRKeeperParkY", 0))
    add_move(document, KEEPER[1:], "SideR | park both supported keeper screws",
             (0, "SideRKeeperScrewParkY", "-SideRKeeperScrewExtraZ"))
    for row in document["features"]:
        if row["id"] == V4_IDS["service_in"]:
            row["name"] = "E | support and retract intact SideR by 4 mm"
            row["translate"][0] = "SideRServiceIn * -4 mm"
        if row["id"] == V4_IDS["service_drop"]:
            row["name"] = "E | lower intact SideR through the upper web by 120 mm"
    for row in document["params"]:
        if row["name"] == "SideRServiceIn":
            row["comment"] = "With pinion supported and outboard, 1 gives the -X4 mm index release."
        if row["name"] == "SideRServiceDrop":
            row["comment"] = "Lower 55/120, then apply -Y24 mm, then continue to 1 for a total of -Z120 mm."


def build(temporary=True):
    donor = import_tools()
    document = doc(BASE)
    ids = {}
    add_tools(document, donor, ids)
    add_service(document)
    target = WORK / "native-candidate.sc" if temporary else CANDIDATE
    pack(target, document, [BASE,donor])
    assert live_names(doc(target)) == live_names(doc(BASE))
    write(WORK / "feature-ids.json", {"base":V4_IDS,"additions":ids})
    with grouped(target, "bypass-landed", (TARGET, *MOTOR, PINION, FRAME[1])) as sc:
        result = open_measure(sc, (TARGET, *MOTOR, PINION, FRAME[1]))
        sc.execute("file.export", path=str(WORK / "landed-right-frame.step"), bodies=[TARGET])
    write(WORK / "bypass-landed.json", {"archive_sha256":digest(target),"measurements":result})
    print(result[TARGET], flush=True)


if __name__ == "__main__":
    build(temporary="--save" not in sys.argv[1:])
