"""All exact26 V8 layout print meshes, checked on shared remote host."""
import os,sys,json,hashlib,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);folder=R/'revision_integral_v8/candidate/print_checks'
manifest=json.loads((folder/'manifest.json').read_text());files=[folder/q['file']for q in manifest['parts']]
assert len(files)==26 and len(set(files))==26
for p,e in zip(files,manifest['parts']):assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256']
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),'--mesh-topology',*map(str,files),'--output',str(O/'topology.json')],check=True)
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),*map(str,files),'--output',str(O/'layers.json')],check=True)
