"""Recheck shell collisions directly, without overlap-region cropping by the pair worker."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from collisions import Operands, located
from kinematics import Laws
from stage import INDEPENDENT, OUT, document, write
import Part

SHELL = "InstalledPiece292"
RIGHT_CASE = "InstalledPiece115"
RIGHT_FOREARM = "InstalledPiece044"


def overlap(a, b):
    shared = a.common(b)
    if not shared.Solids:
        return {"volume_mm3": 0, "verified": True}
    common = shared.optimalBoundingBox(False, False)
    outer = (a.optimalBoundingBox(False, False), b.optimalBoundingBox(False, False))
    for other in outer:
        for axis in "XYZ":
            if getattr(common, axis+"Min") < getattr(other, axis+"Min")-0.01 or getattr(common, axis+"Max") > getattr(other, axis+"Max")+0.01:
                return {"volume_mm3": shared.Volume, "verified": False,
                        "reason": "Kernel returned solid outside an operand's bounds"}
    return {"volume_mm3": shared.Volume, "verified": shared.isValid(),
            "bounds_mm": [getattr(common, a+s) for a in "XYZ" for s in ("Min", "Max")]}


def run(scratch):
    native = json.loads((OUT / "native.json").read_text())
    operands = Operands(scratch, native)
    with ZipFile(scratch / "arm-r4-full.sc") as archive:
        laws = Laws(document(archive))
    _, neutral = laws.pose()
    caps = {}
    for label in ("source", "native-export"):
        cap = Part.Shape()
        cap.importBrep(str(scratch/f"right-shell-cap-{label}.brep"))
        if not cap.isClosed() or not cap.isValid():
            raise ValueError(f"Invalid right-shell cap: {label}")
        caps[label] = cap
    report = {}

    def check(label, peer, right, sources):
        print("Direct shell witness", label, flush=True)
        commands = laws.joint_commands((0,0,0), right)
        _, moves = laws.pose(changes=commands)
        arm = located(operands.load(peer), neutral(peer), moves(peer))
        checked = {name: overlap(arm, located(caps[name], neutral(SHELL), moves(SHELL))) for name in sources}
        report[label] = {"right_joint_deg": right, "inputs_deg": commands, "part": peer, "result": checked}
        write(OUT / "shell-witness.json", report)
        print(label, checked, flush=True)
        return checked

    for angle in (0, 10, -10):
        check(f"case shoulder {angle:+g}", RIGHT_CASE, (angle,0,0), caps)
    r2 = Part.read(str(INDEPENDENT / "arm-styling-r2/parts/GArmR.step"))
    for angle in (10, -10):
        settings = laws.joint_commands((0,0,0),(angle,0,0))
        _, moves = laws.pose(changes=settings)
        report[f"case shoulder {angle:+g}"]["r2_case"] = overlap(located(r2, (), moves(RIGHT_CASE)), caps["native-export"])
    write(OUT / "shell-witness.json", report)
    for angle in (45, 50):
        check(f"forearm pitch {angle:g}", RIGHT_FOREARM, (0,angle,0), caps)
    low, high = 45., 50.
    lower = report["forearm pitch 45"]["result"]["native-export"]
    upper = report["forearm pitch 50"]["result"]["native-export"]
    if lower["verified"] and upper["verified"] and lower["volume_mm3"] < .01 <= upper["volume_mm3"]:
        while high-low > .1:
            mid = (low+high)/2
            result = check(f"forearm pitch {mid:.6f}", RIGHT_FOREARM, (0,mid,0), ("native-export",))["native-export"]
            if not result["verified"]:
                break
            if result["volume_mm3"] >= .01:
                high = mid
            else:
                low = mid
        report["0.01 mm³ forearm pitch bracket_deg"] = [low,high]
        write(OUT / "shell-witness.json", report)

    screen = json.loads((OUT / "shell-source-clearance.json").read_text())
    verified = []
    for pose in screen["poses"]:
        for row in pose["pairs"]:
            if row["status"] != "positive_overlap":
                continue
            peer, = (n for n in row["pair"] if n != SHELL)
            _, moves = laws.pose(changes=pose["motor_inputs_deg"])
            arm = located(operands.load(peer), neutral(peer), moves(peer))
            checked = {name: overlap(arm, located(cap, neutral(SHELL), moves(SHELL))) for name,cap in caps.items()}
            verified.append({"pose": pose["pose"], "pair": row["pair"], "right_joint_deg": pose["R"],
                             "shell_deg": pose["shell_deg"], "direct": checked})
    report["direct_screen_rechecks"] = verified
    write(OUT / "shell-witness.json", report)
    print(f"Directly rechecked {len(verified)} right-shell screen positives", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
