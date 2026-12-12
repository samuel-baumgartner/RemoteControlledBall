import FreeCAD as A,Part,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
d=A.openDocument(str(root.parent/'cnc-shield-spacing/Ball_v8_spatial_elbows_connected.FCStd'))
motors=['MainMotor','WSMotor','SideMotorR','SideMotorL']
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement();return s
shapes={};pairs=[]
V=A.Vector
for m in motors:
 motor=world(d.getObject(m));o=d.getObject(m);center=motor.BoundBox.Center
 for n in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL']:shapes[n]=world(d.getObject(n))
 for kind in ['t','r']:
  for axis in [V(1,0,0),V(0,1,0),V(0,0,1)]:
   for sign in [-1,1]:
    s=motor.copy()
    if kind=='t':s.translate(axis*.8*sign)
    else:s.rotate(center,axis,2*sign)
    key=m+kind+str(tuple(axis))+str(sign);shapes[key]=s
    for n in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL']:pairs.append((key,n))
res=check_pairs(shapes,pairs,workers=6,pair_timeout=120)
(root/'baseline-dof.json').write_text(json.dumps([dict(pair=p,mm3=r.volume) for p,r in zip(pairs,res)],indent=2))
for m in motors:
 print(m,[(p[0][len(m):],round(r.volume,2),p[1]) for p,r in zip(pairs,res) if p[0].startswith(m) and r.volume>1e-5],flush=True)
