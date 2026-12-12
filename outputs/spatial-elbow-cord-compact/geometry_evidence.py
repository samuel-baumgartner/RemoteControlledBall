from build import *
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));src=A.openDocument(str(SOURCE));k=json.loads((ROOT/'kinematics.json').read_text());r={'passed':False,'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'preserved':[],'internal_motors':[],'sphere_clearance_bounds_mm':{},'cross_side_continuous_halfspace_bounds_mm':{},'frame_envelopes':{}}
for o in src.Objects:
 if not hasattr(o,'Shape') or not o.Shape.Solids or o.TypeId=='App::Part':continue
 if o.Name in ['PendulumFrame','GCncShield1','GCncShield2','GArmR','GArmL','GArmLinkR','GArmLinkL','Compact_fore_R','Compact_fore_L','Compact_retainer1_R','Compact_retainer1_L','Compact_pin2_R','Compact_pin2_L','Compact_clip2_R','Compact_clip2_L','GElbowR','GElbowL']:continue
 n=d.getObject(o.Name);assert n is not None,o.Name
 a=neutral(o);b=neutral(n);assert abs(a.Volume-b.Volume)<1e-5 and abs(a.Area-b.Area)<1e-4,o.Name
 assert (len(a.Faces),len(a.Edges),len(a.Solids))==(len(b.Faces),len(b.Edges),len(b.Solids)),o.Name
 r['preserved'].append(o.Name)
for side in ['R','L']:
 c=Part.makeBox(104,600,600,V(0 if side=='R' else -104,-300,-300))
 old=neutral(src.getObject('GElbow'+side)).common(c)
 new=Part.makeCompound([neutral(d.getObject(n)) for n in ['GElbow'+side,'Cord_root_output_'+side,'Cord_fold_output_'+side]]).common(c)
 assert abs(old.Volume-new.Volume)<1e-5,(side,old.Volume,new.Volume)
 r['internal_motors'].append({'side':side,'domain':'0<=abs(x)<=104, including original outer-bearing shaft fit','original_volume':old.Volume,'retained_volume':new.Volume})
assert k['TipPointR']==json.loads((SOURCE.parent/'kinematics.json').read_text())['TipPointR']
Amin=min(116,116*math.cos(math.radians(50))+H.dot(U)*math.sin(math.radians(50)))
combined=A.BoundBox();half=1e6
for fr,ns in k['groups']['R'].items():
 bb=A.BoundBox()
 for n in ns+(['GArmR','Compact_pin1_R','Compact_retainer1_R','Compact_clamp_R'] if fr=='shoulder' else []):
  z=neutral(d.getObject(n));box=z.BoundBox;bb.add(box);combined.add(box)
  if fr in ['root','fore']:
   bound=Amin+box.XMin-116-97.5
   if fr=='fore':u=32+max(math.hypot(y-J.y,zz-J.z) for y in [box.YMin,box.YMax] for zz in [box.ZMin,box.ZMax])
   else:u=max(0,max(V(0,y-H.y,zz-H.z).dot(U) for y in [box.YMin,box.YMax] for zz in [box.ZMin,box.ZMax]))
   hh=116+min(0,box.XMin-116)-math.sin(math.radians(50))*u
  else:bound=box.XMin-97.5;hh=box.XMin
  if n not in ['Cord_root_output_R','Cord_fold_output_R']:
   assert bound>0,(n,bound);r['sphere_clearance_bounds_mm'][n]=bound
  assert hh>0,(n,hh);r['cross_side_continuous_halfspace_bounds_mm'][n]=hh;half=min(half,hh)
 r['frame_envelopes'][fr]={'min':[bb.XMin,bb.YMin,bb.ZMin],'max':[bb.XMax,bb.YMax,bb.ZMax],'size':[bb.XLength,bb.YLength,bb.ZLength]}
r['cross_side_continuous_separation_bound_mm']=2*half
# Actual projection of all root-rigid new hardware on S, including supports, bearings and keepers.
b=A.BoundBox()
for n in k['groups']['R']['root']:
 z=neutral(d.getObject(n));z.Placement=A.Placement(V(),A.Rotation(S,V(0,0,1)));b.add(z.BoundBox)
r['root_axis_span_mm']=b.ZLength
external=[neutral(d.getObject(n)) for g in k['groups']['R'].values() for n in g if n not in ['Cord_root_output_R','Cord_fold_output_R']]+[neutral(d.GArmR)]
b=A.BoundBox()
for z in external:b.add(z.BoundBox)
r['external_neutral_axial_span_mm']=b.XLength;r['external_neutral_min_x']=b.XMin;r['external_neutral_max_x']=b.XMax
assert b.XLength<=43.6 and r['root_axis_span_mm']<=64
r['shell_bound_scope']='Continuous root0..50, all distal X folds, any common shoulder/chassis rotation about originX; shell inside radius97.5 sphere. Preserved internal actuator shafts use exact environment checks.'
r['cross_side_bound_scope']='Continuous independent root0..50/fold-35..35 on both sides. SU radius of forearm bounding box bounds all X folds. Common shoulder/chassis X rotations preserve separating X halfspaces.'
assert json.loads((ROOT/'elbow-delta-manifest.json').read_text())['passed']
r['shield_integrated_preservation']='Exact neutral BREP hashes and full placement/expression/metadata snapshots: elbow-delta-manifest.json'
r['passed']=True;(ROOT/'geometry-evidence.json').write_text(json.dumps(r,indent=2));print('GEOMETRY EVIDENCE PASS',r['external_neutral_axial_span_mm'],r['root_axis_span_mm'],2*half,flush=True)
