"""Independent full29-part topology and0.2mm layer checks in privateAWS job."""
import os,sys,subprocess,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);kit=R/'revision_simple_v7/print_kit';manifest=json.loads((kit/'manifest.json').read_text())['parts'];paths=[kit/q['file']for q in manifest];assert len(paths)==29
for q,p in zip(manifest,paths):assert hashlib.sha256(p.read_bytes()).hexdigest()==q['sha256']
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),'--mesh-topology',*[str(p)for p in paths],'--output',str(O/'v7_simple_topology.json')],check=True)
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),*[str(p)for p in paths],'--output',str(O/'v7_simple_layers.json')],check=True)
