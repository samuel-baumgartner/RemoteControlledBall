"""Run STL checks on the T3 linked host in a private output directory.

Follow the current execution policy before invoking this heavy check.
Use --self-test to verify the independent geometry checker with analytic meshes.
"""
import os
from pathlib import Path
import subprocess
import sys

if not os.environ.get("REMOTE_OUTPUT_DIR"):
    raise RuntimeError("Use a private T3 linked-host run with REMOTE_OUTPUT_DIR; "
                       "do not install/run this heavy check on the desktop")
root = Path(__file__).resolve().parent
output = Path(os.environ["REMOTE_OUTPUT_DIR"]).resolve()
if not output.is_dir():
    raise RuntimeError("REMOTE_OUTPUT_DIR must already exist for this private run")
venv = output / ".print-audit-venv"
if not venv.exists():
    subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(venv)], check=True)
python = venv / "bin/python"
subprocess.run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "--no-input",
                "-r", str(root / "requirements-print-audit.txt")], check=True)
args = sys.argv[1:]
topology = bool(args and args[0] == "--mesh-topology")
if topology:
    args = args[1:]
script = ("check_print_mesh_topology.py" if topology else
          "test_print_islands.py" if args == ["--self-test"] else "check_print_islands.py")
subprocess.run([str(python), str(root / script),
                *([] if not topology and args == ["--self-test"] else args)], check=True)
