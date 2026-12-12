import os,sys,json
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/diagnostic_014512/Ball_v8_failed_recompute.FCStd'));p=bg.P(d.Params)
frame=Part.Shape();frame.read(str(R/'screwfree_v8/diagnostic_014512/fresh_corrected_frame.brep'))
mounts={'GBoard_cnc':bg.cnc_stand(p).common(frame),'GXT60':bg.sf_safe_union([bg.xt60_cradle(p)[0],bg.xt60_cradle(p)[2]]).common(frame),'GBoard_steck':bg.esp_mount(p).common(frame)}
r={'parts':{},'samples':[]}
for name,mount in mounts.items():r['parts'][name]={'mount_volume':mount.Volume,'valid':mount.isValid()}
sh={'frame':frame,**{n+'_mount':s for n,s in mounts.items()}};pairs=[]
for part in('GBoard_cnc','GXT60'):
 for delta in(.8,1,1.2,1.5,2,3,4,6,8,12,20,40):
  key=part+'_'+str(delta);shape=d.getObject(part).Shape.copy();shape.translate(App.Vector(-delta,0,0)if part=='GBoard_cnc'else App.Vector(0,0,-delta));sh[key]=shape;pairs.extend([(key,'frame'),(key,part+'_mount')])
for part,k in [('GBoard_cnc','cnc'),('GBoard_steck','steck')]:
 rot=bg.rot(bg.board(p,k)['th']).Rotation
 for axis in range(3):
  for sign in(-1,1):
   key=part+'_local'+str(axis)+':'+str(sign);delta=[0,0,0];delta[axis]=sign*.8;shape=d.getObject(part).Shape.copy();shape.translate(rot.multVec(App.Vector(*delta)));sh[key]=shape;pairs.extend([(key,'frame'),(key,part+'_mount')])
rows=check_pairs(sh,pairs,workers=3)
for pair,row in zip(pairs,rows):r['samples'].append({'pair':pair,'volume':row.volume,'bounds':row.bounds});print(pair,row.volume,row.bounds,flush=True)
(O/'small_bounds_probe.json').write_text(json.dumps(r,indent=2))
