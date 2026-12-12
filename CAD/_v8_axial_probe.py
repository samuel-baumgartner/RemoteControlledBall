import os,sys,json
from pathlib import Path
import FreeCAD as App
import ballgen8_functional
root=Path(__file__).parent
sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'functional_v8'/'checkpoint.FCStd'))
sh={'frame':d.PendulumFrame.Shape}
pairs=[]
for axis,distances in [('x',(4,12,24,40,64,80)),('z',(12,24,48,64,80))]:
 for side,sign in [('R',1),('L',-1)]:
  for distance in distances:
   for name in ['SideMotor'+side,'GArmPinion'+side,'GArmPinionScrew'+side]:
    key=axis+side+str(distance)+name
    shape=d.getObject(name).Shape.copy()
    shape.translate(App.Vector(sign*distance if axis=='x' else 0,0,distance if axis=='z' else 0))
    sh[key]=shape;pairs.append((key,'frame'))
r=check_pairs(sh,pairs,workers=2)
rows=[{'pair':p,'volume':x.volume,'bounds':x.bounds} for p,x in zip(pairs,r) if x.volume>.05]
print('ROUTE_HITS',json.dumps(rows),flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'v8_axial_routes.json').write_text(json.dumps(rows,indent=2))
