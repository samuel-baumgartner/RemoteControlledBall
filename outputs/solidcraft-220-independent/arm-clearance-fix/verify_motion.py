"""Replay the prior pose grid against the repaired source geometry."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import FreeCAD as App
import Part

from patch_model import FULL_SHA, PREVIEW_SHA, digest, model

ROOT = Path(__file__).resolve().parent
AUDIT = ROOT.parent / "arm-motion-r4"
sys.dont_write_bytecode = True
sys.path.insert(0, str(AUDIT))
from collision_plan import plan
from kinematics import CASES, FOREARMS, LINKS, Laws, SHELLS

V = App.Vector
RIGHT_SHELL, LEFT_SHELL = SHELLS[1], SHELLS[0]
SUPPORTS = ("InstalledPiece001", "ShoulderRCouplingKey", "ShoulderLCouplingKey")
ARM_BODIES = set(CASES.values()) | set(FOREARMS.values()) | set(LINKS.values()) | set(SUPPORTS)
GUARDED_JOINTS = ("arm_angle", "elbow_pitch", "elbow_fold")
POSITIVE = 0.001


def rigid(shape, moves):
    result = shape.copy()
    for _, point, axis, angle, shift in moves:
        if angle:
            result.rotate(V(*point), V(*axis), angle)
        if any(shift):
            result.translate(V(*shift))
    return result


def open_brep(path):
    result = Part.Shape()
    result.importBrep(str(path))
    if not result.isClosed() or not result.isValid() or len(result.Solids) != 1:
        raise ValueError(f"Incorrect shape: {path}")
    return result.Solids[0]


def load_parts(preview, parts, scratch):
    shapes = {RIGHT_SHELL: open_brep(scratch/"relieved-cap.brep")}
    with ZipFile(preview) as archive:
        doc = model(archive)
        for body in sorted((ARM_BODIES | {LEFT_SHELL}) - {FOREARMS["R"]}):
            feature, = [f for f in doc["features"] if f["type"] == "import" and f["body_names"] == [body]]
            path = scratch/(body+"-verification.step")
            path.write_bytes(archive.read(feature["step_blob"]))
            source = Part.read(str(path))
            if body == LEFT_SHELL:
                # Use the exact polar operand. Any query that reaches past the
                # crop is recorded open instead of crediting clearance.
                source = source.common(Part.makeBox(106.5,240,240,V(-120,-120,-120)))
            shape, = source.Solids
            if not shape.isClosed() or not shape.isValid():
                raise ValueError(f"Invalid imported solid: {body}")
            shapes[body] = shape
    right, = Part.read(str(parts/"RightForearm.step")).Solids
    shapes[FOREARMS["R"]] = right
    return shapes


def joint_angles(laws, commands):
    value, moves = laws.pose(changes=commands)
    angles = {side: [value(f"{name}_{side.lower()}") for name in GUARDED_JOINTS] for side in "LR"}
    for shoulder, pitch, fold in angles.values():
        if not (-30-1e-9 <= shoulder <= 30+1e-9 and -1e-9 <= pitch <= 50+1e-9 and -35-1e-9 <= fold <= 35+1e-9):
            raise ValueError(f"Motion guard failed: {angles}")
    return angles, moves


def run(source, preview, repaired, parts, scratch):
    if digest(source) != FULL_SHA or digest(preview) != PREVIEW_SHA:
        raise ValueError("Inputs do not match the audited files")
    with ZipFile(source) as archive, ZipFile(repaired) as candidate:
        base_doc, fixed_doc = model(archive), model(candidate)
    original, guarded = Laws(base_doc), Laws(fixed_doc)
    results, cached_pairs = {}, {}
    shapes = load_parts(preview, parts, scratch)
    pairs_to_check = sorted({tuple(sorted((arm, shell))) for arm,shell in product(ARM_BODIES, SHELLS)} |
                            {tuple(sorted((CASES[s], body))) for s in "LR" for body in (LINKS[s], FOREARMS[s])})

    def check(label, commands):
        angles, moves = joint_angles(guarded, commands)
        positions = {}

        def world(name):
            if name not in positions:
                positions[name] = rigid(shapes[name], moves(name))
            return positions[name]

        rows = {}
        for a,b in pairs_to_check:
            key = a,b,moves(a),moves(b)
            if key not in cached_pairs:
                left, right = world(a), world(b)
                margin = None
                if RIGHT_SHELL in (a,b):
                    arm = left if b == RIGHT_SHELL else right
                    cap = right if b == RIGHT_SHELL else left
                    if arm.BoundBox.XMax < -12.001:
                        cached_pairs[key] = {"overlap_mm3": 0, "bounded_right_shell_x": True}
                        rows[f"{a}/{b}"] = cached_pairs[key]
                        continue
                    if arm.BoundBox.XMin < cap.BoundBox.XMin - 0.0001:
                        cached_pairs[key] = {"open": "This arm reaches beyond the exact shell-cap crop."}
                        rows[f"{a}/{b}"] = cached_pairs[key]
                        continue
                    if RIGHT_SHELL in (a,b) and CASES["R"] in (a,b):
                        margin = arm.optimalBoundingBox(False,False).XMin-cap.optimalBoundingBox(False,False).XMax
                if LEFT_SHELL in (a,b):
                    arm = left if b == LEFT_SHELL else right
                    cap = right if b == LEFT_SHELL else left
                    if arm.BoundBox.XMin > 0:
                        cached_pairs[key] = {"overlap_mm3": 0, "bounded_left_shell_x": True}
                        rows[f"{a}/{b}"] = cached_pairs[key]
                        continue
                    if arm.BoundBox.XMax > cap.BoundBox.XMax + 0.0001:
                        cached_pairs[key] = {"open": "This arm reaches beyond the exact left shell-cap crop."}
                        rows[f"{a}/{b}"] = cached_pairs[key]
                        continue
                if not left.BoundBox.intersect(right.BoundBox):
                    common = 0.0
                else:
                    solid = left.common(right)
                    if solid.Solids and not solid.isValid():
                        cached_pairs[key] = {"open": "Boolean common is invalid."}
                        rows[f"{a}/{b}"] = cached_pairs[key]
                        continue
                    common = solid.Volume if solid.Solids else 0.0
                row = {"overlap_mm3": common}
                if margin is not None:
                    row["axial_gap_mm"] = margin
                cached_pairs[key] = row
            rows[f"{a}/{b}"] = cached_pairs[key]
        results[label] = {"requested_motor_deg": commands, "guarded_physical_deg": angles, "pairs": rows}
        unexpected = [(n,r) for n,r in rows.items() if r.get("overlap_mm3",0) >= POSITIVE]
        print(label, "hits",unexpected, "open",sum("open" in r for r in rows.values()), flush=True)

    for item, _ in plan(base_doc)[0]:
        check(item["pose"], original.joint_commands(item["L"],item["R"],item["shell_deg"],item["ws_deg"]))
    for pitch,fold in product((48,49,50),(-15,-10,-5,0,5,10,15)):
        check(f"dense right elbow {pitch}/{fold}", original.joint_commands((0,0,0),(0,pitch,fold)))
    for side in "LR":
        check(f"negative pitch blocked {side}", {**original.joint_commands((0,0,0),(0,0,0)), f"Pitch{side}Input":30})
        check(f"excess commands blocked {side}", {**original.joint_commands((0,0,0),(0,0,0)),
                                                   f"Pitch{side}Input":-360,f"Side{side}Input":360,f"Hand{side}Input":-360})

    decisive = results["R physical pitch 50"]
    _, moves = joint_angles(guarded, decisive["requested_motor_deg"])
    forearm = rigid(shapes[FOREARMS["R"]],moves(FOREARMS["R"]))
    shell = rigid(shapes[RIGHT_SHELL],moves(RIGHT_SHELL))
    gap = forearm.distToShape(shell)[0]
    counts = Counter("open" if "open" in r else "intersection" if r["overlap_mm3"] >= POSITIVE else "no_positive_overlap"
                     for p in results.values() for r in p["pairs"].values())
    report = {"model_sha256":digest(repaired),"source_sha256":FULL_SHA,"tested_pairs":pairs_to_check,
              "penetration_threshold_mm3":POSITIVE,"counts":dict(counts),"poses":results,
              "right_forearm_shell_gap_at_50_deg_mm":gap,
              "right_housing_shell_axial_gap_mm": results["neutral"]["pairs"][f"{CASES['R']}/{RIGHT_SHELL}"]["axial_gap_mm"]}
    (ROOT/"motion-verification.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Finished",len(results),dict(counts),"gap at 50°",gap,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path)
    parser.add_argument("preview",type=Path)
    parser.add_argument("patched",type=Path)
    parser.add_argument("parts",type=Path)
    parser.add_argument("scratch",type=Path)
    args=parser.parse_args()
    run(args.base,args.preview,args.patched,args.parts,args.scratch)
