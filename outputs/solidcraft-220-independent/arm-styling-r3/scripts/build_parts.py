"""Cut and verify the two R3 cases with FreeCAD using the pinned R2 STEP geometry."""
import argparse
from hashlib import sha256
import json
from math import atan2, degrees
from pathlib import Path
import sys
from zipfile import ZipFile

import FreeCAD as App
import Part

from overlay import INPUT_SHA256, PARTS

V = App.Vector
X = V(1, 0, 0)
U = V(0, 0.8682431421242747, 0.49613893835715694)
D = V(0, 0.49613893835715694, -0.8682431421242747)
MIN_WALL = 1.2
TOLERANCE = 1e-5

# R2 FreeCAD/OCCT face IDs. The outer rail planes, crown and crossbar edge
# may be re-trimmed. No bore, fit, hardware pad or relief surface may change.
EXTERIOR = {
    "115": {10, 15, 32, 33, 34, 41, 53, 84, 85, 86, 104, 106, 158, 160},
    "140": {8, 21, 28, 29, 30, 34, 71, 79, 81, 88, 104, 105, 159, 190},
}
# Adjacent exterior facets of the R2 sculpt and crossbar corner. The screen
# records their distances separately because they are transition edges.
BLEND_NEIGHBORS = {
    "115": {39, 51, 54, 55, 56, 105, 107, 159, 161, 162, 164, 165},
    "140": {23, 58, 61, 80, 89, 111, 156, 163, 192, 193},
}


def point(x, u, d, side):
    return side * x * X + u * U + d * D


def cap(start, flat_start, flat_end, end, depth, at, lift, extrusion, outside):
    """Extrude a C² profile whose two transitions meet the stock tangentially."""
    def p(t, inset):
        return at(t) + lift * inset

    def transition(a, b, low, high):
        bezier = Part.BezierCurve()
        bezier.setPoles([p(a + (b - a) * i / 5, low if i < 3 else high)
                         for i in range(6)])
        return bezier.toShape()

    edges = [transition(start, flat_start, 0, depth)]
    if flat_start < flat_end:
        edges.append(Part.makeLine(p(flat_start, depth), p(flat_end, depth)))
    edges.append(transition(flat_end, end, depth, 0))
    corners = [p(end, 0), p(end, -outside), p(start, -outside), p(start, 0)]
    edges.extend(Part.makeLine(a, b) for a, b in zip(corners, corners[1:]))
    return Part.Face(Part.Wire(edges)).extrude(extrusion)


def cutters(side):
    groups = {"rail_crown": [], "rail_waist": [], "crossbar": []}
    for flank in (-1, 1):
        groups["rail_crown"].append(cap(
            103.7, 112.3, 116.9, 122.65, 3.35,
            lambda x: point(x, flank * 25, 19 + (x - 138) * 5 / 38 - 0.003, side),
            D, -flank * U * 15, 6,
        ))
        groups["rail_waist"].append(cap(
            103.9, 108.2, 108.2, 112.05, 2.15,
            lambda x: point(x, flank * (21 + (x - 138) * 2.803 / 35.5 + 0.004), 10, side),
            -flank * U, D * 25, 5,
        ))
        groups["crossbar"].append(cap(
            16.15, 17.95, 17.95, 19.5, 2.4,
            lambda u: point(135.98, flank * u, 19.998, side),
            D, side * X * 5.02, 3,
        ))
    return groups


def cut_footprints(shape, groups):
    """Measure clipped footprints in the stock along each cutter's profile axis."""
    rows = {}
    for label, tools in groups.items():
        row = []
        for tool in tools:
            stock_removed = shape.common(tool)
            if label == "crossbar":
                stock_removed.rotate(V(0, 0, 0), X, -degrees(atan2(U.z, U.y)))
                box = stock_removed.optimalBoundingBox(False, False)
                low, high = box.YMin, box.YMax
            else:
                box = stock_removed.optimalBoundingBox(False, False)
                low, high = box.XMin, box.XMax
            row.append({"min_mm": low, "max_mm": high, "affected_length_mm": high - low})
        rows[label] = row
    return rows


def wire_face(points):
    return Part.Face(Part.makePolygon([*points, points[0]]))


def dimensions(before, after, reduction=True):
    change = before - after if reduction else after - before
    return {"r2": before, "r3": after, "change": change, "change_pct": 100 * change / before}


def interval(shape, a, b):
    return shape.common(Part.makeLine(a, b)).Length


def rail_plane(shape, x, flank, side, low=12, high=29.2):
    return shape.common(wire_face([
        point(x, flank * u, d, side)
        for u, d in [(10, low), (24, low), (24, high), (10, high)]
    ]))


def section_data(before, after, side):
    result = {}
    for flank in (-1, 1):
        label = "positive_u" if flank > 0 else "negative_u"
        widths = []
        heights = []
        waist_stations = (103.9, 106, 108.2, 110, 112.05)
        crown_stations = (103.7, 106, 108.2, 110, 112.3, 113.5, 114.5, 116.9, 119, 121, 122.65)
        for x in waist_stations:
            a, b = (point(x, flank * u, 21, side) for u in (10, 24))
            widths.append({"x_mm": x, "d_mm": 21,
                           "width_mm": dimensions(interval(before, a, b), interval(after, a, b))})
        for x in crown_stations:
            a, b = (point(x, flank * (16.3 + (x - 138) * 2.803 / 35.5), d, side)
                    for d in (12, 29.16))
            before_plane, after_plane = (rail_plane(s, x, flank, side) for s in (before, after))
            heights.append({
                "x_mm": x,
                "height_mm": dimensions(interval(before, a, b), interval(after, a, b)),
                "section_area_mm2": dimensions(before_plane.Area, after_plane.Area),
            })
        crossbar = []
        for u in (16.15, 17, 17.95, 18.9, 19.5):
            a, b = (point(139.1, flank * u, d, side) for d in (19.98, 31.0))
            section = wire_face([point(x, flank * u, d, side) for x, d in
                                 [(138.01, 19.7), (139.52, 19.7), (139.52, 31), (138.01, 31)]])
            crossbar.append({
                "u_mm": flank * u,
                "height_mm": dimensions(interval(before, a, b), interval(after, a, b)),
                "terminal_slice_area_mm2": dimensions(before.common(section).Area, after.common(section).Area),
            })
        if max(v["width_mm"]["change_pct"] for v in widths) < 15:
            raise ValueError(f"Rail waist below 15% width reduction on {label}")
        if max(v["height_mm"]["change_pct"] for v in heights) < 15:
            raise ValueError(f"Rail crown below 15% height reduction on {label}")
        if max(v["height_mm"]["change_pct"] for v in crossbar) < 15:
            raise ValueError(f"Crossbar below 15% height reduction on {label}")
        result[label] = {"rail_width": widths, "rail_height": heights, "crossbar_height": crossbar}
    return result


def distance_receipt(removed, surviving, faces, indices, adjacent):
    neighborhood = removed.BoundBox
    neighborhood.enlarge(5)
    hits = []
    edges = []
    for index in sorted(indices):
        f = faces[index - 1]
        if not neighborhood.intersect(f.BoundBox):
            continue
        gap, pairs, _ = removed.distToShape(f)
        row = {"face": index, "surface": type(f.Surface).__name__, "gap_mm": gap}
        if index in adjacent:
            a, b = pairs[0]
            row["nearest_points_xyz_mm"] = [list(a), list(b)]
            row["midpoint_inside_solid"] = surviving.isInside((a + b) * 0.5, 1e-7, False)
            if row["midpoint_inside_solid"] and gap < MIN_WALL:
                raise ValueError(f"Through-material bridge at exterior face {index} is only {gap:g} mm")
            edges.append(row)
        else:
            hits.append(row)
    hits.sort(key=lambda row: row["gap_mm"])
    edges.sort(key=lambda row: row["gap_mm"])
    if not hits or hits[0]["gap_mm"] < MIN_WALL:
        raise ValueError(f"Opposing surface screen below {MIN_WALL} mm: {hits[:5]}")
    return {"minimum_to_opposing_or_interface_mm": hits[0]["gap_mm"],
            "closest_opposing_or_interface_faces": hits[:10], "adjacent_exterior_faces": edges}


def build(shape, name, directory, helpers):
    side = 1 if name == "115" else -1
    groups = cutters(side)
    tools = [cutter for group in groups.values() for cutter in group]
    result = helpers.check_solid(shape.cut(tools))
    edited = {i for i, f in enumerate(shape.Faces, 1)
              if not any(f.isSame(other) for other in result.Faces)}
    if edited - EXTERIOR[name]:
        raise ValueError(f"Modified a protected {name} face: {edited - EXTERIOR[name]}")
    print(name, "editable faces used", sorted(edited), flush=True)
    protected = set(range(1, len(shape.Faces) + 1)) - EXTERIOR[name]
    all_unchanged = set(range(1, len(shape.Faces) + 1)) - edited
    removal = shape.common(tools)
    wall = distance_receipt(removal, result, shape.Faces, all_unchanged, BLEND_NEIGHBORS[name])
    print(name, "opposing-surface minimum", wall["minimum_to_opposing_or_interface_mm"], flush=True)

    filename = PARTS["InstalledPiece" + name][1]
    output = directory / filename
    result.exportStep(str(output))
    reloaded = helpers.check_solid(Part.read(str(output)))
    old_faces = shape.Faces
    new_faces = [(f, f.Area, f.CenterOfMass) for f in reloaded.Faces]
    for index in sorted(protected):
        f = old_faces[index - 1]
        center, area = f.CenterOfMass, f.Area
        candidates = (g for g, g_area, g_center in new_faces
                      if abs(g_area - area) <= max(TOLERANCE, area * 1e-6)
                      and (g_center - center).Length <= TOLERANCE)
        if sum(helpers.face_matches(f, g) for g in candidates) != 1:
            raise ValueError(f"R2 face {index} did not survive in {filename}")
    print(name, len(protected), "protected faces matched after STEP reopen", flush=True)

    native_outside, step_outside = (candidate.cut(shape, TOLERANCE)
                                    for candidate in (result, reloaded))
    if native_outside.Solids or step_outside.Solids:
        raise ValueError(f"Outward material in {filename}: {native_outside.Volume}, {step_outside.Volume}")
    metrics = section_data(shape, reloaded, side)
    print(name, "section metrics and exact containment passed", flush=True)
    return ({
        "source_faces": len(shape.Faces), "step_faces": len(reloaded.Faces),
        "changed_source_faces": sorted(edited), "protected_faces": sorted(protected),
        "protected_faces_topologically_preserved": len(protected),
        "protected_faces_matching_step": len(protected),
        "valid_closed_step_solids": len(reloaded.Solids),
        "r2_volume_mm3": shape.Volume, "r3_volume_mm3": reloaded.Volume,
        "removed_mm3": shape.Volume - reloaded.Volume,
        "removed_pct": 100 * (shape.Volume - reloaded.Volume) / shape.Volume,
        "native_outward_volume_mm3": native_outside.Volume,
        "step_outward_volume_mm3": step_outside.Volume,
        "step_sha256": sha256(output.read_bytes()).hexdigest(),
        "wall_screen": wall, "orthogonal_sections": metrics,
        "cut_footprints": cut_footprints(shape, groups),
    }, removal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    sys.dont_write_bytecode = True
    import importlib.util
    helper_path = args.source.with_name("build_parts.py")
    spec = importlib.util.spec_from_file_location("r2_freecad_guards", helper_path)
    helpers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helpers)

    if sha256(args.source.read_bytes()).hexdigest() != INPUT_SHA256:
        raise ValueError("R2 archive SHA-256 mismatch")
    report = {"freecad_version": App.Version()[:3], "screen_limit_mm": MIN_WALL,
              "brep_and_face_check_tolerance_mm": TOLERANCE,
              "axes": {"x": "absolute arm-axis station", "u": list(U), "d": list(D)},
              "slimming_spans_mm": {"rail_width": [103.9, 112.05],
                                    "rail_height": [103.7, 122.65],
                                    "crossbar_each_flank_abs_u": [16.15, 19.5]},
              "cases": {}}
    removed = []
    with ZipFile(args.source) as archive:
        features = {f["id"]: f for f in json.loads(archive.read("document.json"))["features"]}
        for name in ("115", "140"):
            index, filename, digest = PARTS["InstalledPiece" + name]
            data = archive.read(features[index]["step_blob"])
            if sha256(data).hexdigest() != digest or args.source.with_name("parts").joinpath(filename).read_bytes() != data:
                raise ValueError(f"R2 archive and delivered {filename} disagree")
            source = args.directory.parent / f"{name}-r2.step"
            source.write_bytes(data)
            report["cases"][name], delta = build(helpers.check_solid(Part.read(str(source))),
                                                 name, args.directory, helpers)
            removed.append(delta)
    right, left = removed
    mirror = V(1, 0, 0)
    mirrored = right.mirror(V(0, 0, 0), mirror)
    mirror_diff = [abs(a.cut(b, TOLERANCE).Volume) for a, b in ((mirrored, left), (left, mirrored))]
    if max(mirror_diff) > 0.001:
        raise ValueError(f"Mirrored removed solids differ by {mirror_diff} mm³")
    report["mirrored_native_removed_volume_differences_mm3"] = mirror_diff
    (args.directory.parent / "construction.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
