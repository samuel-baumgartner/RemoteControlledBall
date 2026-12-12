"""Inspect real bed-oriented STL layers for floating islands and 45° overhangs.

This is a geometry check, not a printer profile or a strength/support-removal
certificate. A supported part may intentionally contain flagged regions; its
support access still needs separate inspection. Flat new clips should be clear.
Uses Trimesh's documented section_multiplane/polygons_full and Shapely unions:
https://trimesh.org/section.html
https://shapely.readthedocs.io/en/stable/manual.html
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import GeometryCollection, Polygon
from shapely.ops import unary_union
import trimesh


def audit_mesh(mesh, layer_height=0.2, tolerance=0.03, minimum_area=0.01):
    if not isinstance(mesh, trimesh.Trimesh) or not mesh.is_watertight or mesh.volume <= 0:
        raise ValueError("Expected a watertight positive-volume physical part")
    if not np.isfinite(mesh.vertices).all() or layer_height <= 0 or tolerance < 0:
        raise ValueError("Invalid mesh coordinates or slicing settings")
    z0, z1 = mesh.bounds[:, 2]
    if abs(z0) > tolerance:
        raise ValueError(f"Part is not on the bed: Z minimum {z0:.6f} mm")
    heights = np.arange(layer_height / 2, z1, layer_height)
    if not len(heights):
        raise ValueError("Part is thinner than the requested sampling interval")
    sections = mesh.section_multiplane([0, 0, 0], [0, 0, 1], heights)
    previous = GeometryCollection()
    islands, overhangs = [], []
    nonempty = 0
    for index, (height, section) in enumerate(zip(heights, sections)):
        if section is None:
            current = GeometryCollection()
        else:
            polygons = list(section.polygons_full)
            if not polygons or any(not polygon.is_valid for polygon in polygons):
                raise ValueError(f"Invalid layer outline at Z={height:.6f}")
            current = unary_union(polygons)
            if not current.is_valid:
                raise ValueError(f"Invalid layer union at Z={height:.6f}")
        if not current.is_empty:
            nonempty += 1
            regions = [current] if isinstance(current, Polygon) else list(current.geoms)
            if index:
                contact = previous.buffer(tolerance)
                for region in regions:
                    if region.area > minimum_area and region.intersection(contact).area < 1e-8:
                        islands.append({"layer": index, "z_mm": float(height),
                                        "area_mm2": float(region.area), "bounds_xy_mm": list(region.bounds)})
                # A layer may attach at one edge yet grow a wide unsupported
                # shelf. Report that separately rather than calling it clear.
                growth = current.difference(previous.buffer(layer_height + tolerance))
                if growth.area > minimum_area:
                    overhangs.append({"layer": index, "z_mm": float(height),
                                      "area_mm2": float(growth.area), "bounds_xy_mm": list(growth.bounds)})
        previous = current
    if not nonempty:
        raise ValueError("No solid layer was sampled")
    return {"layer_height_mm": layer_height, "contact_tolerance_mm": tolerance,
            "layers": len(sections), "nonempty_layers": nonempty,
            "volume_mm3": float(mesh.volume), "bounds_mm": mesh.bounds.tolist(),
            "floating_islands": islands, "overhangs_beyond_45_degrees": overhangs,
            "support_free_geometry_candidate": not islands and not overhangs,
            "scope": "Sampled STL layers only; excludes adhesion, material, bridging and support-removal access."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("meshes", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--layer-height", type=float, default=0.2)
    parser.add_argument("--require-support-free", action="store_true")
    args = parser.parse_args()
    report = {"trimesh": trimesh.__version__, "shapely": shapely.__version__, "parts": [], "complete": False,
              "checker_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "support_free_required": args.require_support_free}
    failed = False
    for path in args.meshes:
        row = {"file": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        try:
            row.update(audit_mesh(trimesh.load_mesh(path, process=True), args.layer_height))
            failed |= args.require_support_free and not row["support_free_geometry_candidate"]
        except Exception as error:
            row["error"] = str(error)
            failed = True
        report["parts"].append(row)
        print(path.name, "ERROR" if "error" in row else
              f"{len(row['floating_islands'])} islands, {len(row['overhangs_beyond_45_degrees'])} overhang layers", flush=True)
    report["complete"] = not any("error" in row for row in report["parts"])
    report["support_free_geometry_clear"] = report["complete"] and all(
        row.get("support_free_geometry_candidate", False) for row in report["parts"])
    report["passed"] = report["support_free_geometry_clear"]
    report["status"] = ("incomplete" if not report["complete"] else
                        "clear" if report["passed"] else "support_review_required")
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
