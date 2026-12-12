"""Shape the R2 case rails and verify the replacement STEP solids."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from zipfile import ZipFile

R3_SCRIPTS = Path(__file__).resolve().parents[2] / "arm-styling-r3" / "scripts"
sys.path.insert(0, str(R3_SCRIPTS))
spec = importlib.util.spec_from_file_location("r3_parts", R3_SCRIPTS / "build_parts.py")
r3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r3)

App, Part, V = r3.App, r3.Part, r3.V
point = r3.point
PARTS = r3.PARTS
R3_SHA256 = "f137a8998faf16a4ad4543507e69b457b7049a1a7f6f2f8c0a5dd46a1186ec45"

# Every listed blend facet borders only the R2 rail envelope or another
# sculpt facet. The tiny planes at the original sculpt termination are also
# part of that exterior, as checked against the R2 edge incidence below.
SCULPT = {
    "115": {52, 53, 54, 55, 56, 159, 160, 161, 162, 163},
    "140": {87, 88, 89, 111, 112, 189, 190, 191, 192, 193},
}
RAIL_PLANES = {
    "115": {10, 15, 32, 84, 86, 158},
    "140": {8, 30, 34, 71, 105, 159},
}

# x, crown removal, roll reach inward of the rail flank, roll rise toward the
# rear of the case. The roll and crown share one longitudinal spline.
STATIONS = (
    (103.90, -0.005, 0.24, 0.00),
    (107.5, 2.20, 3.70, 6.00),
    (111.0, 3.38, 4.20, 5.25),
    (116.0, 3.08, 3.55, 2.10),
    (120.0, 2.63, 2.65, 1.03),
    (123.0, 0.93, 0.80, 0.40),
    (126.0, 0.57, 0.46, 0.12),
    (130.0, 0.20, 0.27, 0.06),
    (132.1, -0.005, 0.24, 0.00),
)


def hermite_poles(stations):
    """Return piecewise cubic poles with monotone, C1 station interpolation."""
    x = [row[0] for row in stations]
    values = list(zip(*stations))[1:]
    derivatives = []
    for column in values:
        slopes = [(b - a) / (end - start)
                  for a, b, start, end in zip(column, column[1:], x, x[1:])]
        derivatives.append([0.0, *(2 * a * b / (a + b) if a * b > 0 else 0
                                   for a, b in zip(slopes, slopes[1:])), 0.0])
    tangents = list(zip(*derivatives))
    poles = [stations[0]]
    for (a, *start), (b, *end), m, n in zip(stations, stations[1:], tangents, tangents[1:]):
        dx = (b - a) / 3
        poles.extend(((a + dx, *(v + dx * t for v, t in zip(start, m))),
                      (b - dx, *(v - dx * t for v, t in zip(end, n))),
                      (b, *end)))
    return x, poles


def rail_tool(flank, side, stations=STATIONS):
    """Sweep a tangent crown and rolled cheek as one continuous cutter."""
    knots, rows = hermite_poles(stations)
    poles = []
    for x, drop, reach, rise in rows:
        outer = 21 + (x - 138) * 2.803 / 35.5
        crown = 19 + (x - 138) * 5 / 38 + drop
        start = outer - reach
        # Cubic straight segment followed by the rounded shoulder of the
        # section. They share a tangent parallel to the original crown.
        inner = outer - 6.03
        cheek = ((inner, crown), ((2 * inner + start) / 3, crown),
                 ((inner + 2 * start) / 3, crown), (start, crown),
                 (start + 0.55 * reach, crown),
                 (outer + 0.015, crown + 0.42 * rise),
                 (outer + 0.045, crown + rise))
        poles.append([point(x, flank * u, d, side) for u, d in cheek])
    surface = Part.BSplineSurface()
    surface.buildFromPolesMultsKnots(poles, [4] + [3] * (len(knots) - 2) + [4],
                                    [4, 3, 4], knots, [0., 1., 2.], False, False, 3, 3)
    return surface.toShape().extrude(-8 * r3.D)


def editable_faces(stock, result):
    new_faces = result.Faces
    return {i for i, f in enumerate(stock.Faces, 1)
            if not any(f.isSame(g) for g in new_faces)}


def sculpt_map(faces, name):
    result = {}
    rail = RAIL_PLANES[name] | SCULPT[name]
    for index in sorted(SCULPT[name]):
        face = faces[index - 1]
        neighbors = {j for j, other in enumerate(faces, 1)
                     if j != index and any(a.isSame(b) for a in face.Edges for b in other.Edges)}
        if not neighbors or neighbors - rail:
            raise ValueError(f"R2 sculpt facet {index} borders an unexpected face: {neighbors - rail}")
        result[index] = {"area_mm2": face.Area, "edge_neighbors": sorted(neighbors)}
    return result


def check_walls(stock, removal, result, changed, name):
    same = set(range(1, len(stock.Faces) + 1)) - changed
    screen = r3.distance_receipt(removal, result, stock.Faces, same, r3.BLEND_NEIGHBORS[name])
    bridges = []
    for row in screen["closest_opposing_or_interface_faces"]:
        gap, pairs, _ = removal.distToShape(stock.Faces[row["face"] - 1])
        for first, last in pairs:
            if all(result.isInside(first + (last - first) * t, 1e-7, False)
                   for t in (0.1, 0.25, 0.5, 0.75, 0.9)):
                bridges.append({"opposing_face": row["face"], "length_mm": gap,
                                "endpoints_xyz_mm": [list(first), list(last)]})
                break
    screen["through_material_bridges_at_nearest_face_pairs"] = bridges
    if bridges:
        screen["minimum_sampled_through_material_bridge_mm"] = min(r["length_mm"] for r in bridges)
    return screen


def station_sections(stock, prior, candidate, side):
    sections = {}
    models = {"r2": stock, "r3": prior, "r4": candidate}
    locations = (104, 106, 108.2, 110, 111, 112.3, 114.5, 116.9, 119, 120, 121,
                 122.65, 124, 126, 128, 130, 132)
    for flank, label in ((-1, "negative_u"), (1, "positive_u")):
        rows = []
        for x in locations:
            outer = 21 + (x - 138) * 2.803 / 35.5
            inner = outer - 6
            front = 19 + (x - 138) * 5 / 38
            # A small margin around the nominal R2 rail footprint keeps
            # the section boundary off the coincident stock faces.
            face = r3.wire_face([point(x, flank * u, d, side) for u, d in
                                 ((inner - 0.05, front - 0.05), (outer + 0.05, front - 0.05),
                                  (outer + 0.05, front + 12.05), (inner - 0.05, front + 12.05))])
            a, b = (point(x, flank * u, front + 4, side) for u in (inner, outer))
            c, e = (point(x, flank * (outer - 3), d, side) for d in (front, front + 12))
            areas = {name: model.common(face).Area for name, model in models.items()}
            if max(areas["r3"], areas["r4"]) > areas["r2"] + 0.001:
                raise ValueError(f"Section measurement exceeded the R2 envelope at {x} mm, flank {flank}: {areas}")
            rows.append({
                "x_mm": x,
                "rail_area_mm2": areas,
                "width_at_nominal_crown_plus_4_mm": {name: r3.interval(model, a, b)
                                                    for name, model in models.items()},
                "height_at_rail_center_mm": {name: r3.interval(model, c, e)
                                             for name, model in models.items()},
            })
        sections[label] = rows
    crossbar = []
    for u in (-17.95, 0, 17.95):
        a, b = (point(139.1, u, d, side) for d in (20, 31))
        crossbar.append({"u_mm": u, "x_mm": 139.1,
                         "height_mm": {name: r3.interval(model, a, b) for name, model in models.items()}})
    sections["terminal_crossbar"] = crossbar
    return sections


def verify_rail_bridges(candidate, side):
    """Check solid cross-rail bridges on each rolled cheek."""
    bridges = []
    for x in (106, 108.2, 110, 111, 112.3, 114.5, 116.9, 119, 120):
        outer = 21 + (x - 138) * 2.803 / 35.5
        d = 19 + (x - 138) * 5 / 38 + 4
        for flank in (-1, 1):
            a, b = (point(x, flank * u, d, side) for u in (outer - 6, outer))
            bridge = candidate.common(Part.makeLine(a, b))
            if len(bridge.Edges) != 1 or bridge.Length < r3.MIN_WALL:
                raise ValueError(f"Missing or undersized continuous bridge at {x} mm, flank {flank}")
            bridges.append({"x_mm": x, "flank": flank, "d_mm": d, "length_mm": bridge.Length})
    return {"sections": bridges, "minimum_mm": min(row["length_mm"] for row in bridges)}


def compare_revisions(stock, prior, step, side):
    tol = r3.TOLERANCE
    restored = step.cut(prior, tol)
    additional_cut = prior.cut(step, tol)
    # The terminal intersections are kept separate to account for material
    # present in R2 and R4 that was taken out of the R3 front edge.
    terminal = Part.makeBox(12, 200, 200, V(135.9 if side == 1 else -147.9, -100, -100))
    restored_terminal = restored.common(terminal)
    if restored.cut(stock, tol).Solids or additional_cut.common(terminal).Solids:
        raise ValueError("Unexpected changed material at the terminal or outside R2")
    return {
        "material_restored_vs_r3_mm3": restored.Volume,
        "restored_at_terminal_crossbar_mm3": restored_terminal.Volume,
        "restored_in_rails_mm3": restored.Volume - restored_terminal.Volume,
        "material_removed_vs_r3_mm3": additional_cut.Volume,
        "additional_cut_at_terminal_mm3": 0.0,
        "material_restored_outside_r2_mm3": 0.0,
    }


def read_case(archive, case, part_path):
    feature_id, _, _ = PARTS["InstalledPiece" + case]
    with ZipFile(archive) as bundle:
        feature = next(f for f in json.loads(bundle.read("document.json"))["features"]
                       if f["id"] == feature_id)
        payload = bundle.read(feature["step_blob"])
    if part_path.read_bytes() != payload:
        raise ValueError(f"STEP export differs from the pinned archive: {part_path}")
    return Part.read(str(part_path)), sha256(payload).hexdigest()


def build_case(source, prior, filename, name, directory, helpers):
    stock, stock_hash = read_case(source, name, source.with_name("parts") / filename)
    previous, previous_hash = read_case(prior, name, prior.with_name("parts") / filename)
    stock = helpers.check_solid(stock)
    side = 1 if name == "115" else -1
    tools = [rail_tool(flank, side) for flank in (-1, 1)]
    native = helpers.check_solid(stock.cut(tools))
    removal = stock.common(tools)
    changed = editable_faces(stock, native)
    if changed - (RAIL_PLANES[name] | SCULPT[name]):
        raise ValueError(f"Changed an R2 face outside the rail skin: {changed}")
    old_faces = stock.Faces
    sculpt = sculpt_map(old_faces, name)
    walls = check_walls(stock, removal, native, changed, name)
    output = directory / filename
    native.exportStep(str(output))
    reopened = helpers.check_solid(Part.read(str(output)))
    walls["reopened_step_cross_rail_bridges"] = verify_rail_bridges(reopened, side)
    protected = set(range(1, len(old_faces) + 1)) - changed
    new_faces = [(f, f.Area, f.CenterOfMass) for f in reopened.Faces]
    for i in sorted(protected):
        old = old_faces[i - 1]
        center, area = old.CenterOfMass, old.Area
        matches = (f for f, a, c in new_faces
                   if abs(a - area) <= max(r3.TOLERANCE, area * 1e-6)
                   and (c - center).Length <= r3.TOLERANCE)
        if sum(helpers.face_matches(old, f) for f in matches) != 1:
            raise ValueError(f"R2 face {i} did not survive STEP export in {filename}")

    native_outside, step_outside = (m.cut(stock, r3.TOLERANCE) for m in (native, reopened))
    if native_outside.Solids or step_outside.Solids:
        raise ValueError(f"Outward material in {filename}: {native_outside.Volume}, {step_outside.Volume}")
    footprint = r3.cut_footprints(stock, {"rails": tools})["rails"]
    for row, flank in zip(footprint, ("negative_u", "positive_u")):
        row["flank"] = flank
        row["first_abs_x_mm"], row["last_abs_x_mm"] = sorted(
            abs(v) for v in (row.pop("min_mm"), row.pop("max_mm")))
    sections = station_sections(stock, previous, reopened, side)
    differences = compare_revisions(stock, previous, reopened, side)
    print(f"{name}: valid STEP, {len(protected)} retained faces, {walls['minimum_to_opposing_or_interface_mm']:.3f} mm screen",
          flush=True)
    return ({
        "step_sha256": sha256(output.read_bytes()).hexdigest(),
        "source_r2_step_sha256": stock_hash, "source_r3_step_sha256": previous_hash,
        "valid_closed_step_solids": len(reopened.Solids),
        "source_faces": len(old_faces), "step_faces": len(reopened.Faces),
        "changed_source_face_ids": sorted(changed), "unchanged_face_ids": sorted(protected),
        "unchanged_faces_matching_step": len(protected), "r2_exterior_sculpt_map": sculpt,
        "native_outward_volume_mm3": native_outside.Volume,
        "step_outward_volume_mm3": step_outside.Volume,
        "volume_mm3": {"r2": stock.Volume, "r3": previous.Volume, "r4": reopened.Volume},
        "wall_screen": walls, "rail_cut_footprints": footprint,
        "section_measurements": sections, "r3_to_r4_boolean_difference": differences,
    }, removal, tools)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("prior", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    for archive, expected in ((args.source, r3.INPUT_SHA256), (args.prior, R3_SHA256)):
        if sha256(archive.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected input archive: {archive}")
    spec = importlib.util.spec_from_file_location("r2_guards", args.source.with_name("build_parts.py"))
    helpers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helpers)
    args.directory.mkdir()
    cases = {}
    removed = []
    cutters = []
    for name, (_, filename, _) in PARTS.items():
        case = name[-3:]
        cases[case], delta, tools = build_case(
            args.source, args.prior, filename, case, args.directory, helpers)
        removed.append(delta)
        cutters.append(tools)
    tol = r3.TOLERANCE
    origin, normal = V(), V(1, 0, 0)
    mirror = removed[0].mirror(origin, normal)
    mirror_difference = [abs(a.cut(b, tol).Volume) for a, b in ((mirror, removed[1]), (removed[1], mirror))]
    if max(mirror_difference) > 0.001:
        raise ValueError(f"Unexpected asymmetry of the two case cuts: {mirror_difference}")
    for right, left in zip(*cutters):
        reflected = right.mirror(origin, normal)
        if reflected.cut(left, tol).Solids or left.cut(reflected, tol).Solids:
            raise ValueError("The two rail tools differ across the assembly mirror")
    report = {
        "freecad_version": App.Version()[:3], "screen_limit_mm": r3.MIN_WALL,
        "brep_and_face_check_tolerance_mm": tol,
        "axes": {"x": "absolute arm-axis station", "u": list(r3.U), "d": list(r3.D)},
        "rail_control_stations_x_crown_drop_roll_width_roll_rise_mm": STATIONS,
        "mirrored_cutter_solid_differences_mm3": [0, 0],
        "mirrored_native_removed_volume_differences_mm3": mirror_difference,
        "cases": cases,
    }
    args.receipt.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
