"""Exercise G and H from the separate Stage E terminal condition and reverse."""
from pathlib import Path
import sys

from merge import EXTERIOR, OWN, V4, WORK, build, digest, doc, write
from native_proof import (
    BATTERY, CASE, DOCK, EXT, FIXED, FORK, FRAME, MODEL, PACKET, RIGHT_FRAME,
    SHELLS, STECK, STEPDOWN, WIRES, exact, transfer,
)
from native_checks import change, grouped, open_measure
sys.path.insert(0, str(V4))
from service_replay import CONVERTER_OUT, STEPS_OUT, home_controls
from assembly import limit, metric

H_STAGED = {**STEPS_OUT, **CONVERTER_OUT}
H_END = {"WSClampBackoff": "3.6 mm", "WSPull": "110 mm"}
G_TRAY = ("StepdownOpenTray", "StepdownKeeper", "StepdownKeeperScrew", "StepdownKeeperScrew001")
G_STOCK = ("StepdownStock",)
G_MOUNTS = ("StepdownMountScrew", "StepdownMountScrew001")
G_GUIDE = tuple(n for n in WIRES if n.startswith("Converter "))
G_NEIGHBORS = ("HandRPart002", "InstalledPiece181", "SteckOpenTray", "SteckStock")
G_CHECK_WIRES = tuple(n for n in G_GUIDE if int(n.split()[-1]) >= 11)
D_ESCORT = tuple(n for n in WIRES if n.startswith("Pack ")) + (
    "BatteryStock", "InstalledV79V78BatterySaddle", "V78XT60Female",
    "FemaleEastJaw", "FemaleWestJaw", "FemaleGuideBearing", "FemaleOpposedThreadSpindle",
    "Balance_arc", "Balance_plug", "Balance_sleeve", "Balance_straight",
)
D_FIXED = (CASE, "InstalledPiece327", "InstalledPiece181", "WSAxialClamp",
           "WSServiceSpindle", "RightBatteryOffsetNut", "BatteryMountScrew", "BatteryMountScrew001")

G_STEPS = (
    ("release converter mounts", {"ConverterMountService": "1"}, G_MOUNTS),
    ("board +Y12", {"ConverterBoardService": ".2"}, G_STOCK),
    ("board +Y30", {"ConverterBoardService": ".5"}, G_STOCK),
    ("board +Y60", {"ConverterBoardService": "1"}, G_STOCK),
    ("tray +Z6", {"ConverterTrayLift": ".075"}, G_TRAY),
    ("tray +Y2.2 at +Z6", {"ConverterTrayDogleg": "1"}, G_TRAY),
    ("tray +Z16", {"ConverterTrayLift": ".2"}, G_TRAY),
    ("tray +Z40", {"ConverterTrayLift": ".5"}, G_TRAY),
    ("tray +Z80", {"ConverterTrayLift": "1"}, G_TRAY),
)
H_STEPS = (
    ("clamp +Y1", {"WSClampBackoff": "1 mm"}, ("WSAxialClamp",)),
    ("clamp +Y3.6", {"WSClampBackoff": "3.6 mm"}, ("WSAxialClamp",)),
    *((f"packet +Y{y}", {"WSPull": f"{y} mm"}, PACKET) for y in (2, 8, 25, 55, 110)),
    ("fork +Z12", {"WSForkLift": "12 mm"}, FORK),
    ("lifted fork +Y48", {"WSForkEscort": "48 mm"}, FORK),
)


def active_controls(model, changes):
    return {k: v for k, v in changes.items() if k in home_controls(model, changes)}


def chain(model, label, preset, steps, moving, peers):
    names = tuple(dict.fromkeys((*moving, *peers)))
    out = {"actual_archive_sha256": digest(model), "prerequisite_poses": preset,
           "prerequisite_condition": "Counterfactual staged terminal beyond the measured Stage E stop.",
           "members": names, "forward_reverse": []}
    target = WORK / f"{label}.json"
    with grouped(model, label, names) as sc:
        open_measure(sc, names)
        applied = home_controls(model, {k for _, update, _ in steps for k in update})
        change(sc, active_controls(model, preset))
        staged = metric(sc, names)
        reverse = []
        for title, changes, moved in steps:
            reverse.append(("reverse " + title, {k: applied[k] for k in changes}, moved))
            applied.update(changes)
        for title, changes, active in (*steps, *reversed(reverse)):
            change(sc, changes)
            measured = metric(sc, active)
            result = exact(sc, active, peers)
            out["forward_reverse"].append({"name": title, "changes": changes, "pairs": result,
                "centroids_mm": {n: m["center_of_mass"] for n, m in measured.items()}})
            write(target, out)
        out["staged_restored"] = metric(sc, names) == staged
        assert out["staged_restored"]
    write(target, out)


def downstream(model):
    sides = tuple(dict.fromkeys((*G_NEIGHBORS, *G_CHECK_WIRES)))
    chain(model, "G-tray-and-board", STEPS_OUT, G_STEPS, (*G_TRAY,*G_STOCK,*G_MOUNTS), sides)
    body = ("StepdownStock", "StepdownOpenTray", "SteckOpenTray", "SteckStock",
            "V78XT60MountedDock", "BatteryStock", "InstalledV79V78BatterySaddle",
            "RightBatteryOffsetNut")
    chain(model, "H-staged-native", H_STAGED, H_STEPS, PACKET, body)
    chain(model, "H-staged-native-shells", H_STAGED, H_STEPS[:7], PACKET,
          (*SHELLS, "V78XT60Male", "Converter A section 13", "Converter B section 13"))


def stage_exports(model):
    transfer(EXT, "D-escorted", D_ESCORT, {
        "PackEscort": "65 mm", "FemaleAxialUnplug": "5 mm", "FemaleTilt": "-20 deg",
        "FemaleGripRetract": "0 mm", "MaleGripRetract": "35 mm",
        "Shield2Withdraw": "42 mm", "Shield2Stow": "90 mm",
        "PackScrewWithdraw": "25 mm",
    })
    transfer(model, "H-staged", (*BATTERY, *SHELLS, *STECK, *STEPDOWN, *DOCK,
                                "CNCShield1OpenTray", "InstalledV79V78LowerShieldTray",
                                "SideRStator", "SideRRotor", "HandRPart002",
                                "Converter A section 13", "Converter B section 13"),
             H_STAGED)
    transfer(model, "G-staged", (*STEPDOWN, *G_NEIGHBORS, *G_CHECK_WIRES), STEPS_OUT)


def archive(frame, target):
    # Start with the two-shell visible exterior document while retaining its
    # connector and stow state. Set the downstream checklist for this pose.
    override = {**H_STAGED, **H_END}
    available = {p["name"] for p in doc(EXTERIOR)["params"]}
    chosen = {k: v for k, v in override.items() if k in available}
    report = build(EXTERIOR, target, "conditional H, indexed packet withdrawn",
                   stage=chosen, frame_archive=frame)
    write(WORK / "staged-H-archive.json", report)


if __name__ == "__main__":
    limit(2350)
    task = sys.argv[1]
    if task == "native":
        downstream(MODEL)
    elif task == "exports":
        stage_exports(MODEL)
    elif task == "archive":
        target = Path(sys.argv[3]) if len(sys.argv) == 4 else OWN / "Ø220-Combined-V5-STAGED-H.sc"
        archive(Path(sys.argv[2]), target)
    else:
        raise SystemExit(task)
