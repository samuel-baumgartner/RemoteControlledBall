"""Final simple V8: actual side-drive poses and integral winder use."""
import os,sys,json,hashlib,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_simple as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_simple_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=bg.P(d.Params);m=d.Motion
ct={}
for node in ast.parse((R/'_v8_simple.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(node.value))
physical=ct['PRINTED']|ct['HARDWARE']
def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
ss={n:shape(d.getObject(n))for n in physical};r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':bg._GENERATOR_REVISION,'batches':{}}
def batch(label,sh,pairs,capture=False):
 rr=check_pairs(sh,pairs,workers=4);rows=[{'a':a,'b':b,'volume':v.volume}for(a,b),v in zip(pairs,rr)];passed=all(x['volume']>.02 for x in rows)if capture else all(x['volume']<.03 for x in rows)
 r['batches'][label]={'count':len(rows),'passed':passed,'rows':rows};(O/'extra_checks.json').write_text(json.dumps(r,indent=2))
fixed={'PendulumFrame','CapR','CapL','GBalancePod','GBalanceCover','GTrimCoins','GWSRetainerClip'};sh={n:ss[n]for n in fixed};pairs=[]
for side in('R','L'):
 for angle in range(0,361,15):
  setattr(m,'arm_angle_'+side.lower(),angle);d.recompute();assert not any('Invalid'in o.State or'Error'in o.State for o in d.Objects)
  for stem in('GArmGear','GSideExt','GArm','GArmPinion','SideMotor'):
   name=stem+side;key=name+str(angle);sh[key]=shape(d.getObject(name));pairs +=[(key,b)for b in fixed]
 setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
batch('actual_side_output_50poses',sh,pairs)
# Two-millimetre already-connected cable can drop vertically beside the broad
# straight centre; actual end lips block a rigid loop lifted five millimetres.
sh=dict(ss);entry=[];capture=[]
for name,(x,y0,y1,floor)in bg.sf_winder_specs(p).items():
 sign=-1 if name=='L' else 1;key='portal'+name;sh[key]=Part.makeCylinder(1.,115.-floor-.2,V(x+sign*4.25,(y0+y1)/2,floor+.2),V(0,0,1));entry +=[(key,n)for n in physical-{'ShellRightJ','ShellLeftJ'}]
 inner=3.25;outer=inner+2.+p.raceway_clearance;loop=bg.sf_stadium(x,y0,y1,outer,floor+.2,floor+2.5).cut(bg.sf_stadium(x,y0,y1,inner,floor+.1,floor+2.6));loop.translate(V(0,0,5));key='lifted'+name;sh[key]=loop;capture.append((key,'PendulumFrame'))
batch('2mm_connected_cable_top_entry',sh,entry);batch('three_integral_winder_lift_captures',sh,capture,True)
r['ready']=all(b['passed']for b in r['batches'].values());(O/'extra_checks.json').write_text(json.dumps(r,indent=2));print('FINAL_EXTRA',r['ready'],flush=True)
