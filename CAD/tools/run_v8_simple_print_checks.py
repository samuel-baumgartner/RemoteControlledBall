"""Independent topology and layer checks of all31exact revised V8 meshes."""
import os,json,hashlib,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=Path(os.environ['REMOTE_OUTPUT_DIR']);folder=R/'revision_simple_v8/candidate/print_checks'
manifest=json.loads((folder/'manifest.json').read_text());files=[folder/x['file']for x in manifest['parts']]
assert len(files)==31 and len(set(files))==31
for p,e in zip(files,manifest['parts']):assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256']
runner=R/'tools/run_print_audit.py'
subprocess.run([sys.executable,str(runner),'--mesh-topology',*map(str,files),'--output',str(O/'topology.json')],check=True)
subprocess.run([sys.executable,str(runner),*map(str,files),'--output',str(O/'layers.json')],check=True)
print('ALL31_V8_SIMPLE_PRINTS_CHECKED',flush=True)
