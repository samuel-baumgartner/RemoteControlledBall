import os,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);launcher=Path('/home/ubuntu/.local/lib/remote-work/jobs')/O.name/'freecad_run.py'
subprocess.run([sys.executable,str(launcher),'--console',str(R/'_v7_simple_mesh_preflight.py')],check=True)
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),'--mesh-topology',str(O/'GTrimCassette.stl'),'--output',str(O/'preflight_topology.json')],check=True)
