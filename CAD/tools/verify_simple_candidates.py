"""Verify exact simplified candidates in the shared runner's private workspace.

The parent pins all native/source files in revision_simple_candidates.json only
after each version's mechanics and print evidence has been reviewed.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ["REMOTE_OUTPUT_DIR"])


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


spec = json.loads((ROOT / "revision_simple_candidates.json").read_text())
requested = {int(v) for v in os.environ.get("CAD_VERIFY_VERSIONS", "").split(",") if v}
rows = [r for r in spec["models"] if not requested or r["version"] in requested]
versions = {row["version"] for row in rows}
assert versions and versions.issubset({7, 8}) and len(rows) == len(versions)
assert not requested or versions == requested
for row in rows:
    version = row["version"]
    assert row["module"] == f"ballgen{version}_simple"
    assert sha(ROOT / row["candidate"]) == row["model_sha256"]
    assert sha(ROOT / "generator" / (row["module"] + ".py")) == row["generator_sha256"]
    shutil.copy2(ROOT / row["candidate"], ROOT / f"Ball_v{version}.FCStd")
os.environ.pop("CAD_EXPECT_GENERATOR_MODULE", None)
os.environ.update(CAD_VERIFY_VERSIONS=",".join(map(str, sorted(versions))), CAD_REQUIRE_SCREWFREE_PROXY="1")
runpy.run_path(str(ROOT / "tools/verify_final_assemblies.py"), run_name="__main__")
for name in ("freecad-python.log", "run_script.FCMacro"):
    shutil.copy2(OUT / name, OUT / ("gui-" + name))
launcher = Path("/home/ubuntu/.local/lib/remote-work/jobs") / OUT.name / "freecad_run.py"
assert launcher.is_file(), "Use the shared runner's private job"
if versions & {7, 8}:
    subprocess.run([sys.executable, str(launcher), "--console", str(ROOT / "tools/verify_simple_balance.py")], check=True)
    shutil.copy2(OUT / "freecad-python.log", OUT / "balance-freecad-python.log")
    assert json.loads((OUT / "parent_balance_report.json").read_text())["ready"]
motion = json.loads((OUT / "motion_panel_report.json").read_text())
startup = json.loads((OUT / "addon_startup_report.json").read_text())
for row in rows:
    gui = next(r for r in motion if r["version"] == row["version"])
    saved = next(r for r in startup["models"] if r["version"] == row["version"])
    assert (gui["model_sha256"], gui["generator_module"], gui["generator_sha256"]) == (
        row["model_sha256"], row["module"], row["generator_sha256"])
    assert gui["colors_preserved"] and gui["motion_panel_visible"]
    assert saved["proxy_module"] == row["module"]
(OUT / "parent_integrity.json").write_text(json.dumps({
    "ready": True, "expected": rows, "startup": startup["models"],
    "scope": "Exact simplified models and sources; installed startup, coupled Apply/Cancel, colors, camera and visible motion panel; independent current-BOM V7/V8 lean extrema."
}, indent=2)+"\n")
