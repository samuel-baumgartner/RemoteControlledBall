import os,sys,json,ast,math
from pathlib import Path
import FreeCAD as A,Part
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
import ballgen8_screwfree as old,ballgen8_simple as bg
from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v8.FCStd'));p=bg.P(d.Params);out={'batches':{},'release':[]}
def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
contract={}
for node in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):contract[t.id]=set(ast.literal_eval(node.value))
ss={n:shape(d.getObject(n))for n in contract['PRINTED']|contract['HARDWARE']}
def check(name,sh,pairs):
 rr=check_pairs(sh,pairs,workers=4);out['batches'][name]=[{'a':a,'b':b,'volume':r.volume}for(a,b),r in zip(pairs,rr)];(O/'mechanisms.json').write_text(json.dumps(out,indent=2))
sh={};pairs=[]
for side,sg in [('R',1),('L',-1)]:
 s0=bg.simple_side_ext(p,sg)
 for release in (0.,.15,.3,.45,.6):
  s=bg.simple_side_ext(p,sg,release);out['release'].append({'part':side,'release':release,'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'delta':s.Volume-s0.Volume})
 for distance in(0.,.2,.5,1.,2.,4.,8.,15.,25.,35.):
  key=side+str(distance);s=ss['GArm'+side].copy();s.translate(V(sg*distance,0,0));sh[key]=s;sh['ext'+side]=bg.simple_side_ext(p,sg,.6);pairs.append((key,'ext'+side))
check('arm_entry',sh,pairs)
# Real saved WS geometry, sampled every5degrees; new wire loops and spool solids.
sh={};pairs=[]
for name,q in zip(('R','L','Main'),bg.simple_winder_parts(p)):
 sh['spool'+name]=q;x,y0,y1,floor=bg.sf_winder_specs(p)[name]
 inner=3.25;outer=inner+2.+p.raceway_clearance
 sh['wire'+name]=bg.sf_stadium(x,y0,y1,outer,floor+.2,floor+2.5).cut(bg.sf_stadium(x,y0,y1,inner,floor+.1,floor+2.6))
 sh['entry'+name]=bg.sf_stadium(x,y0+5.5,y1-5.5,outer,floor+.2,110.).cut(bg.sf_stadium(x,y0+5.5,y1-5.5,inner,floor+.1,110.1))
 for suffix in('spool','wire'):
  for n in ('ShellRightJ','ShellLeftJ','MainMotor','SideMotorR','SideMotorL','GBoard_cnc','GBoard_steck','GBoard_stepdown','GMainPinionFork'):
   sh[n]=ss[n];pairs.append((suffix+name,n))
for angle in range(-90,91,5):
 for n in('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'):
  key=n+str(angle);q=ss[n].copy();q.rotate(V(),V(0,1,0),-angle);sh[key]=q
  for name in('R','L','Main'):
   pairs.append((key,'spool'+name));pairs.append((key,'wire'+name))
check('winding',sh,pairs)
print('MECHANISMS_DONE',flush=True)
