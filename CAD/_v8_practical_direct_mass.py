"""Read-only mass estimate using the actual normally recomputed direct Frame."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);V=A.Vector;d=A.openDocument(str(R/'revision_practical_v8/debug_invalid_180702/Ball_v8.FCStd'));p=d.Params;source=(R/'_v8_practical.py').read_text();ct={}
for node in ast.parse(source).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(node.value))
PHYSICAL=ct['PRINTED']|ct['HARDWARE'];exec(source[source.index('def shape(n):'):source.index("report['balance_iterations']=[]")]);rawshape=shape;frame=Part.Shape();frame.read(str(R/'revision_practical_v8/direct_frame_proof/direct_frame.brep'))
def shape(n):return frame.copy()if n=='PendulumFrame'else rawshape(n)
mom,mass,rows=moments();r={'candidate_source_sha256':hashlib.sha256(Path(ballgen8_practical.__file__).read_bytes()).hexdigest(),'actual_direct_Frame_volume_mm3':frame.Volume,'current_battery_x_mm':float(p.battery_x),'fixed_x_kg_mm':mom['fixed'].x,'recommended_battery_x_mm':float(p.battery_x)-mom['fixed'].x/.089,'parts':rows};(O/'direct_mass.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='parts'}),flush=True)
