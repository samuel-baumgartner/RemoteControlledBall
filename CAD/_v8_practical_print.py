"""Print topology/layers for the five changed meshes; exact others reuse proofs."""
import os,sys,json,hashlib,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);folder=R/'revision_practical_v8/candidate/print_checks';manifest=json.loads((folder/'manifest.json').read_text());entries={q['part']:q for q in manifest['parts']};assert len(entries)==25
changed={'PendulumFrame','BatteryCase','CapR','CapL','GArmPlateR'}
for n,e in entries.items():assert hashlib.sha256((folder/e['file']).read_bytes()).hexdigest()==e['sha256']
files=[folder/entries[n]['file']for n in sorted(changed)]
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),'--mesh-topology',*map(str,files),'--output',str(O/'changed_topology.json')],check=True)
subprocess.run([sys.executable,str(R/'tools/run_print_audit.py'),*map(str,files),'--output',str(O/'changed_layers.json')],check=True)
for mode in('topology','layers'):
 q=json.loads((O/('changed_'+mode+'.json')).read_text());old=json.loads((R/'revision_integral_v8/print_audit'/(mode+'.json')).read_text());parts=[z for z in old['parts']if Path(z['file']).stem in set(entries)-changed]
 for z in parts:
  n=Path(z['file']).stem;assert z['sha256']==entries[n]['sha256'];z['inherited_exact_mesh_proof_sha256']=hashlib.sha256((R/'revision_integral_v8/print_audit'/(mode+'.json')).read_bytes()).hexdigest()
 q['parts']=parts+q['parts'];q['inherited_exact_mesh_count']=len(parts);assert len(q['parts'])==25;(O/(mode+'.json')).write_text(json.dumps(q,indent=2)+'\n')
