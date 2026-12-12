import FreeCAD as App
from pathlib import Path
import math,json,os
root=Path(__file__).parent
d=App.openDocument(str(root/'Ball_v8.FCStd'))
p=d.getObject('Params')
he=float(p.side_stepper_position+p.motor_length+p.motor_clearance)
frame=d.getObject('PendulumFrame').Shape
out={}
for side in (-1,1):
 sites=[]
 for r in (24,26,28,30,31):
  for a in range(0,360,10):
   y,z=r*math.cos(math.radians(a)),r*math.sin(math.radians(a))
   ok=[]
   for dx in (-0.1,-1,-2,-3,-5,-7,-9):
    ok.append(frame.isInside(App.Vector(side*(he+dx),y,z),0.01,True))
   if sum(ok)>=4:
    sites.append(dict(r=r,a=a,y=y,z=z,solid=ok))
 out[str(side)]=sites
print('CAP_SITES',json.dumps(out),flush=True)
for n in ['PendulumFrame','BatteryCase','CapR','CapL','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','MainGear','WSGearPrint']:
 s=d.getObject(n).Shape
 print('PART',n,'solids',len(s.Solids),'vols',[round(x.Volume,2) for x in s.Solids],flush=True)
 print('BOUNDS',n,s.BoundBox,flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'v8_mount_probe.json').write_text(json.dumps(out,indent=2))
