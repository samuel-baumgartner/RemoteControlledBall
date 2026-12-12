"""Construct and reopen small native views of the pinned V4 placements."""
from pathlib import Path
import os
import subprocess
import sys

OWN = Path(__file__).resolve().parent
V4 = OWN.parent / "solidcraft-220-v4-combined-service"
sys.path.insert(0, str(V4))
from assembly import WORK, CLI, add_move, add_param, digest, doc, live_names, metric, pack, write
from native_checks import change, grouped, open_measure

BASE = V4 / "Ø220-Combined-V4-REVIEW.sc"
CHECKPOINT = OWN / "Ø220-Combined-V5-SideR-CHECKPOINT.sc"
MOTOR = ("SideRStator", "SideRRotor")
KEEPER = ("SideRBottomKeeper", "SideRBottomKeeperM3_1", "SideRBottomKeeperM3_2")
FRAME = ("AxialRightBayFrame", "ConnectedTrialFrame", "InstalledPiece218")
GEAR = ("InstalledPiece220", "InstalledPiece224", "InstalledPiece226", "InstalledPiece067")
PINION = GEAR[0]
LOCAL = (*MOTOR, *KEEPER, *FRAME, *GEAR, "FixturePlatform", "FixtureHandle", "FixtureMandrel",
         "PitchRPart010", "PitchRPart011", "SteckOpenTray", "AxialBayBridge", "HandRPart031",
         "InstalledPiece219", "InstalledPiece215", "InstalledPiece217", "BatteryStock",
         "CNCShield1OpenTray", "V78XT60MountedDock")


def trial_controls(document):
    row = {
        "SideRTrialX": ("mm", "Signed world-X shift of the supported SideR packet."),
        "SideRTrialY": ("mm", "Signed world-Y shift of the supported SideR packet."),
        "SideRTrialZ": ("mm", "Signed world-Z shift of the supported SideR packet."),
        "SideRTrialTilt": ("deg", "Trial tilt about world Y through the indexed motor rear face."),
        "SideRRotorTrialX": ("mm", "Independent rotor extraction along its own axis before tilt."),
        "SideRPinionTrialX": ("mm", "Signed pinion displacement relative to the right chassis."),
    }
    for name, (unit, comment) in row.items():
        add_param(document, name, f"0 {unit}", unit)
        document["params"][-1]["comment"] = comment
    add_move(document, MOTOR[1:], "SideR trial | independent axial rotor extraction",
             ("SideRRotorTrialX", 0, 0))
    add_move(document, MOTOR, "SideR trial | supported escort tilt",
             angle="SideRTrialTilt", point=(6, -24.0887018289189, -26.7532137171862))
    document["features"][-1]["rotate_axis"] = [0, 1, 0]
    add_move(document, MOTOR, "SideR trial | support translation",
             ("SideRTrialX", "SideRTrialY", "SideRTrialZ"))
    add_move(document, (PINION,), "SideR trial | supported pinion axial motion", ("SideRPinionTrialX", 0, 0))


def checkpoint():
    document = doc(BASE)
    trial_controls(document)
    pack(CHECKPOINT, document, [BASE])
    assert live_names(doc(CHECKPOINT)) == live_names(doc(BASE))
    standalone = WORK / "standalone-checkpoint.sc"
    standalone.write_bytes(CHECKPOINT.read_bytes())
    command = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
               "--tmpfs", str(OWN.parent), "--bind", str(WORK), str(WORK),
               "--chdir", str(WORK), "--die-with-parent", str(CLI), "bench-open",
               str(standalone), "--parse-only"]
    result = subprocess.run(command, check=True, timeout=50, capture_output=True, text=True)
    write(WORK / "checkpoint-parse.json", {"sha256": digest(CHECKPOINT), "parse": result.stdout})


def export(model, tag, names, preset):
    folder = WORK / tag
    folder.mkdir(exist_ok=True)
    with grouped(model, tag + "-" + names[0], names) as sc:
        neutral = open_measure(sc, names)
        change(sc, preset)
        posed = metric(sc, names) if preset else neutral
        records = {}
        for name in names:
            path = folder / f"{name}.step"
            sc.execute("file.export", path=str(path), bodies=[name])
            records[name] = {"metrics": posed[name], "sha256": digest(path)}
        write(folder / ("export-" + names[0] + ".json"),
              {"source": digest(model), "parameters": preset, "bodies": records})


def readback(model):
    names = (*MOTOR, FRAME[0], PINION)
    with grouped(model, "trial-controls", names) as sc:
        home = open_measure(sc, names)
        source = {}
        with grouped(BASE, "trial-source", names) as base:
            source = open_measure(base, names)
        assert home == source
        edits = {"SideRTrialX":"-5.4 mm", "SideRTrialZ":"-3 mm", "SideRRotorTrialX":"5 mm",
                 "SideRTrialTilt":"2 deg", "SideRPinionTrialX":"4 mm"}
        change(sc, edits)
        target = WORK / "trial-reopened.sc"
        posed = metric(sc, names)
        sc.save(target)
    with grouped(target, "trial-reopen", names) as sc:
        assert metric(sc, names) == posed
        change(sc, {name: f"0 {value.split()[1]}" for name, value in edits.items()})
        assert metric(sc, names) == home
    write(WORK / "trial-readback.json", {"source": digest(model), "neutral_equal_v4": True,
                                        "reopened_pose_equal": True, "restored_equal": True,
                                        "control_values": edits, "installed": home, "trial": posed})


if __name__ == "__main__":
    action, *rest = sys.argv[1:]
    if action == "checkpoint":
        checkpoint()
    elif action == "export":
        tag, *names = rest
        export(BASE, tag, tuple(names), {})
    elif action == "pose":
        tag, preset, *names = rest
        from assembly import read
        export(BASE, tag, tuple(names), read(Path(preset)))
    elif action == "readback":
        readback(Path(rest[0]))

    elif action == "candidate-pose":
        model, tag, preset, *names = rest
        from assembly import read
        export(Path(model), tag, tuple(names), read(Path(preset)))
