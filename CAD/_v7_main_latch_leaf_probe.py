"""Test a proper parallel cantilever tongue, rooted in the surviving main holder."""
import os,sys,json
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
root=Path(__file__).resolve().parent;out=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'_v7_geometry_diagnostic.FCStd'));p=bg.P(d.getObject('Params'));raw=d.getObject('PendulumFrameRaw').Shape
parts=sorted(raw.Solids,key=lambda s:s.Volume,reverse=True);base=parts[0];hook=next(s for s in parts[1:] if 24<s.Volume<25)
mr,c,w,zi,zo,yo,yedge=bg.main_geom(p);yc=yo-c;ya=max(yc-3.5,yedge+.05);tipy=ya+1.0;xa=p.main_latch_x-p.latch_tongue_width/2+.5;xb=p.main_latch_x+p.latch_tongue_width/2-.5
rot=App.Rotation(App.Vector(1,0,0),p.main_tilt);barehooks=bg.rx(bg.main_latch_hooks(p),p.main_tilt);body=raw.cut(barehooks)
shapes={'base':base,'hook':hook,'rigid_frame':body,'motor':d.getObject('MainMotor').Shape}
for n in ('GBoard_cnc','GBoard_steck','GBoard_stepdown'):shapes[n]=d.getObject(n).Shape
pairs=[];report={}
for idx,rooty in enumerate((-40.,-39.,-38.)):
 key='leaf'+str(idx)
 leaf=bg.box(xa,xb,tipy-.6,rooty+1.5,24.3,25.5)
 post=bg.box(xa,xb,tipy-.6,tipy+.6,21.25,25.5)
 anchor=bg.box(xa,xb,rooty-1.5,rooty+1.5,25.2,27.0)
 shape=bg.rx(leaf.fuse(post).fuse(anchor),p.main_tilt);shapes[key]=shape
 report[key]={'valid':shape.isValid(),'frame_union_solids':[s.Volume for s in raw.fuse(shape).Solids],'thickness':1.2,'root_y':rooty,'tip_y':tipy}
 for other in ('base','hook','motor','GBoard_cnc','GBoard_steck','GBoard_stepdown'):pairs.append((key,other))
for distance in (0,1,2,3,4,5,8,12,20,35,60):
 name='motor'+str(distance);m=shapes['motor'].copy();m.translate(rot.multVec(App.Vector(0,-distance,0)));shapes[name]=m
 pairs.append((name,'rigid_frame'))
 for key in ('leaf0','leaf1','leaf2'):pairs.append((name,key))
rs=check_pairs(shapes,pairs,workers=3)
report['checks']=[{'a':a,'b':b,'volume':r.volume,'bounds':r.bounds} for (a,b),r in zip(pairs,rs)]
report['main_insertion_direction']=list(rot.multVec(App.Vector(0,-1,0)))
report['snap_lip_deflection_bound_mm']=p.latch_hook_depth
(out/'v7_main_latch_leaf_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
