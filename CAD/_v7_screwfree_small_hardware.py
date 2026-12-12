"""Verify actual relocated switch seating against installed physical parts."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as App
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v4/Ball_v7.FCStd';d=App.openDocument(str(src));physical=set()
for n in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)and t.id in ('PRINTED','HARDWARE')for t in n.targets):physical.update(ast.literal_eval(n.value))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
sh={n:world(d.getObject(n))for n in physical};pairs=[];poses=[]
for n in ('GSwitchA','GSwitchB','GBoard_cnc','GBoard_steck','GBoard_stepdown','GXT60','Battery'):
 for axis,label in enumerate(('X','Y','Z')):
  for sign in (-1,1):
   key=n+label+str(sign);s=sh[n].copy();s.translate(App.Vector(*(sign*.5 if j==axis else 0 for j in range(3))));sh[key]=s;poses.append((key,n,label,sign));pairs.extend((key,other)for other in physical-{n})
rr=check_pairs(sh,pairs,workers=3);rows=[]
for key,n,label,sign in poses:rows.append({'part':n,'direction':label+('+'if sign>0 else '-'),'distance_mm':.5,'contacts':[{'part':b,'volume':v.volume,'bounds':v.bounds}for(a,b),v in zip(pairs,rr)if a==key and v.volume>.01]})
r={'ready':all(q['contacts']for q in rows),'model_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'rows':rows,'pair_volumes':[{'a':a,'b':b,'volume':v.volume}for(a,b),v in zip(pairs,rr)]};(O/'v7_small_hardware_capture.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
