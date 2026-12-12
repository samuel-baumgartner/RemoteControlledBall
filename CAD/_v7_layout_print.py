"""Hash-pinned28part native exports: topology and0.2mm layer audits onAWS."""
import os,sys,json,hashlib,subprocess
from pathlib import Path
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);kit=R/'revision_layout_v7/candidate/print_checks';raw=json.loads((kit/'manifest.json').read_text());items=raw['parts']if isinstance(raw,dict)else raw
assert len(items)==28
paths=[]
for row in items:
 path=kit/row['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256'];paths.append(str(path))
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),'--mesh-topology',*paths,'--output',str(O/'layout_topology.json')],check=True)
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),*paths,'--output',str(O/'layout_layers.json')],check=True)
