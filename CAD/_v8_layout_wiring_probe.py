import os,runpy
from pathlib import Path
os.environ['V8_WIRING_SOURCE']='revision_layout_v8/probe2/Ball_v8.FCStd'
runpy.run_path(str(Path(__file__).with_name('_v8_layout_wiring.py')),run_name='__main__')
