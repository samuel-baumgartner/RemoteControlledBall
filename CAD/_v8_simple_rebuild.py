"""Shared-runner entry for rebuilding the published simplified V8."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from rebuild_simple import rebuild
rebuild(9)
