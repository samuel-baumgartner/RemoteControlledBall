"""Prototype deformation verification of actual recomputed saved BREP stock."""
import os,ast,json,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);V=A.Vector;d=A.openDocument(str(R/'revision_integral_v7/candidate/Ball_v7.FCStd'));p=b.P(d.Params);sh={};r={'actual_release_states':[]}
for n in('CapR','CapL','GArmPlateR'):
 q=Part.Shape();q.read(str(R/'revision_practical_v7/prototype_geometry'/(n+'.brep')));sh[n]=q
source=ast.parse((R/'_v7_practical_audit.py').read_text())
for node in source.body:
 if isinstance(node,ast.FunctionDef)and node.name in('sun_release','cap_release'):exec(compile(ast.Module(body=[node],type_ignores=[]),str(R/'_v7_practical_audit.py'),'exec'))
try:
 for rel in(0.,.2,.4,.6,.8):sun_release(rel)
 for side in('R','L'):
  for rel in(0.,.3,.6,.9,1.2):cap_release(side,rel)
 r['complete']=True
except Exception as e:r.update(complete=False,error=str(e))
(O/'release_probe.json').write_text(json.dumps(r,indent=2));print('RELEASE_PROBE',r,flush=True)
