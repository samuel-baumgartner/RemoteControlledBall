"""Measure pose intersections between locally exported, checked STEP solids."""
import argparse
from collections import Counter
from itertools import islice, product
import json
from math import dist, isclose, sqrt
from pathlib import Path
from zipfile import ZipFile

import FreeCAD as App
import Part

from collision_plan import FRAME, pair_set, plan
from kinematics import ANGLE_NAMES, CASES, FOREARMS, LINKS, Laws, transform
from parallel_collision import check_pairs
from stage import OUT, digest, document, write

POSITIVE_MM3 = 2e-6
RIGHT_SHELL = "InstalledPiece292"
RIGHT_SHELL_CROP_X = 13.5


class Operands:
    def __init__(self, scratch, native):
        self.scratch = scratch
        self.measurements = dict(native.get("operating_metrics", {}))
        self.exports = {name: (directory, export) for directory, rows in native["exports"].items()
                        if directory in ("neutral", "frame") for name, export in rows.items()}
        self.shapes, self.rejected, self.fidelity = {}, {}, {}

    def load(self, name):
        if name in self.shapes or name in self.rejected:
            return self.shapes.get(name)
        if name not in self.exports:
            self.rejected[name] = "Native pose did not export this operand"
            return None
        pose, export = self.exports[name]
        try:
            path = self.scratch / pose / export["file"]
            if digest(path) != export["sha256"]:
                raise ValueError("Exported STEP checksum changed")
            print(f"Reading STEP {name}", flush=True)
            shape = Part.read(str(path))
            solids = shape.Solids
            if not solids or any(not s.isClosed() for s in solids):
                raise ValueError("STEP did not reopen as closed solids")
            if name in {*CASES.values(), *LINKS.values(), *FOREARMS.values()} and any(not s.isValid() for s in solids):
                raise ValueError("Arm STEP solid is invalid")
            shape = solids[0] if len(solids) == 1 else Part.makeCompound(solids)
            ref = self.measurements.get(name)
            if ref and ref.get("center_of_mass") and ref.get("volume_mm3"):
                displacement = dist(tuple(shape.CenterOfMass), ref["center_of_mass"])
                if displacement > 0.05 or not isclose(shape.Volume, ref["volume_mm3"], rel_tol=0.002, abs_tol=0.02):
                    raise ValueError(f"STEP fidelity check failed (centroid difference {displacement:.6g} mm)")
                self.fidelity[name] = {"centroid_error_mm": displacement, "volume_error_mm3": shape.Volume-ref["volume_mm3"]}
            self.shapes[name] = shape
        except (KeyError, OSError, RuntimeError, ValueError) as error:
            self.rejected[name] = export.get("error", str(error))
        return self.shapes.get(name)


def located(shape, before, after):
    if before == after:
        return shape
    result = shape.copy()
    prefix = 0
    for a, b in zip(before, after):
        if a != b:
            break
        prefix += 1
    for _, pivot, axis, angle, shift in reversed(before[prefix:]):
        if any(shift):
            result.translate(App.Vector(*(-value for value in shift)))
        if angle:
            result.rotate(App.Vector(*pivot), App.Vector(*axis), -angle)
    for _, pivot, axis, angle, shift in after[prefix:]:
        if angle:
            result.rotate(App.Vector(*pivot), App.Vector(*axis), angle)
        if any(shift):
            result.translate(App.Vector(*shift))
    return result


def bbox_gap(first, second):
    a, b = first.BoundBox, second.BoundBox
    return sqrt(sum(max(getattr(a, d+"Min")-getattr(b, d+"Max"),
                        getattr(b, d+"Min")-getattr(a, d+"Max"), 0)**2 for d in "XYZ"))


def moved_bounds(measurement, before, after):
    if not measurement or not measurement.get("closed"):
        return None
    bbox = measurement["bbox"]
    points = [transform(corner, before, after) for corner in product(*zip(bbox["min"], bbox["max"], strict=True))]
    return tuple((min(axis), max(axis)) for axis in zip(*points, strict=True))


def bounds_gap(aa, bb):
    return sqrt(sum(max(a0-b1, b0-a1, 0)**2 for (a0,a1), (b0,b1) in zip(aa, bb, strict=True)))


def measure(shapes, pairs):
    if not pairs:
        return []
    try:
        return check_pairs(shapes, pairs, workers=2, log=lambda _: None)
    except (RuntimeError, TimeoutError, ValueError) as error:
        if len(pairs) == 1:
            return [str(error)]
        middle = len(pairs)//2
        return measure(shapes, pairs[:middle]) + measure(shapes, pairs[middle:])


def checks(operands, old_moves, new_moves, pairs, threads, mesh, pair_cache):
    occurrences, boxes = {}, {}
    records, pending = [], []
    for a, b in pair_set(pairs):
        row = {"pair": [a, b]}
        key = (a, b, new_moves(a), new_moves(b))
        if key in pair_cache:
            records.append(dict(pair_cache[key]))
            continue
        records.append(row)
        pair_cache[key] = row
        for name in (a, b):
            if name not in boxes:
                boxes[name] = moved_bounds(operands.measurements.get(name), old_moves(name), new_moves(name))
        if boxes[a] is not None and boxes[b] is not None:
            gap = bounds_gap(boxes[a], boxes[b])
            if gap > 1e-5:
                row.update(status="separated_by_bounds", gap_lower_bound_mm=gap)
                continue
        shapes = {name: operands.load(name) for name in (a, b)}
        missing = {name for name, shape in shapes.items() if shape is None}
        if missing:
            row.update(status="open_operand_unavailable", missing=sorted(missing))
            continue
        for name in (a, b):
            if name not in occurrences:
                occurrences[name] = located(shapes[name], old_moves(name), new_moves(name))
        first, second = occurrences[a], occurrences[b]
        gap = bbox_gap(first, second)
        if gap > 1e-6:
            row.update(status="separated_by_bounds", gap_lower_bound_mm=gap)
            continue
        pending.append((a, b, row))
    results = measure(occurrences, [(a, b) for a, b, _ in pending])
    for (a, b, row), result in zip(pending, results, strict=True):
        if isinstance(result, str):
            row.update(status="open_kernel_error", error=result)
        elif result.volume <= POSITIVE_MM3:
            row.update(status="no_positive_volume", overlap_mm3=result.volume)
        else:
            pair = frozenset((a, b))
            # The historical exact replay specifies 2.17948 mm³ per stock cap-screw thread envelope.
            thread_geometry = pair in threads and abs(result.volume-2.17948) < 0.01
            status = "nominal_thread_engagement" if thread_geometry else ("mesh_overlap_to_classify" if pair in mesh else "positive_overlap")
            row.update(status=status, overlap_mm3=result.volume, bounds_mm=result.bounds)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--limit", type=int)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--frame", action="store_true", help="Run only the separately exported full chassis peers")
    scope.add_argument("--right-shell-cap", action="store_true", help="Check the validated right-shell cap where it covers the moving arms")
    scope.add_argument("--archived-frame", action="store_true", help="Bound the cut chassis by its uncut source STEP")
    args = parser.parse_args()
    native = json.loads((OUT / "native.json").read_text())
    candidate = args.scratch / "arm-r4-full.sc"
    with ZipFile(candidate) as archive:
        doc = document(archive)
    plans, threads, mesh = plan(doc)
    if args.frame:
        native_frame = json.loads((OUT / "frame-native.json").read_text())
        native["exports"].update(native_frame["exports"])
        native["operating_metrics"].update(native_frame["operating_metrics"])
        plans = [(pose, [pair for pair in pairs if FRAME in pair]) for pose, pairs in plans]
        plans = [(pose, pairs) for pose, pairs in plans if pairs]
    operands = Operands(args.scratch, native)
    laws = Laws(doc)
    values, neutral_moves = laws.pose()
    neutral_angles = {name: values(name) for name in ANGLE_NAMES}
    report = {"candidate_sha256": digest(candidate), "host": native["host"],
              "method": "Native neutral world-frame STEP bodies; retained archive rigid moves; FreeCAD exact common volume and conservative AABB exclusion. Samples only.",
              "neutral_operating_inputs_deg": neutral_angles, "export_rejections": operands.rejected,
              "verified_export_fidelity": operands.fidelity,
              "positive_volume_threshold_mm3": POSITIVE_MM3, "planned_poses": len(plans), "poses": []}
    lossless = OUT / ("frame-clearance.json" if args.frame else "clearance.json")
    if args.right_shell_cap:
        with ZipFile(candidate) as archive:
            feature, = [f for f in doc["features"] if f.get("body_names") == [RIGHT_SHELL]]
            source = args.scratch / "shell-right-archived.step"
            source.write_bytes(archive.read(feature["step_blob"]))
        start, exported = operands.exports[RIGHT_SHELL]
        exported_path = args.scratch / start / exported["file"]
        if digest(exported_path) != exported["sha256"]:
            raise ValueError("Right shell STEP export checksum changed")
        crop = Part.makeBox(107, 240, 240, App.Vector(RIGHT_SHELL_CROP_X, -120, -120))

        def read_cap(path, moves):
            shape = located(Part.read(str(path)), (), moves)
            clipped = shape.common(crop)
            cap, = clipped.Solids
            if not cap.isClosed() or not cap.isValid():
                raise ValueError(f"Invalid right shell cap cropped from {path}")
            return cap

        stock_cap = read_cap(source, neutral_moves(RIGHT_SHELL))
        export_cap = read_cap(exported_path, ())
        cap_delta = abs(stock_cap.Volume-export_cap.Volume)
        if cap_delta > 0.01 or len(stock_cap.Faces) != len(export_cap.Faces):
            raise ValueError("Archived and native right-shell caps do not agree")
        stock_cap.exportBrep(str(args.scratch / "right-shell-cap-source.brep"))
        export_cap.exportBrep(str(args.scratch / "right-shell-cap-native-export.brep"))
        operands.shapes[RIGHT_SHELL] = export_cap
        operands.measurements.pop(RIGHT_SHELL)
        report["method"] = "Exact valid cap of the native world-space right-shell STEP, corroborated by the archived STEP cap. Zero is only credited if the entire paired arm body lies on the retained side of the cut."
        report["shell"] = {"archived_step_sha256": digest(source), "native_export_sha256": exported["sha256"],
                           "crop_world_x_mm": RIGHT_SHELL_CROP_X, "archived_cap_volume_mm3": stock_cap.Volume,
                           "native_export_cap_volume_mm3": export_cap.Volume, "cap_volume_delta_mm3": cap_delta,
                           "cap_faces": len(export_cap.Faces)}
        plans = [(pose, [pair for pair in pairs if RIGHT_SHELL in pair]) for pose, pairs in plans]
        plans = [(pose, pairs) for pose, pairs in plans if pairs]
        lossless = OUT / "shell-source-clearance.json"
    if args.archived_frame:
        with ZipFile(candidate) as archive:
            feature, = [f for f in doc["features"] if f.get("body_names") == [FRAME] and f["type"] == "import"]
            operations = [f for f in doc["features"] if f.get("target") == FRAME]
            if not operations or any(f["type"] != "combine" or f.get("operation") != "cut" for f in operations):
                raise ValueError("The uncut frame is not a conservative bound of the final chassis")
            source = args.scratch / "uncut-chassis.step"
            source.write_bytes(archive.read(feature["step_blob"]))
        shape = Part.read(str(source))
        if not shape.Solids or any(not s.isClosed() for s in shape.Solids):
            raise ValueError("Uncut chassis did not reopen as closed solid geometry")
        operands.shapes[FRAME] = located(shape.Solids[0] if len(shape.Solids) == 1 else shape, (), neutral_moves(FRAME))
        report["method"] = "Uncut source chassis bounds the current cut-only chassis. A clear point excludes chassis collision; overlap with the uncut shape remains unresolved."
        report["chassis"] = {"step_sha256": digest(source), "subtractive_feature_ids": [f["id"] for f in operations]}
        plans = [(pose, [pair for pair in pairs if FRAME in pair]) for pose, pairs in plans]
        plans = [(pose, pairs) for pose, pairs in plans if pairs]
        lossless = OUT / "frame-superset-clearance.json"
    report["planned_poses"] = len(plans)
    pair_cache = {}
    for pose, pairs in islice(plans, args.limit):
        commands = laws.joint_commands(pose["L"], pose["R"], pose["shell_deg"], pose["ws_deg"])
        _, moves = laws.pose(changes=commands)
        print(f"Checking {pose['pose']}", flush=True)
        rows = checks(operands, neutral_moves, moves, pairs, threads, mesh, pair_cache)
        if args.archived_frame:
            for row in rows:
                if row["status"] == "positive_overlap":
                    row["status"] = "open_uncut_chassis_overlap"
        if args.right_shell_cap:
            before, after = neutral_moves(RIGHT_SHELL), moves(RIGHT_SHELL)
            plane = [transform(p, before, after)[0] for p in
                     ((RIGHT_SHELL_CROP_X,0,0),(RIGHT_SHELL_CROP_X,1,0),
                      (RIGHT_SHELL_CROP_X,0,1),(RIGHT_SHELL_CROP_X+1,0,0))]
            plane_ok = max(abs(plane[i]-plane[0]) for i in (1,2)) < 1e-8 and abs(plane[3]-plane[0]-1) < 1e-8
            for row in rows:
                peer, = (n for n in row["pair"] if n != RIGHT_SHELL)
                bbox = moved_bounds(operands.measurements.get(peer), neutral_moves(peer), moves(peer))
                margin = bbox[0][0]-plane[0] if plane_ok and bbox is not None else None
                row["arm_to_crop_plane_lower_bound_mm"] = margin
                if (margin is None or margin <= 0.00001) and row["status"] in ("separated_by_bounds", "no_positive_volume"):
                    row["status"] = "open_crosses_right_shell_crop"
        counts = dict(Counter(row["status"] for row in rows))
        report["poses"].append({**pose, "motor_inputs_deg": commands, "counts": counts, "pairs": rows})
        report["loaded_operands"] = sorted(operands.shapes)
        write(lossless, report)
        print(pose["pose"], counts, flush=True)


if __name__ == "__main__":
    main()
