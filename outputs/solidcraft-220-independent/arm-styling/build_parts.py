"""Build the exterior arm solids and verify the protected faces in FreeCAD."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import FreeCAD as App
import Part

from apply import HERE, PARTS, import_for, sha256


V = App.Vector
# Source-face indices come from the pinned STEP payloads in apply.py.
CASE_EDGES = ((50, 60), (163, 149))
CASE_STATIONS = ((107.5, -0.02), (111.5, 1.5), (122.5, 1.5), (126.5, -0.02))
WRIST_CENTER_YZ = (39.8764, -69.7838)
VOLUME_TOLERANCE = 0.015  # mm³, including OCCT aggregate volume integration
STEP_TOLERANCE = 0.001  # mm³ across one STEP export and readback
KEEP_DISTANCE = 1.5  # mm from all original faces outside the exterior treatment


def solid(shape):
    if len(shape.Solids) != 1 or not shape.isClosed() or not shape.isValid():
        raise ValueError("Expected one valid closed solid")
    if len(shape.Faces) != len(shape.Solids[0].Faces):
        raise ValueError("Unexpected stray faces in the solid")
    return shape.Solids[0]


def rail_chamfer(shape, face_indices, side):
    outer, top = (shape.Faces[index - 1] for index in face_indices)
    [edge] = [edge for edge in outer.Edges if any(edge.isSame(other) for other in top.Edges)]
    start, end = sorted((vertex.Point for vertex in edge.Vertexes), key=lambda point: side * point.x)
    direction = (end - start).normalize()
    normal_outer = outer.normalAt(0, 0)
    normal_top = top.normalAt(0, 0)
    into_top = direction.cross(normal_top).normalize()
    into_outer = direction.cross(normal_outer).normalize()
    if into_top.dot(normal_outer) > 0:
        into_top = -into_top
    if into_outer.dot(normal_top) > 0:
        into_outer = -into_outer

    # Loft the cutting wedge along each rail. Negative end widths put the cutter
    # outside the solid at the endpoints and let the bevel fade back to the edge.
    sections = []
    overhang = 2.0
    for x, width in CASE_STATIONS:
        point = start + direction * ((side * x - start.x) / direction.x)
        corner = point - overhang * into_outer - overhang * into_top
        a = point + (width + overhang) * into_outer - overhang * into_top
        b = point - overhang * into_outer + (width + overhang) * into_top
        sections.append(Part.makePolygon([corner, a, b, corner]))
    return Part.makeLoft(sections, True, True)


def wrist_chamfer(side, x, outward):
    y, z = WRIST_CENTER_YZ
    # The offset cone opens over the heel. Its cut fades out before it reaches
    # the attachment lobe or the axis seat on either outer cheek of the link.
    center = V(side * x, y + 2.8, z + 0.65)
    axis = V(side * outward, 0, 0)
    points = [
        center + axis * along + V(0, radius, 0)
        for along, radius in ((-1.3, 12.95), (0.35, 11.30), (0.35, 14.5), (-1.3, 14.5))
    ]
    cone = Part.Face(Part.makePolygon([*points, points[0]])).revolve(center, axis, 360)
    rear_guard = Part.makeBox(10, 100, 100, V(side * x - 5, -58, -120))
    return cone.common(rear_guard)


def bounds(shape):
    box = shape.optimalBoundingBox()
    return [box.XMin, box.XMax, box.YMin, box.YMax, box.ZMin, box.ZMax]


def protected_gap(original, removed, exterior):
    candidate_bounds = removed.BoundBox
    candidate_bounds.enlarge(10)
    distances = [
        (removed.distToShape(face)[0], index)
        for index, face in enumerate(original.Faces, 1)
        if index not in exterior and candidate_bounds.intersect(face.BoundBox)
    ]
    distance, face = min(distances)
    if distance < KEEP_DISTANCE:
        raise ValueError(f"Only {distance:.6f} mm to protected source face {face}")
    return {"mm": distance, "source_face": face}


def build(original, side, kind, output, removed_output):
    if kind == "case":
        cutters = [rail_chamfer(original, faces, side) for faces in CASE_EDGES]
        exterior = {face for pair in CASE_EDGES for face in pair}
    else:
        cutters = [wrist_chamfer(side, 104.5, -1), wrist_chamfer(side, 122.3, 1)]
        exterior = {106, 108, 125, 126}

    removed = [solid(original.common(cutter)) for cutter in cutters]
    guards = [protected_gap(original, piece, exterior) for piece in removed]
    updated = solid(original.cut(cutters))
    all_faces = updated.Faces
    changed = {index for index, face in enumerate(original.Faces, 1)
               if not any(face.isSame(candidate) for candidate in all_faces)}
    if changed != exterior:
        raise ValueError(f"Unexpected changed source faces: {sorted(changed ^ exterior)}")

    updated.exportStep(str(output))
    checked = solid(Part.read(str(output)))

    loss = original.Volume - checked.Volume
    if abs(loss - sum(piece.Volume for piece in removed)) > VOLUME_TOLERANCE:
        raise ValueError(f"Removal does not match the approved exterior cuts: {output}")
    if abs(checked.Volume - updated.Volume) > STEP_TOLERANCE or len(checked.Faces) != len(all_faces):
        raise ValueError(f"STEP round trip changed volume or face count: {output}")
    old_bounds = bounds(updated)
    new_bounds = bounds(checked)
    if max(abs(a - b) for a, b in zip(old_bounds, new_bounds, strict=True)) > 1e-4:
        raise ValueError(f"STEP round trip changed bounding extrema: {output}")
    lo_hi = bounds(original)
    current = bounds(checked)
    if max(abs(a - b) for a, b in zip(lo_hi, current, strict=True)) > 0.02:
        raise ValueError(f"Bounding extrema shifted by more than 0.02 mm: {output}")

    Part.makeCompound(removed).exportBrep(str(removed_output))
    return {
        "closed_solid": True,
        "original_mm3": original.Volume,
        "replacement_mm3": checked.Volume,
        "removed_mm3": loss,
        "cut_volume_integration_residual_mm3": loss - sum(piece.Volume for piece in removed),
        "step_round_trip_volume_delta_mm3": checked.Volume - updated.Volume,
        "constructive_subset_of_original": True,
        "unchanged_source_faces": len(original.Faces) - len(exterior),
        "edited_source_faces": sorted(exterior),
        "nearest_other_faces": guards,
        "baseline_bounds_mm": lo_hi,
        "replacement_bounds_mm": current,
        "step_sha256": sha256(output.read_bytes()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    step_dir = HERE / "parts"
    step_dir.mkdir(exist_ok=True)
    args.scratch.mkdir(parents=True, exist_ok=True)

    report = {}
    with ZipFile(args.source) as archive, TemporaryDirectory(dir=args.scratch) as tmp:
        document = json.loads(archive.read("document.json"))
        for body, (_, label, side, kind, original_sha) in PARTS.items():
            feature = import_for(document, body)
            payload = archive.read(feature["step_blob"])
            if sha256(payload) != original_sha:
                raise ValueError(f"{body} source blob checksum mismatch")
            local = Path(tmp) / f"{body}.step"
            local.write_bytes(payload)
            result = build(solid(Part.read(str(local))), side, kind,
                           step_dir / f"{label}.step", args.scratch / f"{body}-removed.brep")
            report[body] = {"part": label, **result}
            print(body, result["removed_mm3"], "mm³ removed", flush=True)

    (HERE / "geometry-checks.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
