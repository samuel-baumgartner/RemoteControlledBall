"""Rebuild a published simple revision from its preserved native predecessor.

Only callable inside a private job of the installed shared remote-work runner.
It prepares that job's writable input for the already validated migration;
it never writes to the desktop checkout or adds a second execution backend.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil


def rebuild(version):
    if version not in (7, 8):
        raise ValueError("Choose V7 or V8")
    out = Path(os.environ.get("REMOTE_OUTPUT_DIR", "/nonexistent"))
    launcher = Path("/home/ubuntu/.local/lib/remote-work/jobs") / out.name / "freecad_run.py"
    if not launcher.is_file():
        raise RuntimeError("Use remote-work cad-gui CAD/_v%d_simple_rebuild.py" % version)
    root = Path(__file__).resolve().parents[1]
    release = json.loads((root / "functional_release.json").read_text())
    row = next(r for r in release["models"] if r["version"] == version)
    assert row["revision"] == "simple", "This version is not yet published"
    baseline = root / row["previous_release_backup"]
    assert hashlib.sha256(baseline.read_bytes()).hexdigest() == row["previous_release_sha256"]
    # The migration's exact old hash remains pinned in its original source.
    # Copy only in this job, preserving the real canonical and all other jobs.
    shutil.copy2(baseline, root / ("Ball_v%d.FCStd" % version))
    if row.get("previous_print_kit_backup"):
        source_manifest = root / row["previous_print_kit_backup"] / "manifest.json"
        shutil.copy2(source_manifest, root / row["print_kit"] / "manifest.json")
    for name, value in row.get("rebuild_environment", {}).items():
        if name != "V8_BALANCE_X":
            raise ValueError("Unknown rebuild parameter: " + name)
        os.environ[name] = str(value)
    runpy.run_path(str(root / row["builder_entry"]), run_name="__main__")
