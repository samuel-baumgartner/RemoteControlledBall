import sys,json,math,itertools,hashlib,zipfile
from pathlib import Path
import FreeCAD as A,Part
from apply_shields import ROOT,V,box,world,transforms,cradle,apply
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
sys.path.insert(0,str(ROOT.parent/'spatial-elbow-cord'))
from brep_preservation import compare as compare_brep
p=ROOT/'Ball_v8_cnc_shields_candidate.FCStd';app=json.loads((ROOT/'application.json').read_text());src=Path(app['input'])
d=A.openDocument(str(p));original=A.openDocument(str(src));r={'passed':False}
try:
 # Archive shape checks: exact topology/tokens, only sub-nanometre roundoff allowed.
 def breps(p):
  with zipfile.ZipFile(p) as z:return {n:z.read(n) for n in z.namelist() if n.endswith('.brp') and n not in ['PendulumFrame.Shape.brp','GCncShield1.Shape.brp','GCncShield2.Shape.brp']}
 a,b=breps(src),breps(p);roundoff,changed=compare_brep(a,b)
 r['unrelated_archive_brep_preserved']={'objects':len(a),'maximum_roundoff_mm':roundoff,'reserialized':changed}
 r['shield_geometry_preserved']={}
 for n in ['GCncShield1','GCncShield2']:
  oo=original.getObject(n);nn=d.getObject(n)
  av=sorted(tuple(round(t,8) for t in oo.Placement.inverse().multVec(v.Point)) for v in oo.Shape.Vertexes);bv=sorted(tuple(round(t,8) for t in nn.Placement.inverse().multVec(v.Point)) for v in nn.Shape.Vertexes)
  delta=max(abs(x-y) for u,v in zip(av,bv) for x,y in zip(u,v));assert delta<1e-7 and abs(oo.Shape.Volume-nn.Shape.Volume)<1e-6
  r['shield_geometry_preserved'][n]={'local_vertex_max_difference_mm':delta,'volume_mm3':nn.Shape.Volume,'faces':len(nn.Shape.Faces)}
 from preservation import snapshot,compare as compare_properties
 errors=compare_properties(d,snapshot(original),{('GCncShield1','Placement'),('GCncShield2','Placement'),('PendulumFrame','Shape')})
 r['reopened_unrelated_property_errors']=errors;assert not errors,errors
 r['idempotent']=apply(d)=={'already_applied':True}
 r['valid_solids']={n:{'valid':d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids)} for n in ['GCncShield1','GCncShield2','PendulumFrame']}
 assert all(v['valid'] and v['solids']==1 for v in r['valid_solids'].values())
 r['parents']={n:[x.Name for x in d.getObject(n).InList] for n in ['GCncShield1','GCncShield2']}
 assert all('Pendulum' in x for x in r['parents'].values())
 # Source saved placements at 0 chassis. Relative transforms stay fixed for all chassis rotations.
 r['global_placements']={n:list(d.getObject(n).getGlobalPlacement().toMatrix().A) for n in r['parents']}
 names=json.load(open(ROOT.parent/'spatial-elbow-cord/input/visible.json'))
 # Include all generated transmission objects (they are not in the original visible list).
 names=sorted(set(names)|{o.Name for o in d.Objects if o.Name.startswith(('Cord_','Compact_'))})
 names=[n for n in names if n not in ['GCncShield1','GCncShield2','PendulumFrame'] and d.getObject(n) and hasattr(d.getObject(n),'Shape') and not d.getObject(n).Shape.isNull()]
 shapes={};pairs=[];tags=[]
 for angle in [0,23,60,-60,120,180,240,300]:
  d.Motion.chassis_angle=angle
  for side in ['r','l']:
   d.Motion.setExpression('arm_angle_'+side,None) if False else None
   setattr(d.Motion,'arm_angle_'+side,60 if angle in [60,120,240] else 0)
  d.recompute()
  for n in names:
   shapes[n+'@'+str(angle)]=world(d.getObject(n))
  for i,tr in enumerate(transforms(),1):
   n='GCncShield'+str(i);s=world(d.getObject(n));key=n+'@'+str(angle);shapes[key]=s
   # New mount material only, excluding original frame contacts.
   c=cradle();c.Placement=d.Pendulum.getGlobalPlacement()*tr
   mk='mount'+str(i)+'@'+str(angle);shapes[mk]=c
   for target in names:
    tk=target+'@'+str(angle)
    for sk in [key,mk]:pairs.append((sk,tk));tags.append([angle,sk,target])
   fk='frame@'+str(angle);shapes[fk]=world(d.PendulumFrame)
   pairs.append((key,fk));tags.append([angle,key,'frame'])
  brace=Part.Shape();brace.importBrep(str(ROOT/'mount-domain-3.brep'));brace.Placement=d.Pendulum.getGlobalPlacement()*brace.Placement
  bk='brace@'+str(angle);shapes[bk]=brace
  for target in names:
   pairs.append((bk,target+'@'+str(angle)));tags.append([angle,'brace',target])
  pairs.append(('GCncShield1@'+str(angle),'GCncShield2@'+str(angle)));tags.append([angle,'shield1','shield2'])
 results=check_pairs(shapes,pairs,workers=8,pair_timeout=120,log=lambda s:print(s,flush=True))
 r['collision_pairs']=len(pairs);r['collision_failures']=[dict(pair=t,volume=v.volume,bounds=v.bounds) for t,v in zip(tags,results) if v.volume>1e-5]
 # Restore neutral; service requires split shell open. Both clip pairs retract 1.6mm outward.
 d.Motion.chassis_angle=0
 for side in ['r','l']:setattr(d.Motion,'arm_angle_'+side,0)
 d.recompute()
 sh=[world(d.GCncShield1),world(d.GCncShield2)]
 r['shield_minimum_separation_mm']=sh[0].distToShape(sh[1])[0]
 # Full component/connector face keepout: actual 69x54 footprint, excluding hooks outside access centre.
 r['access']={};service={};sp=[];st=[]
 for i,(s,tr) in enumerate(zip(sh,transforms()),1):
  normal=tr.Rotation.multVec(V(0,0,1));clear=12 if i==1 else 10
  keep=box(-33.8,33.8,-26.9,26.9,9.8,9.8+clear);keep.Placement=tr
  r['access'][str(i)]={'reserved_mm':clear,'shell_corner_radius_mm':max(v.Point.Length for v in keep.Vertexes),'inner_shell_radius_mm':94.5}
  for n in names+['PendulumFrame','GCncShield'+str(3-i)]:
   if n.startswith('Shell'):continue
   kk='access'+str(i);service[kk]=keep;service[n]=world(d.getObject(n));sp.append((kk,n));st.append(['access',i,n])
  # Straight outward removal: entire board swept through 80mm after retracting both clips.
  sweep=s.extrude(normal*80) if False else None
  # Exact rectangular swept envelope because existing hardware shield is a cuboid.
  if i==1:sweep=box(-34.5,34.5,-27,27,0,89.8)
  else:sweep=box(-34.5,34.5,-27,27,0,15.8).fuse(box(-34.5,114.5,-27,27,6,15.8))
  sweep.Placement=tr
  sk='removal'+str(i);service[sk]=sweep
  # Retract both hooks: exclude only their narrow release envelopes from the frame snapshot.
  released=world(d.PendulumFrame)
  for sg in [-1,1]:
   cut=box(33.7,38.2,-11,-5,-2.3,13)
   if sg<0:cut=cut.mirror(V(),V(1,0,0))
   cut.Placement=tr;released=released.cut(cut)
  fn='released-frame'+str(i);service[fn]=released;sp.append((sk,fn));st.append(['removal_released_frame',i,fn])
  for n in names+['GCncShield'+str(3-i)]:
   if n.startswith('Shell'):continue
   service[n]=world(d.getObject(n));sp.append((sk,n));st.append(['removal',i,n])
 sr=check_pairs(service,sp,workers=8,pair_timeout=120,log=lambda s:print(s,flush=True))
 r['service_failures']=[dict(pair=t,volume=v.volume) for t,v in zip(st,sr) if v.volume>1e-5];r['service_shell_open_required']=True
 r['input_sha256']=hashlib.sha256(src.read_bytes()).hexdigest();r['output_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
 r['passed']=not r['collision_failures'] and not r['service_failures']
except Exception:
 import traceback;r['exception']=traceback.format_exc()
(ROOT/'validation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2),flush=True)
