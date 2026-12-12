"""Actual4stockstatormounts: small escapes first, larger only if still free."""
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
sh={n:world(d.getObject(n)) for n in physical};r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':bg._GENERATOR_REVISION,'checker_sha256':hashlib.sha256((R/'tools/parallel_collision.py').read_bytes()).hexdigest(),'rows':[],'pair_volumes':[],'summary':{},'pairs':0,'scope':'Stator torque excludes its actual own rotor shaft, so a D-key cannot fake torque reaction.'}
assert r['checker_sha256']=='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
poses=[];pairs=[]
for name in ('SideMotorR','SideMotorL','MainMotor','WSMotor'):
 for axis,label in enumerate(('X','Y','Z')):
  for sign in (-1,1):
   vector=App.Vector(*(sign if i==axis else 0 for i in range(3)));key=name+label+str(sign)+'-.5';s=sh[name].copy();s.translate(vector*.5);sh[key]=s;poses.append({'key':key,'motor':name,'motion':label+('+' if sign>0 else '-'),'distance':.5,'vector':list(vector)})
   pairs.extend((key,other) for other in physical-{name})
 raw=d.getObject(name+'ShaftD');shaft=raw.Shape.copy();shaft.Placement=d.getObject(name).getGlobalPlacement().multiply(raw.Placement);body=sh[name].cut(shaft)
 if name.startswith('Side'):c=App.Vector(0,p.arm_axis_y,p.arm_axis_z);axis=App.Vector(1,0,0)
 elif name=='MainMotor':c=bg.sf_main_center(p);axis=App.Vector(1,0,0)
 else:c=App.Vector(0,0,-bg.ws_geom(p)['d']);axis=App.Vector(0,1,0)
 for angle in (-1.,1.):
  key=name+'torque'+str(angle);s=body.copy();s.rotate(c,axis,angle);sh[key]=s;poses.append({'key':key,'motor':name,'motion':'stator torque','angle':angle,'removed_rotor_volume':sh[name].Volume-body.Volume});pairs.extend((key,other) for other in physical-{name})
def collect(pairs,poses):
 rr=check_pairs(sh,pairs,workers=3);r['pairs']+=len(pairs);r['pair_volumes'].extend({'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,rr));rows=[]
 for pose in poses:
  contacts=[{'part':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,rr) if a==pose['key'] and v.volume>.05];rows.append(dict(pose,contacts=contacts))
 r['rows'].extend(rows);(O/'v7_stator_restraint.json').write_text(json.dumps(r,indent=2));return rows
rows=collect(pairs,poses)
free=[row for row in rows if not row['contacts'] and row['motion']!='stator torque']
for distance in (1.,2.,5.,10.):
 if not free:break
 poses=[];pairs=[]
 for old in free:
  key=old['motor']+old['motion']+'-'+str(distance);s=sh[old['motor']].copy();s.translate(App.Vector(*old['vector'])*distance);sh[key]=s;poses.append(dict(old,key=key,distance=distance));pairs.extend((key,other) for other in physical-{old['motor']})
 rows=collect(pairs,poses);free=[row for row in rows if not row['contacts']]
for name in ('SideMotorR','SideMotorL','MainMotor','WSMotor'):
 r['summary'][name]={}
 for direction in ('X-','X+','Y-','Y+','Z-','Z+'):
  found=[row for row in r['rows'] if row['motor']==name and row['motion']==direction and row['contacts']];r['summary'][name][direction]=found[0] if found else None
 r['summary'][name]['torque']=[row for row in r['rows'] if row['motor']==name and row['motion']=='stator torque']
r['ready']=all(r['summary'][name][direction] and r['summary'][name][direction]['distance']<=1. for name in r['summary'] for direction in ('X-','X+','Y-','Y+','Z-','Z+')) and all(row['contacts'] for name in r['summary'] for row in r['summary'][name]['torque']);(O/'v7_stator_restraint.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
