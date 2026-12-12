"""Diagnostic only against intermediate native; never release evidence."""
import os,runpy
from pathlib import Path
os.environ['V7_LAYOUT_NATIVE']='revision_layout_v7/prototype10/Ball_v7.FCStd'
runpy.run_path(str(Path(__file__).with_name('_v7_layout_core_paths.py')),run_name='__main__')
