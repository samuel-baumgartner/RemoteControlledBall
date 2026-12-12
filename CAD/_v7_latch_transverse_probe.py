"""Test actual cap boss overlap and an elastic main latch tongue on checkpoint geometry."""
import os,json,sys,math
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
root=Path(__file__).resolve().parent;out=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'_v7_geometry_diagnostic.FCStd'));p=d.getObject('Params');raw=d.getObject('PendulumFrameRaw').Shape
solids=sorted(raw.Solids,key=lambda s:s.Volume,reverse=True);base=solids[0];hook=next(s for s in solids[1:] if 24<s.Volume<25)
he=bg.holder_end(bg.P(p));long=[]
for y,z in bg.cap_mount_points(bg.P(p)):
 boss=Part.makeCylinder(4,he-66.,App.Vector(66,y,z),App.Vector(1,0,0)).cut(Part.makeCylinder(1.25,6.7,App.Vector(he-6.5,y,z),App.Vector(1,0,0)))
 long.extend([boss,boss.mirror(App.Vector(),App.Vector(1,0,0))])
longs=Part.makeCompound(long);union=raw.fuse(longs)
report={'long_cap_union_valid':union.isValid(),'long_cap_union_solids':[s.Volume for s in union.Solids],'cap_root_overlap':[]}
for i,b in enumerate(long):
 if b.BoundBox.YMax<0:report['cap_root_overlap'].append({'piece':i,'common':base.common(b).Volume})
shapes={'base':base,'hook':hook,'motor':d.getObject('MainMotor').Shape}
for n in ['GBoard_cnc','GBoard_steck','GBoard_stepdown']:shapes[n]=d.getObject(n).Shape
pp=bg.P(p);mr,c,w,zi,zo,yo,yedge=bg.main_geom(pp);yc=yo-c;ya=max(yc-3.5,yedge+.05)
rotate=App.Rotation(App.Vector(1,0,0),pp.main_tilt)
tip=rotate.multVec(App.Vector(0,ya+1.0,zi+.05-.15));xa=pp.main_latch_x-pp.latch_tongue_width/2+.5;xb=pp.main_latch_x+pp.latch_tongue_width/2-.5
pairs=[];clearances={}
for idx,rootx in enumerate((-15.,-14.,-13.)):
 key='tongue'+str(idx);end=App.Vector(0,-32.4,66.2);delta=end-tip;direction=delta.normalize();normal=App.Vector(0,-direction.z,direction.y);a=tip-direction*.4;b=end+direction*.4
 pts=[a+normal*.6,a-normal*.6,b-normal*.6,b+normal*.6];shape=bg.prism([(q.y,q.z) for q in pts],'yz',xa,xb)
 shape=shape.common(bg.box(-100,100,-100,-32.,0,100))
 # A long transverse cantilever carries the diagonal lip; only its left end roots.
 leaf=bg.box(rootx,xb,-32.9,-32.,65.9,67.1)
 pad=bg.box(rootx-1,rootx+2,-32.2,-30.95,64.4,67.6)
 shape=shape.fuse(leaf).fuse(pad)
 # Extend the lip backbone above the motor, then remove only the rigid insertion envelope.
 extra=bg.rx(bg.box(xa,xb,ya+.4,yc+.1,zi+.0,zi+1.2),pp.main_tilt)
 shape=shape.fuse(extra)
 clearhalf=bg.rx(bg.box(-100,100,-150,150,21.35,150),pp.main_tilt)
 shape=shape.common(clearhalf);shapes[key]=shape
 local=[rotate.inverted().multVec(v.Point).z for v in shape.Vertexes]
 clearances[key]={'motor_top_penetration_bound':max(0,21.15-min(local)),'root_x':rootx}
 for other in ('base','hook','motor','GBoard_cnc','GBoard_steck','GBoard_stepdown'):pairs.append((key,other))
 for distance in (1,2,3,4,5,8,12,20,35,60):
  mk='motor'+str(distance)
  if mk not in shapes:
   m=shapes['motor'].copy();m.translate(rotate.multVec(App.Vector(0,-distance,0)));shapes[mk]=m
  pairs.append((key,mk))
rs=check_pairs(shapes,pairs,workers=3)
report['candidate_union_solids']={key:[q.Volume for q in union.fuse(shape).Solids] for key,shape in shapes.items() if key.startswith('tongue')}
report['tongue_checks']=[{'tongue':a,'other':b,'volume':r.volume,'bounds':r.bounds} for (a,b),r in zip(pairs,rs)]
report['tongue_bounds']=clearances
(out/'v7_retention_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
