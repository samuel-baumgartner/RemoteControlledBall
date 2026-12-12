"""Lightweight integrity check of published CAD, sources, guides and STL archives."""
import ast
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
release = json.loads((ROOT / "functional_release.json").read_text())
gui = ROOT / release["final_integrated_gui_evidence"]
motion = {x["version"]: x for x in json.loads((gui / "motion_panel_report.json").read_text())}
startup = {x["version"]: x for x in json.loads((gui / "addon_startup_report.json").read_text())["models"]}
assert json.loads((gui / "parent_integrity.json").read_text())["ready"]
assert sha(ROOT / "tools/parallel_collision.py") == release["collision_checker_sha256"]
assert {x["version"] for x in release["models"]} == {7, 8}

for row in release["models"]:
    version = row["version"]
    assert row["status"] == "promoted_screwfree", f"V{version} is not released"
    assert sha(ROOT / row["file"]) == row["sha256"]
    assert sha(ROOT / row["generator"]) == row["generator_sha256"]
    module = Path(row["generator"]).stem
    assert (motion[version]["model_sha256"], motion[version]["generator_sha256"],
            motion[version]["generator_module"]) == (row["sha256"], row["generator_sha256"], module)
    assert motion[version]["colors_preserved"] and motion[version]["motion_panel_visible"]
    assert startup[version]["proxy_module"] == module
    assert startup[version]["restored_proxies"] == row["restored_python_proxies"]
    entry = ROOT / row.get("builder_entry", f"_v{version}_{row.get('revision', 'integral')}.py")
    if row.get("builder_sha256"):
        assert sha(entry) == row["builder_sha256"], f"V{version} rebuild source changed"
    if row.get("post_export_entry"):
        assert sha(ROOT / row["post_export_entry"]) == row["post_export_sha256"]
    printed = None
    for node in ast.parse(entry.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PRINTED" for t in node.targets):
            printed = set(ast.literal_eval(node.value))
    assert printed and len(printed) == row["printed_parts"]
    kit = ROOT / row["print_kit"]
    manifest = json.loads((kit / "manifest.json").read_text())
    assert manifest["model_sha256"] == row["sha256"]
    assert manifest["generator_sha256"] == row["generator_sha256"]
    assert {p["part"] for p in manifest["parts"]} == printed - {"ShellRightJ", "ShellLeftJ"}
    assert len(manifest["parts"]) == row["printed_stl_count"]
    assert {p.name for p in kit.glob("*.stl")} == {p["file"] for p in manifest["parts"]}
    assert (kit / "ASSEMBLY.md").read_bytes() == (ROOT / row["assembly_guide"]).read_bytes()
    for p in manifest["parts"]:
        assert Path(p["file"]).name == p["file"] and sha(kit / p["file"]) == p["sha256"]
    with zipfile.ZipFile(ROOT / row["print_archive"]) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == {p.name for p in kit.iterdir() if p.is_file()}
        for p in kit.iterdir():
            if p.is_file():
                assert archive.read(p.name) == p.read_bytes()
    evidence = json.loads((ROOT / row["mechanical_evidence"]).read_text())
    assert evidence["ready"] and evidence["candidate_sha256"] == row["sha256"]
    print(f"V{version}: exact CAD/source/GUI, {row['printed_stl_count']} STL hashes, guide and archive verified.")
print("Published V7 and V8 release packages passed integrity checks.")
