"""Read-only aggregate-vs-solid classifier and sweep-input coverage probe."""
from pathlib import Path
import os,sys,json,hashlib
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator')]
import ballgen8_functional,ballgen8_screwfree as bg
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params);g=bg.ws_geom(p)
s=bg.arm_turning_solid(p);model=bg.motor_model0(p);print('AGGREGATE',s.ShapeType,len(s.Solids),s.Volume,'model_missing',model.cut(s).Volume,flush=True)
r={'source':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'shape_type':s.ShapeType,'solids':len(s.Solids),'model_missing':model.cut(s).Volume,'points':[]}
ys=[g['y0']+.2,(g['y0']+g['yf'])/2,g['yf']-.2,g['yf']+.2]
for y in ys:
 for x,z in [(0,0),(0,-g['d']),(20,-g['d']),(0,-g['d']+20),(0,-g['d']-20)]:
  q=App.Vector(x,y,z);a=s.isInside(q,1e-7,False);b=any(t.isInside(q,1e-7,False)for t in s.Solids);row={'point':[x,y,z],'aggregate':a,'any_solid':b};r['points'].append(row);print(row,flush=True)
(O/'v8_classifier_peer.json').write_text(json.dumps(r,indent=2))
