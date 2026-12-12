"""Fresh add-on startup followed by the actual motion panel on isolated Xvfb.

Run via remote-work exec python3 CAD/tools/verify_final_assemblies.py after the
three validated candidates have replaced their backed-up local originals.
"""
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
output = Path(os.environ["REMOTE_OUTPUT_DIR"])
job = output.name
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", job):
    raise RuntimeError("Unexpected shared runner job identifier")
# Reuse this job's immutable shared launcher, including its isolated display;
# do not create another remote/sync/display backend.
launcher = Path("/home/ubuntu/.local/lib/remote-work/jobs") / job / "freecad_run.py"
if not launcher.is_file():
    raise RuntimeError("Run through the shared remote-work runner")
env = dict(os.environ, CAD_REQUIRE_FUNCTIONAL_PROXY="1")
subprocess.run([sys.executable, str(ROOT / "tools/verify_addon_startup.py")], check=True, env=env)
subprocess.run([sys.executable, str(launcher), "--gui", str(ROOT / "tools/verify_motion_panel.py")], check=True)
print("Fresh process, all saved proxies, and the shipped motion panel passed.", flush=True)
