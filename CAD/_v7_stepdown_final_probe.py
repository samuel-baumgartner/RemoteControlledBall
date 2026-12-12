"""Find a retained PCB stand position clear of complete swinging coin cradle."""
import os,sys,json
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
root=Path(__file__).resolve().parent;out=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'_v7_functional_candidate.FCStd'));p=d.getObject('Params');shapes={};pairs=[];report={}
for name in ('ShellRightJ','ShellLeftJ','GBoard_cnc','GBoard_steck','MainMotor','SideMotorR','SideMotorL','WSMotor','PendulumFrame'):shapes[name]=d.getObject(name).Shape.copy()
for dep in (68.5,70.5):
 p.stepdown_d=dep;wrapped=bg.P(p);key='board'+str(dep);shapes[key]=bg.board_box(wrapped,'stepdown');stand=bg.stepdown_stand(wrapped);shapes['stand'+str(dep)]=stand
 report[key]={'stand_valid':stand.isValid(),'stand_solids':[s.Volume for s in stand.Solids]}
 for n in ('ShellRightJ','ShellLeftJ','GBoard_cnc','GBoard_steck','MainMotor','SideMotorR','SideMotorL','WSMotor'):pairs.append((key,n))
 pairs.append(('stand'+str(dep),'PendulumFrame'))
 for angle in range(-90,91,3):
  tag='swing'+str(angle)
  if tag not in shapes:
   s=d.getObject('BatteryCase').Shape.copy();s.rotate(App.Vector(),App.Vector(0,1,0),-angle);shapes[tag]=s
  pairs.append((key,tag))
rs=check_pairs(shapes,pairs,workers=4)
report['pairs']=len(pairs);report['checks']=[{'a':a,'b':b,'volume':r.volume,'bounds':r.bounds} for (a,b),r in zip(pairs,rs) if r.volume>.05]
(out/'v7_stepdown_final_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
