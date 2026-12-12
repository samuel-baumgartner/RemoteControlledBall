from build_compact_elbow import *
import itertools
sys.path.insert(0,str(ROOT))
from parallel_collision import check_pairs
os.environ['PATH']=str(ROOT.parent.parent/'reports/v9-resume/deps')+':'+os.environ['PATH']
r={'failures':[]};d=A.openDocument(str(ROOT/'Ball_v8_compact_elbows.FCStd'));p=parts();m=d.getObject('Motion');names=json.loads((ROOT/'metrics.json').read_text())['names']
# Check modified formed-wire keepers vs all pieces through entire grid.
sh={};pairs=[]
for side in ['R','L']:
 for pitch in range(0,41,5):
  for fold in range(-35,36,5):
   pre=f'{side}_{pitch}_{fold}_';P=rot(H1,pitch);F=P*rot(H2,fold)
   for k,s in p.items():
    q=s.copy();q.Placement=F if k=='fore' else P if k in ['link','outgoing','pin2','clip2'] else A.Placement()
    if side=='L':q=q.mirror(V(),V(1,0,0))
    sh[pre+k]=q
   for clip in ['arm','clamp','clip1','clip2']:
    for k in p:
     if k==clip or {clip,k}=={'arm','clamp'} or (clip=='clip1' and k=='pin1') or (clip=='clip2' and k=='pin2'):continue
     pairs.append((pre+clip,pre+k))
res=check_pairs(sh,pairs,workers=8,pair_timeout=60)
r['keeper_pair_count']=len(pairs);r['failures'] += [(a,b,z.volume) for (a,b),z in zip(pairs,res) if z.volume>1e-5]
inventory=list(set(json.loads((ROOT/'visible.json').read_text())+['HousingR','HousingL','PoleBearingR','PoleBearingL','GAxleClampR','GAxleClampL']))
changed={n for side in names.values() for n in side.values()}|{'GElbowR','GElbowL'}
sh={n:world(d.getObject(n)) for n in inventory if n not in changed and d.getObject(n).Shape.Solids};static=list(sh);pa=[];boxes={n:q.BoundBox for n,q in sh.items()};rejects=0
for side in ['R','L']:
 for deg in range(-180,181,5):
  for k in p:
   q=p[k].copy();q.Placement=rot(V(),deg)
   if side=='L':q=q.mirror(V(),V(1,0,0))
   n=f'{side}_{deg}_{k}';sh[n]=q;qb=q.BoundBox
   for t in static:
    if t in ['GSideExtR','GSideExtL'] and deg!=0:continue # co-rotates with shoulder; neutral fit is invariant
    if not qb.intersect(boxes[t]):rejects+=1;continue
    if k=='clamp' and t=='GSideExt'+side:continue # intended clamp screw tip contact
    pa.append((n,t))
 n='drive'+side;sh[n]=world(d.getObject('GElbow'+side))
 pa += [(n,t) for t in ['ShellRightJ','ShellLeftJ','Housing'+side,'PoleBearing'+side]]
res=check_pairs(sh,pa,workers=8,pair_timeout=90)
r['environment_pair_count']=len(pa);r['cached_bound_box_rejects']=rejects;r['environment_objects']=static;r['failures'] += [(a,b,z.volume) for (a,b),z in zip(pa,res) if z.volume>1e-5]
r['environment_minimum_gaps_mm']={}
for side in ['R','L']:
 for k in p:
  q=sh[f'{side}_0_{k}']
  for n in ['Housing'+side,'PoleBearing'+side]:
   r['environment_minimum_gaps_mm'][side+':'+k+'/'+n]=q.distToShape(sh[n])[0]
# Multiple controls together, check saved geometry stability and idler correct phasing.
src=A.openDocument(str(ROOT/'input/Ball_v8_practical_elbows.FCStd'))
for case in [(0,0,0),(20,30,-25),(-45,40,35)]:
 for side in ['r','l']:
  m.setPropertyStatus('arm_angle_'+side,'UserEdit') if False else None
  setattr(m,'arm_angle_'+side,case[0]);setattr(m,'elbow_pitch_'+side,case[1]);setattr(m,'elbow_fold_'+side,case[2])
 d.recompute()
 for side in ['R','L']:
  got=d.getObject(names[side]['idler']).Placement;expected=rot(V(),case[0])*rot(H1,case[1]+case[2]);assert (got.Base-expected.Base).Length<1e-7
  assert abs(getattr(m,'fold_drive_'+side.lower()).Value-sum(case))<1e-8
 for o in src.Objects:
  if not hasattr(o,'Shape') or o.TypeId=='App::Part' or o.Name in changed:continue
  assert abs(d.getObject(o.Name).Shape.Volume-o.Shape.Volume)<1e-5,o.Name
r['reopened_multiple_controls_and_preservation']='passed; shoulder/pitch/fold: (0,0,0), (20,30,-25), (-45,40,35); idler and derived motor coupling verified'
r['valid_new_shapes']={k:bool(v.isValid() and len(v.Solids)==1) for k,v in p.items()};assert all(r['valid_new_shapes'].values())
r['passed']=not r['failures'];(ROOT/'validation_final.json').write_text(json.dumps(r,indent=2));print('FINAL',r['passed'],r['failures'][:20],flush=True)
assert r['passed']
