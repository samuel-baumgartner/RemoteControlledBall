"""Bound WS stator rear retention across its actual saved orbit."""
import os,sys,json,hashlib,ast
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v5/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params);contract={}
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for target in node.targets:
   if isinstance(target,ast.Name) and target.id in ('PRINTED','HARDWARE'):contract[target.id]=set(ast.literal_eval(node.value))
physical=contract['PRINTED']|contract['HARDWARE']
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':bg._GENERATOR_REVISION,'checker_sha256':hashlib.sha256((R/'tools/parallel_collision.py').read_bytes()).hexdigest(),'rows':[],'pairs':0}
for angle in range(-90,91,18):
 d.Motion.swing=angle;d.recompute();sh={n:world(d.getObject(n)) for n in physical};directions=[('Y-',App.Vector(0,-1,0))]
 if angle in (-90,0,90):directions=[(a+sg,App.Vector(*(sign if i==axis else 0 for i in range(3)))) for axis,a in enumerate(('X','Y','Z')) for sg,sign in (('-',-1),('+',1))]
 for label,v in directions:
  row={'swing_deg':angle,'direction':label,'samples':[],'minimum_positive_mm':None}
  for distance in (.5,1.,2.,5.,10.):
   key='probe';s=sh['WSMotor'].copy();s.translate(v*distance);sh[key]=s;pairs=[(key,n) for n in physical-{'WSMotor'}];rr=check_pairs(sh,pairs,workers=3);r['pairs']+=len(pairs);contacts=[{'part':b,'volume':q.volume,'bounds':q.bounds} for (a,b),q in zip(pairs,rr) if q.volume>.05];row['samples'].append({'distance':distance,'contacts':contacts,'pair_volumes':[{'a':a,'b':b,'volume':q.volume} for (a,b),q in zip(pairs,rr)]})
   if contacts:row['minimum_positive_mm']=distance;break
  r['rows'].append(row);(O/'v7_ws_stator_restraint.json').write_text(json.dumps(r,indent=2))
d.Motion.swing=0.;d.recompute();r['ready']=all(row['minimum_positive_mm'] is not None and row['minimum_positive_mm']<=1. for row in r['rows']);r['neutral_restored']=float(d.Motion.swing)==0.;(O/'v7_ws_stator_restraint.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
