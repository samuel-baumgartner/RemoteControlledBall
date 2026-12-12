"""Rebuild V8 from its preserved source inside a shared remote-work job only."""
import hashlib
import os
from pathlib import Path
import runpy
import shutil

if not os.environ.get("REMOTE_OUTPUT_DIR"):
    raise RuntimeError("Use remote-work cad-gui; the local working model must remain untouched.")

root = Path(__file__).resolve().parent
source = root / "backups/functional_20261031/Ball_v8.FCStd"
expected = "686baa2f568a51ea708fd1eeed36bab50e0e4811177bd27482d9914f681a0341"
if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
    raise RuntimeError("The preserved V8 source does not match the audited input.")

# The runner's private writable workspace is separate from both local files
# and its immutable uploaded inputs.
shutil.copyfile(source, root / "Ball_v8.FCStd")
runpy.run_path(str(root / "_v8_functional.py"), run_name="__main__")
