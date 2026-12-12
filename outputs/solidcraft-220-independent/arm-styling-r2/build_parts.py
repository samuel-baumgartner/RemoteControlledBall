"""Machine mirrored sculpted carrier rails from the verified arm preview STEP solids."""
import argparse
import json
from hashlib import sha256
from math import sqrt
from pathlib import Path
from zipfile import ZipFile

import FreeCAD as App
import Part

V = App.Vector
INPUT_SHA256 = "e57f4a61471cd811c220e6d747abd44565ea58f25bba3189e4f20e5c0e2c911d"
# Source face numbers, as read by FreeCAD/OCCT. Only these exterior faces may change.
EXTERIOR = {
    "115": {10, 15, 29, 39, 50, 51, 52, 86, 87, 89, 90, 95, 96, 98, 151, 158, 168, 169, 170},
    "140": {8, 21, 31, 32, 56, 57, 61, 62, 72, 73, 75, 105, 106, 107, 138, 146, 156, 157, 158},
}
MIN_WALL = 1.2
STEP_TOLERANCE = 1e-5

# Face pairs are the upper and outboard planes in the pinned input STEP solids.
RAILS = {"115": ((39, 15), (95, 98)), "140": ((31, 32), (72, 73))}
# X, radius across the outward rail face, radius down its side. All in mm.
RAIL_PROFILE = ((104, 0.12, 0.10), (107, 2.2, 1.7), (112, 4.05, 2.45),
                (117, 4.25, 2.15), (121, 3.45, 1.3), (124, 2.05, 0.54),
                (126.5, 0.89, 0.24), (128.5, 0.08, 0.07))


def check_solid(shape):
    if len(shape.Solids) != 1 or not shape.isClosed() or not shape.isValid():
        raise ValueError("Expected one valid closed solid")
    [solid] = shape.Solids
    if len(solid.Faces) != len(shape.Faces):
        raise ValueError("Unexpected loose faces")
    return solid


def rounded_section(origin, u, v, width, depth, offset=0.012):
    """Quarter-ellipse cut with a small extension past each source plane."""
    def point(a, b):
        return origin + u * a + v * b

    curve = Part.BSplineCurve()
    start = point(-offset, depth - offset)
    finish = point(width - offset, -offset)
    curve.buildFromPolesMultsKnots(
        [start, point(width - offset, depth - offset), finish],
        [3, 3], [0.0, 1.0], False, 2, [1.0, sqrt(0.5), 1.0], True,
    )
    outer = [finish, point(width - offset, -2), point(-2, -2),
             point(-2, depth - offset), start]
    return Part.Wire([curve.toShape(), *(Part.makeLine(a, b) for a, b in zip(outer, outer[1:]))])


def rail(shape, indices, side):
    crown, flank = (shape.Faces[index - 1] for index in indices)
    n, m = crown.normalAt(0, 0), flank.normalAt(0, 0)
    direction = n.cross(m).normalize()
    if direction.x * side < 0:
        direction = -direction
    # Exact intersection of the two source planes, followed by the straight rail.
    d, e = n.dot(crown.CenterOfMass), m.dot(flank.CenterOfMass)
    origin = (m.cross(direction) * d + direction.cross(n) * e) / n.cross(m).dot(direction)
    u = direction.cross(n).normalize()
    v = direction.cross(m).normalize()
    if u.dot(m) > 0:
        u = -u
    if v.dot(n) > 0:
        v = -v

    sections = [rounded_section(origin + direction * ((side * x - origin.x) / direction.x),
                                u, v, width, depth)
                for x, width, depth in RAIL_PROFILE]
    return check_solid(Part.makeLoft(sections, True, False, False, 3))


def wing(side, flank, longitudinal, u, v, *, x, y, z, radius_y, radius_z, length):
    corner = V(side * x, 0, 0) + u * (flank * y) + v * z
    wire = rounded_section(corner, -flank * u, -v, radius_y, radius_z)
    return check_solid(Part.Face(wire).extrude(longitudinal * (side * length)))


def inspect_change(shape, cutter):
    removed = shape.common(cutter)
    survivor = check_solid(shape.cut(cutter))
    unchanged = {i for i, f in enumerate(shape.Faces, 1)
                 if any(f.isSame(new) for new in survivor.Faces)}
    edited = set(range(1, len(shape.Faces) + 1)) - unchanged
    near = []
    neighborhood = removed.BoundBox
    neighborhood.enlarge(5)
    for i in unchanged:
        f = shape.Faces[i-1]
        if neighborhood.intersect(f.BoundBox):
            near.append((round(removed.distToShape(f)[0], 5), i, type(f.Surface).__name__))
    return survivor, removed, sorted(edited), sorted(near)


def face_bounds(face):
    box = face.BoundBox
    return (box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax)


def face_matches(source, target):
    if type(source.Surface) is not type(target.Surface):
        return False
    if abs(source.Area - target.Area) > max(1e-5, source.Area * 1e-6):
        return False
    if (source.CenterOfMass - target.CenterOfMass).Length > STEP_TOLERANCE:
        return False
    if any(abs(a - b) > STEP_TOLERANCE for a, b in zip(face_bounds(source), face_bounds(target))):
        return False
    for a, b in ((source, target), (target, source)):
        mesh, _ = a.tessellate(0.08)
        points = [vertex.Point for vertex in a.Vertexes]
        points.extend(edge.valueAt((edge.FirstParameter + edge.LastParameter) / 2) for edge in a.Edges)
        points.extend(mesh[::max(1, len(mesh) // 16)])
        if any(b.distToShape(Part.Vertex(point))[0] > STEP_TOLERANCE for point in points):
            return False
    return True


def build(shape, name, scratch):
    side = 1 if name == "115" else -1
    longitudinal = V(1, 0, 0)
    flank = shape.Faces[RAILS[name][0][1] - 1].normalAt(0, 0)
    u = V(0, flank.y, flank.z).normalize()
    v = longitudinal.cross(u)
    cuts = {f"rail_{k}": rail(shape, pair, side) for k, pair in enumerate(RAILS[name])}
    for sign in (-1, 1):
        cuts[f"shoulder_{sign}"] = wing(
            side, sign, longitudinal, u, v, x=98.8, y=21, z=-10,
            radius_y=10.5, radius_z=8.8, length=3.9,
        )

    receipts = {}
    for label, cutter in cuts.items():
        _, removed, edited, near = inspect_change(shape, cutter)
        if removed.Volume <= 0 or set(edited) - EXTERIOR[name]:
            raise ValueError(f"{label} changed a protected face: {edited}")
        print(name, label, removed.Volume, edited, near[:5], flush=True)
        receipts[label] = {"removed_mm3": removed.Volume, "edited_faces": edited, "nearest": near[:10]}

    updated, removed, edited, near = inspect_change(shape, list(cuts.values()))
    if set(edited) - EXTERIOR[name]:
        raise ValueError(f"Combined cuts changed a protected face: {edited}")
    if not near or near[0][0] < MIN_WALL:
        raise ValueError(f"Closest unchanged surface is below {MIN_WALL} mm: {near[:5]}")

    output = scratch / ("GArmR.step" if side > 0 else "GArmL.step")
    updated.exportStep(str(output))
    reloaded = check_solid(Part.read(str(output)))
    protected = set(range(1, len(shape.Faces) + 1)) - EXTERIOR[name]
    for index in sorted(protected):
        before = shape.Faces[index - 1]
        if sum(face_matches(before, after) for after in reloaded.Faces) != 1:
            raise ValueError(f"Protected input face {index} failed STEP round-trip matching")
    print(name, "protected STEP faces", len(protected), flush=True)

    outward = updated.cut(shape, STEP_TOLERANCE)
    step_outward = reloaded.cut(shape, STEP_TOLERANCE)
    if outward.Solids or step_outward.Solids:
        raise ValueError(f"Outward volume: native {outward.Volume}, STEP {step_outward.Volume}")
    print(name, "round-trip", len(reloaded.Faces), reloaded.Volume, "nearest", near[:5], flush=True)
    return {
        "construction": "OCCT Boolean subtraction of the four exterior cutters",
        "cutters": receipts,
        "edited_original_faces": edited,
        "protected_input_faces": sorted(protected),
        "protected_faces_topologically_preserved": len(protected),
        "protected_faces_matching_step": len(protected),
        "unchanged_face_distance_mm": {"minimum": near[0][0], "nearest_ten": near[:10]},
        "original_volume_mm3": shape.Volume,
        "native_volume_mm3": updated.Volume,
        "roundtrip_volume_mm3": reloaded.Volume,
        "native_outward_volume_mm3": outward.Volume,
        "step_outward_volume_mm3": step_outward.Volume,
        "outside_boolean_fuzzy_tolerance_mm": STEP_TOLERANCE,
        "step_sha256": sha256(output.read_bytes()).hexdigest(),
        "valid_closed_step_solids": len(reloaded.Solids),
        "step_faces": len(reloaded.Faces),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    if sha256(args.source.read_bytes()).hexdigest() != INPUT_SHA256:
        raise ValueError("Source assembly checksum does not match the pinned preview")
    args.scratch.mkdir(parents=True, exist_ok=True)
    results = {}
    with ZipFile(args.source) as archive:
        document = json.loads(archive.read("document.json"))
        for name in RAILS:
            [feature] = [f for f in document["features"]
                         if f.get("type") == "import" and f["body_names"] == ["InstalledPiece" + name]]
            source = args.scratch / f"{name}-input.step"
            source.write_bytes(archive.read(feature["step_blob"]))
            results[name] = build(check_solid(Part.read(str(source))), name, args.scratch)
    (args.scratch / "construction.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
