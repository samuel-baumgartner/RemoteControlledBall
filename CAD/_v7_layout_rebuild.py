"""Rebuild the published layout through the shared private CAD runner."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/"tools"))
from rebuild_layout import rebuild
rebuild(7)
