"""Compare pinned CAD payloads and bound the actual XT60 geometry against the v97 bay."""
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from xml.etree import ElementTree
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent
OUTPUTS = OUT.parent
MECHANICAL = OUTPUTS / "solidcraft-220-mechanical-service"
V96 = OUTPUTS / "motor-62-220mm-axial-bay-release"
DOCK = "Primary open-sided dock"
NAMES = [
    "V78XT60MountedDock", "V78XT60Male", "V78XT60DockScrew1", "V78XT60DockScrew2",
    "InstalledPiece291", "AxialRightBayFrame", "MainDrawer", "MainRearKeeper",
    "MainBenchBearingCap",
]


def read(path):
    return json.loads(path.read_text())


def archive_objects(path):
    with ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("Document.xml"))
        objects = {e.attrib["name"]: e for e in root.findall("ObjectData/Object")}
        result = {}
        for name in NAMES:
            element = objects.get(name)
            if element is None:
                result[name] = None
                continue
            props = {p.attrib["name"]: p for p in element.findall("Properties/Property")}
            ref = props["Shape"].find("Part").attrib
            placement = props["Placement"].find("PropertyPlacement").attrib
            result[name] = {
                "object_id": name, "shape_member": ref["file"],
                "sha256": sha256(archive.read(ref["file"])).hexdigest(),
                "local_placement": {k: float(placement[k]) for k in ("Px", "Py", "Pz", "Q0", "Q1", "Q2", "Q3")},
            }
        return result


def min_witness(bounds):
    return min((bound, name) for name, bound in bounds.items())


def main():
    with tarfile.open(MECHANICAL / "geometry-inputs.tar.gz") as archive:
        source = json.load(archive.extractfile("source-scene.json"))
    scenes = {v: OUTPUTS / source["sources"][v]["file"] for v in ("v96", "v97")}
    v96 = read(V96 / "proof-ledger.json")["right_bay"]
    xt60 = read(OUT / "xt60-contacts.json")
    service = read(OUT / "mechanical-service.json")
    old = read(OUTPUTS / "solidcraft-220-xt60-service" / "service-ledger.json")
    identity = {v: archive_objects(path) for v, path in scenes.items()}
    pairs = {}
    for name in NAMES:
        a, b = (identity[v][name] for v in ("v96", "v97"))
        pairs[name] = {
            "same_shape_payload": (a["sha256"] == b["sha256"]) if a and b else None,
            "same_local_placement": (a["local_placement"] == b["local_placement"]) if a and b else None,
        }
    # Source-scene 'bay' is exported by packet() from the pinned v97 document,
    # then supplemented with the fixture shapes. Include installed native X
    # bounds too, since they need not coincide with every staged source pose.
    stage_minima = {n: bounds[0][0] for n, bounds in source["stages"]["bay"].items()}
    native_minima = service["native_bay_installed_xmin_by_body_mm"]
    v97_scene_min, v97_scene_part = min_witness(stage_minima)
    native_min, native_part = min_witness(native_minima)
    base_min = min(v97_scene_min, native_min)
    physical_names = [DOCK, "Primary removable bridge keeper", "Primary stationary male 1098",
                      "Primary battery-side female 1097", "Bridge screw A", "Bridge screw B",
                      "V78XT60DockScrew1", "V78XT60DockScrew2", "Female installed boot A",
                      "Female installed boot B"]
    physical_names += [n for n in xt60["native_x_bounds_mm"] if n.startswith("Male ")]
    cover_names = list(xt60["native_window_cover_bounds_mm"])
    names = physical_names + cover_names + ["Left shell XT60 window"]
    bounds = {n: xt60["native_x_bounds_mm"][n] for n in names}
    stock_dock = "V78XT60MountedDock"
    stock_bounds = service["sealed_stock_dock_and_pilots"][stock_dock]["bbox"]
    bounds[stock_dock] = [stock_bounds["min"][0], stock_bounds["max"][0]]
    # Apply 0.01 mm padding per side to both intervals. This guard is only
    # for geometric exclusion and is unrelated to print/placement allowance.
    guard = 0.01
    segments = {}
    endpoints = (("X+16", 0, 16), ("Z-100", 16, 16), ("Y-180", 16, 16),
                 ("Y+180", 16, 16), ("Z+100", 16, 16), ("X-16", 16, 0))
    for name, start, end in endpoints:
        x_min = base_min + min(start, end)
        segments[name] = {
            "v97_union_swept_min_x_mm": x_min,
            "raw_one_axis_gap_by_operand_mm": {n: x_min - limits[1] for n, limits in bounds.items()},
            "guarded_one_axis_gap_by_operand_mm": {
                n: x_min - limits[1] - 2 * guard for n, limits in bounds.items()},
        }
    receipt = {
        "source_pins": source["sources"],
        "v96_v97_archive_objects": identity,
        "v96_v97_archive_shape_and_placement_comparison": pairs,
        "v96_published_dock_gap_mm": v96["dock_min_X_axis_gaps_mm"][stock_dock],
        "v96_published_loaded_swept_min_x_mm": old["v96_right_bay_reserve"]["loaded_swept_min_X_mm"],
        "v97_frozen_stage_member_count": len(stage_minima),
        "v97_frozen_stage_min_x_mm": v97_scene_min,
        "v97_frozen_stage_min_x_body": v97_scene_part,
        "exact_sealed_mechanical_bay_member_count": len(native_minima),
        "exact_sealed_mechanical_bay_min_x_mm": native_min,
        "exact_sealed_mechanical_bay_min_x_body": native_part,
        "delivered_native_x_intervals_mm": bounds,
        "guard_mm_on_each_operand": guard,
        "continuous_forward_and_reverse_axis_checks": segments,
        "native_dock_and_window_negative_space_scope": (
            "The full-depth B window is a void cut into the exact dock. The dock solid and the two "
            "separately measured conservative B terminal-window covers were independently excluded."),
        "stationary_physical_min_guarded_gap_mm": min(
            segments["X+16"]["guarded_one_axis_gap_by_operand_mm"][n] for n in physical_names),
        "combined_v97_xt60_service": "unknown",
        "scope": (
            "Continuous pure translation against the named installed XT60 geometry and window covers "
            "in the common world frame, at the frozen neutral staged bay. Full shell X overlap, "
            "other moving or unstaged peers, concurrent operations and paired harness are outside "
            "the claim. The left shell crop is reported separately from the dock and window."),
    }
    assert all(segments[leg]["guarded_one_axis_gap_by_operand_mm"][name] > 0
               for leg in segments for name in physical_names + cover_names + [stock_dock])
    (OUT / "dock-exclusion.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("Verified conservative v97 bay exclusion from exact XT60 dock, window covers and named rigid peers.")
    print("Guarded minimum separation =", receipt["stationary_physical_min_guarded_gap_mm"], "mm")


if __name__ == "__main__":
    main()
