"""Exact practical STL topology and actual bed-oriented changed layers."""
import os,sys,json,hashlib,subprocess
from pathlib import Path
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);kit=R/'revision_practical_v7/candidate/print_checks';m=json.loads((kit/'manifest.json').read_text());assert len(m['parts'])==25
paths=[];changed=[]
for r in m['parts']:
 p=kit/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];paths.append(str(p))
 if r['part']in('PendulumFrame','BatteryCase','GArmPlateR','GArmLidR','GArmLidL','CapR','CapL'):changed.append(str(p))
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),'--mesh-topology',*paths,'--output',str(O/'practical_topology.json')],check=True)
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),*changed,'--output',str(O/'practical_layers.json')],check=True)
