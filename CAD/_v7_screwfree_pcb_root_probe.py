import FreeCAD as App,Part,os,sys,json,itertools
from pathlib import Path
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
d=App.openDocument(str(R/'validation_v7_screwfree/checkpoint/Ball_v7.FCStd'));P=bg.P(d.Params)
trim=sorted(d.PendulumTrimmed.Shape.Solids,key=lambda s:s.Volume,reverse=True);sh={'base':trim[0],'pcb':trim[1]};pairs=[]
for n in ('GCapFrameMounts','GMainThrustFork','GMainLatchHooks','GMainLatchSupport'):
 for i,s in enumerate(d.getObject(n).Shape.Solids):
  key=n+str(i);sh[key]=s;pairs.append((key,'pcb'))
for z in (47.,49.,51.,53.):
 parts=[]
 for side in (-1,1):
  xa,xb=sorted((side*34.5,side*37.1));parts.append(bg.box(xa,xb,17.2,18.6,21.,z+2.4));parts.append(bg.box(xa,xb,17.8,25.,z,z+2.4))
 n='bridge'+str(z);sh[n]=bg.fuse(parts);pairs.extend(((n,'base'),(n,'pcb')))
 for other in ('MainMotor','SideMotorR','SideMotorL','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','GXT60','ShellRightJ','ShellLeftJ'):
  sh[other]=d.getObject(other).Shape.copy();pairs.append((n,other))
rs=check_pairs(sh,pairs,workers=4);r={'nearest':str(trim[0].distToShape(trim[1])),'roots':[{'a':a,'b':b,'volume':q.volume,'bounds':q.bounds} for (a,b),q in zip(pairs,rs)]}
# Cheap13-pose clearance before considering regeneration; full audit later.
cradle=bg.case_outer(P).cut(bg.case_cavity(P)).fuse(bg.case_snap(P));moving={'case':cradle,'motor':d.WSMotor.Shape.copy(),'cover0':bg.coin_retainer(P,0),'cover1':bg.coin_retainer(P,1),'pinion':d.WSGearPrint.Shape.copy()};pairs=[]
for a in range(-90,91,15):
 for n,s in moving.items():
  key=n+str(a);q=s.copy();q.rotate(App.Vector(),App.Vector(0,1,0),-a);sh[key]=q
  for z in (47.,49.,51.,53.):pairs.append((key,'bridge'+str(z)))
rs=check_pairs(sh,pairs,workers=4);r['moving_hits']=[{'a':a,'b':b,'volume':q.volume,'bounds':q.bounds} for (a,b),q in zip(pairs,rs) if q.volume>.01]
(O/'pcb_root_probe.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
