import os,json,sys
from pathlib import Path
import FreeCAD as App
import ballgen8_functional as bg
r=Path(__file__).parent;d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
sys.path.insert(0,str(r/'tools'))
from parallel_collision import check_pairs
sh={'frame':d.PendulumFrame.Shape.copy()};pairs=[]
for axis,vec in [('u',App.Vector(1,0,0)),('v',App.Vector(0,1,0)),('n',App.Vector(0,0,1))]:
 for sign in [-1,1]:
  name=axis+str(sign)
  shape=d.GBoard_stepdown.Shape.copy();shape.translate(bg.rot(p.stepdown_tilt).Rotation.multVec(vec*sign*.8));sh[name]=shape;pairs.append((name,'frame'))
rr=check_pairs(sh,pairs,workers=2)
rows=[{'direction':pair[0],'displacement':.8,'blocked_volume':x.volume,'bounds':x.bounds} for pair,x in zip(pairs,rr)]
print('STEPDOWN_CONSTRAINTS',json.dumps(rows),flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'v8_pcb_retention.json').write_text(json.dumps(rows,indent=2))
