import os,json,sys
from pathlib import Path
import FreeCAD as App,Part
import ballgen8_functional
import ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(R/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));s.Params.ws_side_bottom=-49.5;s.Params.ws_hub_length=4.2;p=bg.P(s.Params)
case=bg.arm_outer0(p).cut(bg.arm_cavity0(p));keeper=bg.sf_ws_motor_keeper(p)
r={'motor_restraint':[],'released_keeper':[]}
for angle in [-90,-75,-60,-45,-30,0,30,45,60,75,90]:
 shapes={'case':bg.ry(case,angle),'keeper':bg.ry(keeper,angle),'frame':s.PendulumFrame.Shape};pairs=[];keys=[]
 for axis in range(3):
  for sign in [-1,1]:
   key=str(axis)+':'+str(sign);delta=[0,0,0];delta[axis]=sign*1.0
   sh=bg.ry(s.WSMotor.Shape.copy(),angle);sh.translate(App.Rotation(App.Vector(0,1,0),-angle).multVec(App.Vector(*delta)));shapes[key]=sh;keys.append(key)
   pairs.extend((key,n)for n in ('case','keeper','frame'))
 rr=check_pairs(shapes,pairs,workers=3)
 for k,key in enumerate(keys):
  values=[x.volume for x in rr[k*3:k*3+3]];r['motor_restraint'].append({'angle':angle,'axis_sign':key,'overlap_by_case_keeper_frame':values,'blocked':sum(values)>.001})
for dd in [0,.5,1,2,3,5,8,16]:
 sh=bg.sf_ws_motor_keeper(p,.8);sh.translate(App.Vector(0,0,-dd));rr=check_pairs({'keeper':sh,'case':case,'motor':s.WSMotor.Shape},[('keeper','case'),('keeper','motor')],workers=2);r['released_keeper'].append({'d':dd,'overlaps':[x.volume for x in rr],'one_body':len(sh.Solids)==1})
r['ready']=all(x['blocked']for x in r['motor_restraint'])and all(max(x['overlaps'])<.001 and x['one_body']for x in r['released_keeper'])
(O/'ws_restraint.json').write_text(json.dumps(r,indent=2));print('WS_RESTRAINT_READY',r['ready'],'FAILURES',[x for x in r['motor_restraint']if not x['blocked']],flush=True)
