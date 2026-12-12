import os,sys,json,itertools,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_compact_elbow import *
sys.path.insert(0,str(ROOT))
from parallel_collision import check_pairs
os.environ['PATH']=str(ROOT.parent.parent/'reports/v9-resume/deps')+':'+os.environ['PATH']
report={'failures':[], 'limits':['5 degree discrete pitch/fold grid, not a continuous collision proof.','BatteryCase source Boolean saved shape frozen as Part::Feature; its swing Placement expression and group retained. Original input preserves editable Boolean history.','Shoulder sweep sampled separately at neutral elbow; simultaneous arbitrary chassis/shell/swing motion untested.','Cord envelopes are conservative 2x2mm swept sections for 2mm round friction cord, not toothed belts. No torque, stretch, preload, fatigue or slip validation.']}
def log(s):print(s,flush=True)
def main():
 d=A.openDocument(str(ROOT/'Ball_v8_compact_elbows.FCStd')); m=d.getObject('Motion'); names=json.loads((ROOT/'metrics.json').read_text())['names']
 p=parts()
 report['geometry']={k:dict(valid=s.isValid(),solids=len(s.Solids),volume=s.Volume) for k,s in p.items()}
 assert all(v['valid'] and v['solids']==1 for v in report['geometry'].values())
 # Comparison uses the same structural pieces, excluding cord and metal clips.
 src=A.openDocument(str(ROOT/'input/Ball_v8_practical_elbows.FCStd'))
 old_arm=src.getObject('GArmR').Shape
 oldbits=list(src.getObject('GArmLinkR').Shape.Solids)
 assert all(abs(a-b)<2 for a,b in zip([old_arm.Volume]+[s.Volume for s in oldbits[:3]],[24227,19295,12777,987]))
 report['comparison']={'old_plastic_mm3':old_arm.Volume+sum(s.Volume for s in oldbits[:3]),'old_link_component_solid_volumes': [s.Volume for s in oldbits], 'new_plastic_mm3':sum(p[k].Volume for k in ['arm','link','fore','idler','pin1','pin2'])}
 # Reopen persistent expressions and exercise all three controls, independently.
 proofs=[]
 for side in ['R','L']:
  for prop,key in [('arm_angle','arm'),('elbow_pitch','link'),('elbow_fold','fore')]:
   o=d.getObject(names[side][key]); before=world(o).BoundBox.Center
   setattr(m,prop+'_'+side.lower(),17);d.recompute(); after=world(o).BoundBox.Center
   assert (after-before).Length>1,(side,prop)
   assert o.ExpressionEngine
   proofs.append([side,prop,(after-before).Length]);setattr(m,prop+'_'+side.lower(),0);d.recompute()
 report['reopen_motion_proof']=proofs
 # Preserve unrelated geometry by exact volume/bounds comparison after reopening.
 changed={n for side in names.values() for n in side.values()}|{'GElbowR','GElbowL'}
 unchanged=0
 for o in src.Objects:
  if o.TypeId=='App::Part' or o.Name in changed or not hasattr(o,'Shape'):continue
  n=d.getObject(o.Name)
  assert n is not None
  assert abs(n.Shape.Volume-o.Shape.Volume)<1e-5,o.Name
  unchanged+=1
 report['unchanged_shape_count']=unchanged
 # Avoid contact-only exclusions masking body hits: cut ONLY pulley seats from their own target bodies.
 def clear_contact(k,s,centers):
  if not centers:return s
  for c in centers:s=s.cut(cyl(10.01,90,135,c))
  return s
 contacts={frozenset(['pitch','link']):('link',[H1]),frozenset(['incoming','idler']):('idler',[H1]),frozenset(['outgoing','idler']):('idler',[H1]),frozenset(['outgoing','fore']):('fore',[H2])}
 min_gaps={};total=0
 # Complete moving component pairs. Pins through bores retained, only cotter-in-pin is excluded.
 for side in ['R','L']:
  shapes={};pairs=[];tags=[]
  for pitch in range(0,41,5):
   for fold in range(-35,36,5):
    placed={}; centers={}
    P=rot(H1,pitch);F=P*rot(H2,fold)
    for k,s in p.items():
     t=F if k=='fore' else P if k in ['link','outgoing','pin2','clip2'] else A.Placement()
     q=s.copy(); q.Placement=t
     if side=='L':q=q.mirror(V(),V(1,0,0))
     placed[k]=q
     label=f'{pitch}_{fold}_{k}';shapes[label]=q
    for a,b in itertools.combinations(p,2):
     if {a,b} in [{'pin1','clip1'},{'pin2','clip2'}]:continue
     ka=f'{pitch}_{fold}_{a}';kb=f'{pitch}_{fold}_{b}'
     contact=contacts.get(frozenset([a,b]))
     if contact:
      k,cs=contact;t=F if k=='fore' else P if k=='link' else A.Placement()
      q=clear_contact(k,p[k],cs);q.Placement=t
      if side=='L':q=q.mirror(V(),V(1,0,0))
      if not q.Solids:continue
      new=f'{pitch}_{fold}_{k}_except_contact';shapes[new]=q
      if a==k:ka=new
      else:kb=new
     pairs.append((ka,kb)); tags.append((pitch,fold,a,b))
  results=check_pairs(shapes,pairs,workers=8,pair_timeout=60,log=log)
  bad=[(tag,r.volume) for tag,r in zip(tags,results) if r.volume>1e-5]
  report['failures'] += [(side,*t,v) for t,v in bad]
  total+=len(results)
  log(f'{side} moving pairs {len(results)} failures {len(bad)} {bad[:12]}')
  # Surface distances on independent kinematic combinations; exclude pulley contact seats as above.
  for ka,kb in pairs:
   a=ka.split('_')[2];b=kb.split('_')[2];key=side+':'+a+'/'+b
   q,r=shapes[ka],shapes[kb]
   # lower bound by disjoint axial intervals; exact distance for closer/overlapping axial intervals.
   box=q.BoundBox;box2=r.BoundBox
   axial=max(0,box.XMin-box2.XMax,box2.XMin-box.XMax)
   if key in min_gaps and axial>=min_gaps[key]:continue
   gap=q.distToShape(r)[0]
   min_gaps[key]=min(min_gaps.get(key,1e9),gap)
  (ROOT/'validation.partial.json').write_text(json.dumps(report,indent=2))
 report['moving_pair_count']=total;report['moving_minimum_gaps_mm']=min_gaps
 # Full shoulder rotation. All external components have |x| >=97, invariant under X rotations.
 # Compare them to ALL preserved visible physical hardware in GUI inventory, supplied separately.
 # Pole mount x98 surface remains at least .5mm beyond radius97.5 sphere, except root pin x97 at radial>43.
 report['shell_analytic_clearance_mm']={'arm':.5,'link':104.5-97.5,'fore':109-97.5,'idler':104-97.5,'cords':105-97.5,'root_pin':(97**2+(H1.Length-4.5)**2)**.5-97.5}
 # Static drive assembly shell/housing/bearing and external pieces vs nearby preserved hardware.
 # Bodies within |x|<97 cannot meet new arm; still include exact checks with all final visible hardware.
 inventory=json.loads((ROOT/'visible.json').read_text()) if (ROOT/'visible.json').exists() else ['ShellRightJ','ShellLeftJ','HousingR','HousingL','PoleBearingR','PoleBearingL','GAxleClampR','GAxleClampL','GCncShield1','GCncShield2']
 inventory=list(set(inventory+['HousingR','HousingL','PoleBearingR','PoleBearingL','GAxleClampR','GAxleClampL']))
 sh={};pa=[]
 for n in inventory:
  o=d.getObject(n)
  if o and hasattr(o,'Shape') and o.Shape.Solids and n not in changed:sh[n]=world(o)
 for side in ['R','L']:
  for deg in range(-180,181,5):
   for k in p:
    q=p[k].copy();q.Placement=rot(V(),deg)
    if side=='L':q=q.mirror(V(),V(1,0,0))
    name=f'{side}_{deg}_{k}';sh[name]=q
    for n in list(sh):
     if n in inventory:pa.append((name,n))
  drive=d.getObject('GElbow'+side);n='drive'+side;sh[n]=world(drive)
  for h in ['ShellRightJ','ShellLeftJ','Housing'+side,'PoleBearing'+side]:pa.append((n,h))
 results=check_pairs(sh,pa,workers=8,pair_timeout=90,log=log)
 report['environment_pair_count']=len(pa)
 report['failures'] += [(a,b,r.volume) for (a,b),r in zip(pa,results) if r.volume>1e-5]
 report['pin_fits_mm']={'radial_clearance':.2,'root_cheek_end_gap':.6,'distal_cheek_end_gap':.5,'cotter_diameter':1.2,'cross_drill_diameter':1.6,'root_insertion':'from inboard x97, head stops at98.3; insert 1.2mm cotter into cross drill at127.8 outside cheek126.6','distal_insertion':'from x103, head stops104.3; cotter at122.8 outside cheek121.5'}
 report['passed']=not report['failures']
 (ROOT/'validation.json').write_text(json.dumps(report,indent=2));log(f'PASS {report["passed"]} failures {report["failures"][:30]}')
 if report['failures']:raise RuntimeError('collisions detected')
try:main()
except Exception as e:
 report['exception']=repr(e);(ROOT/'validation.json').write_text(json.dumps(report,indent=2));raise
