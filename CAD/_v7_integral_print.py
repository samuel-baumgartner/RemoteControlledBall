"""V7 integral kit topology and exact changed-frame layer audit."""
import os,sys,json,hashlib,subprocess
from pathlib import Path
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);kit=R/'revision_integral_v7/candidate/print_checks';m=json.loads((kit/'manifest.json').read_text());assert len(m['parts'])==26
paths=[]
for r in m['parts']:
 p=kit/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];paths.append(str(p))
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),'--mesh-topology',*paths,'--output',str(O/'integral_topology.json')],check=True)
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),str(kit/'PendulumFrame.stl'),'--output',str(O/'integral_frame_layers.json')],check=True)
