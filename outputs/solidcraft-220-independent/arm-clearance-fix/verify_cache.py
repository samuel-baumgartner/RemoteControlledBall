"""Reopen the saved arm assembly and exercise its guarded native controls."""
import argparse
from hashlib import file_digest
import json
from math import degrees, dist
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from patch_model import PREVIEW_SHA, digest

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT.parent/"arm-styling-r3/scripts"))
from studio import Session

SHELL = "InstalledPiece292"
RIGHT_CASE = "InstalledPiece115"
RIGHT_FOREARM = "InstalledPiece044"
INPUTS = [f"{kind}{side}Input" for kind in ("Side","Pitch","Hand") for side in "LR"]
JOINTS = [f"{name}_{side}" for name in ("arm_angle","elbow_pitch","elbow_fold") for side in "lr"]
METRICS = [RIGHT_FOREARM, RIGHT_CASE, SHELL, "InstalledPiece055", "InstalledPiece140"]


def measurements(session):
    return {r["name"]:r for r in session.execute("inspect.measure", bodies=METRICS)["bodies"]}


def run(before, cached, scratch):
    if digest(before) != PREVIEW_SHA:
        raise ValueError("Unexpected original preview")
    command = ["solidcraft-cli", "bench-open", str(cached), "--max-file-size", "3GB", "--debug"]
    proc = subprocess.run(command, capture_output=True, text=True, check=True, timeout=90)
    events = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    adopted = next(row for row in events if row["step"] == "evaluate")
    mesh = next(row for row in events if row["step"] == "mesh")
    if not adopted["adopted"] or adopted["recomputed"] != 0 or mesh["bodies"] != 21:
        raise ValueError(f"Cached preview did not reopen cleanly: {adopted}, {mesh}")
    if any(row.get("error") for row in events if row["step"] == "feature"):
        raise ValueError("The cached timeline contains an error")
    with ZipFile(cached) as archive:
        manifest = json.loads(archive.read("cache/model.json"))
        with archive.open("cache/bodies.bin") as stream:
            payload = file_digest(stream,"sha256").hexdigest()
        if manifest["payload"] != payload:
            raise ValueError("Evaluated geometry checksum does not match the manifest")

    with Session(before, scratch/"before-measure.json") as session:
        stock = measurements(session)
    with Session(cached, scratch/"after-measure.json") as session:
        fixed = measurements(session)
        for n in METRICS:
            if not fixed[n]["closed"]:
                raise ValueError(f"SolidCraft reopened an open body: {n}")
        if abs(fixed[SHELL]["bbox"]["max"][0]-94.65) > .001:
            raise ValueError("Native shell does not end at the relief plane")
        budgets = json.loads((ROOT/"construction.json").read_text())
        for body, key in ((RIGHT_FOREARM,"right_forearm"),(SHELL,"right_shell")):
            removed = stock[body]["volume_mm3"]-fixed[body]["volume_mm3"]
            if abs(removed-budgets[key]["removed_volume_mm3"]) > 1.0:
                raise ValueError(f"Native material removal differs from exact trial: {body} {removed}")

        report = {}
        tests = {
            "negative both elbows": {"PitchLInput":30,"PitchRInput":30},
            "right pitch 50": {"PitchRInput": -50*47/42*91/83},
            "right shoulder +30 with pitch and fold fixed": {
                "SideRInput":210,"PitchRInput":30*91/83,"HandRInput":30},
            "limits under excessive input": {"SideRInput":360,"PitchRInput":-360,"HandRInput":-360,
                                             "SideLInput":-360,"PitchLInput":360,"HandLInput":360},
        }
        expected = {"negative both elbows": (0,0,0,0,0,0), "right pitch 50": (0,0,0,50,0,0),
                    "right shoulder +30 with pitch and fold fixed": (0,30,0,0,0,0),
                    "limits under excessive input": (-30,30,0,50,35,-35)}
        for label, commands in tests.items():
            session.execute("parameters.change", changes={n:f"{commands.get(n,0):.15g} deg" for n in INPUTS})
            info = session.execute("document.inspect", bodies=False, timeline="summary", measure=False)
            params = {r["name"]:r for r in info["params"]}
            values = [degrees(params[n]["value"]) for n in JOINTS]
            errors = [f.get("error") for f in info["timeline"] if f.get("error")]
            if errors or any(abs(a-b)>1e-8 for a,b in zip(values,expected[label],strict=True)):
                raise ValueError(f"Native guard failed: {label} {values} {errors}")
            current = measurements(session)
            report[label] = {"physical_angles_deg": dict(zip(JOINTS,values,strict=True)),
                             "forearm_centroid_travel_mm": dist(fixed[RIGHT_FOREARM]["center_of_mass"],current[RIGHT_FOREARM]["center_of_mass"])}
            print(label, report[label], flush=True)
        session.execute("parameters.change", changes={n:"0 deg" for n in INPUTS})
        if measurements(session) != fixed:
            raise ValueError("Native geometry did not return to the saved pose")
    receipt = {"cached_archive_sha256":digest(cached),"cache_payload_sha256":payload,
               "adoption":adopted,"body_count":mesh["bodies"],
               "native_shell_max_x_mm":fixed[SHELL]["bbox"]["max"][0],
               "native_material_removed_mm3": {n: stock[n]["volume_mm3"]-fixed[n]["volume_mm3"] for n in (SHELL,RIGHT_FOREARM)},
               "guard_trials":report,"exact_neutral_return":True}
    (ROOT/"native-verification.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before",type=Path)
    parser.add_argument("cached",type=Path)
    parser.add_argument("scratch",type=Path)
    args = parser.parse_args()
    run(args.before,args.cached,args.scratch)
