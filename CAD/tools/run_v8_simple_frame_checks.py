"""Only changed final V8 frame: pinned topology and0.2mmsection checks."""
import os,json,hashlib,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=Path(os.environ['REMOTE_OUTPUT_DIR']);folder=R/'revision_simple_v8/candidate/print_checks';m=json.loads((folder/'manifest.json').read_text());e=next(x for x in m['parts']if x['part']=='PendulumFrame');file=folder/e['file'];assert hashlib.sha256(file.read_bytes()).hexdigest()==e['sha256'];runner=R/'tools/run_print_audit.py'
subprocess.run([sys.executable,str(runner),'--mesh-topology',str(file),'--output',str(O/'frame_topology.json')],check=True)
subprocess.run([sys.executable,str(runner),str(file),'--output',str(O/'frame_layers.json')],check=True)
print('FINAL_FRAME_PRINT_CHECKS_DONE',flush=True)
