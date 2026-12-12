import os,sys,json,itertools,traceback
from build_spatial import *
from parallel_collision import check_pairs
os.environ['PATH']=str(ROOT.parent.parent/'reports/v9-resume/deps')+':'+os.environ['PATH']
report={'failures':[],'acceptance_failures':['No engineered connection from retained motor output drums to transverse root/distal joints. This is an unpowered mechanical/kinematic prototype, not a validated powered REAL CAD joint.'],'limits':['Combined grid at 5 degrees; not a continuous collision proof.','Shoulder remains at neutral during combined chassis/environment checks; other chassis and battery motions untested.','Nominal bores, pins, clamp screw and retaining screw require physical fit/strength testing.','No holding load, motor torque, slip, cord tension, fatigue or print validation.']}
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement();return s

def main():
 d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows.FCStd'));m=d.getObject('Motion');k=json.loads((ROOT/'kinematics.json').read_text());names=k['names']
 report['geometry']=k['geometry'];report['contract']={p:str(getattr(m,p)) for p in m.PropertiesList if p.startswith(('Joint','ElbowParts','ForearmParts','TipPoint'))}
 report['kinematic_proof']=[]
 for side in ['R','L']:
  h=getattr(m,'Joint1Pivot'+side);axis=getattr(m,'Joint1Axis'+side);j=getattr(m,'Joint2Pivot'+side);tip=getattr(m,'TipPoint'+side)
  assert abs(axis.x)<1e-9 and abs(axis.Length-1)<1e-9
  o=d.getObject(names[side]['fore']);m.setExpression('elbow_pitch_'+side.lower(),None)
  for q,f in [(0,0),(50,0),(50,-35),(50,35)]:
   setattr(m,'elbow_pitch_'+side.lower(),q);setattr(m,'elbow_fold_'+side.lower(),f);d.recompute()
   expected=rt(h,axis,q)*rt(j,X,f);actual=o.Placement
   assert (actual.multVec(tip)-expected.multVec(tip)).Length<1e-6
   p=actual.multVec(tip)
   report['kinematic_proof'].append({'side':side,'elbow':q,'forearm':f,'tip':list(p),'radius_from_ball':p.Length,'shoulder_deg':getattr(m,'arm_angle_'+side.lower()).Value})
  setattr(m,'elbow_pitch_'+side.lower(),0);setattr(m,'elbow_fold_'+side.lower(),0);d.recompute()
 a=report['kinematic_proof'];report['tip_gap_neutral_mm']=a[0]['tip'][0]-a[4]['tip'][0];report['tip_gap_closed_mm']=a[1]['tip'][0]-a[5]['tip'][0]
 assert a[1]['tip'][0]<a[0]['tip'][0]-50 and a[5]['tip'][0]>a[4]['tip'][0]+50
 assert report['tip_gap_closed_mm']<report['tip_gap_neutral_mm']
 # Compare neutral volume, area, topology counts and bounding boxes of unrelated shapes.
 src=A.openDocument(str(SOURCE));changed=set(n for s in names.values() for n in s.values())
 removed=set('Compact_'+part+'_'+side for side in ['R','L'] for part in ['pitch','incoming','outgoing','idler','clip1'])
 preserved=[]
 for o in src.Objects:
  if not hasattr(o,'Shape') or o.TypeId=='App::Part' or o.Name in changed|removed:continue
  n=d.getObject(o.Name);assert n is not None,o.Name
  s=neutral(o);t=neutral(n)
  assert abs(s.Volume-t.Volume)<1e-5,o.Name
  assert abs(s.Area-t.Area)<1e-4,o.Name
  assert [len(s.Solids),len(s.Faces),len(s.Edges)]==[len(t.Solids),len(t.Faces),len(t.Edges)],o.Name
  assert max(abs(a-b) for a,b in zip([s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax],[t.BoundBox.XMin,t.BoundBox.XMax,t.BoundBox.YMin,t.BoundBox.YMax,t.BoundBox.ZMin,t.BoundBox.ZMax]))<1e-5,o.Name
  preserved.append(o.Name)
  print('preserved',o.Name,flush=True)
 report['preserved_unrelated_shapes']=preserved
 A.closeDocument(src.Name)
 # Shapes in neutral pre-shoulder coordinates; source hardware fixed at saved neutral.
 inventory=json.loads((ROOT/'visible.json').read_text())
 environment={}
 for n in set(inventory+['HousingR','HousingL','GAxleClampR','GAxleClampL']):
  o=d.getObject(n)
  if o and n not in changed|removed and hasattr(o,'Shape') and o.Shape.Solids:environment[n]=world(o)
 report['environment_objects']=list(environment)
 # Projection on the rotated local X basis is A(q)+(x-116), independent of U/S.
 # A(q)=116*cos(q)+|H_yz|*sin(q); its minimum on [0,50] is at an endpoint.
 # Therefore norm >= projection for every point, regardless of distal X folding.
 amin=min(116.,116*math.cos(math.radians(50))+V(0,H.y,H.z).Length*math.sin(math.radians(50)))
 bounds={}
 for key,n in names['R'].items():
  xlo=neutral(d.getObject(n)).BoundBox.XMin
  bounds[key]=(amin+xlo-116 if key in ['link','fore','pin2','clip2'] else xlo)-97.5
 assert min(bounds.values())>0
 report['analytic_sphere_clearance_lower_bounds_mm']=bounds
 report['sphere_bound_scope']='All q in [0,50], all distal folds and shoulder rotations; shell is contained in radius97.5 sphere. Uses n dot r=A(q)+(x-116), min A at interval endpoint. Other hardware clearance remains discrete.'
 report['excluded_contacts']=[['pin1','retainer1','M3 threaded engagement'],['pin2','clip2','keeper cross-drill engagement']]
 total=0;fail=[];halfspace=1e9
 for side in ['R','L']:
  sh=dict(environment);pairs=[];tags=[]
  for q in range(0,51,5):
   for f in range(-35,36,5):
    h=getattr(m,'Joint1Pivot'+side);ax=getattr(m,'Joint1Axis'+side);j=getattr(m,'Joint2Pivot'+side)
    P=rt(h,ax,q);F=P*rt(j,X,f);placed={}
    for key,n in names[side].items():
     z=neutral(d.getObject(n));z.Placement=F if key=='fore' else P if key in ['link','pin2','clip2'] else A.Placement()
     halfspace=min(halfspace,z.BoundBox.XMin if side=='R' else -z.BoundBox.XMax)
     label=(f'{side}_{q}_{f}_{key}' if key=='fore' else f'{side}_{q}_{key}' if key in ['link','pin2','clip2'] else f'{side}_{key}');sh[label]=z;placed[key]=label
    for a,b in itertools.combinations(placed,2):
     if {a,b} in [{'pin1','retainer1'},{'pin2','clip2'}]:continue
     pairs.append((placed[a],placed[b]));tags.append((side,q,f,a,b))
    for key,label in placed.items():
     for n in environment:pairs.append((label,n));tags.append((side,q,f,key,n))
  original_pair_count=len(pairs)
  unique={}
  for pair,tag in zip(pairs,tags):unique.setdefault(pair,tag)
  pairs=list(unique);tags=list(unique.values())
  boxes={n:z.BoundBox for n,z in sh.items()}
  active=[i for i,(a,b) in enumerate(pairs) if boxes[a].intersect(boxes[b])]
  print(side,'cached broadphase',len(pairs),'pairs',len(active),'candidates',flush=True)
  result=check_pairs(sh,[pairs[i] for i in active],workers=8,pair_timeout=90,log=lambda x:print(x,flush=True))
  bad=[{'pose_pair':tags[i],'volume_mm3':r.volume} for i,r in zip(active,result) if r.volume>1e-5]
  fail+=bad;total+=original_pair_count
  report['failures']=fail;report['pair_count']=total
  (ROOT/'validation.partial.json').write_text(json.dumps(report,indent=2));print(side,'FAILURES',len(bad),bad[:10],flush=True)
 report['inter_side_clearance_bound_mm']=2*halfspace
 assert halfspace>0
 report['discrete_geometry_passed']=not fail
 report['passed']=not fail and not report['acceptance_failures']
 (ROOT/'validation.json').write_text(json.dumps(report,indent=2))
 if fail:raise RuntimeError('geometry collisions')
 print('GEOMETRY PASS; POWERED ACCEPTANCE NOT MET',flush=True)
try:main()
except Exception as e:
 report['exception']=traceback.format_exc();(ROOT/'validation.json').write_text(json.dumps(report,indent=2));raise
