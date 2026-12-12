from apply_motors import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
D=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'))
S={};pairs=[];dof=[]
for n in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL']:S[n]=world(D.getObject(n))
for m in MOTORS:
 s=world(D.getObject(m));c=s.BoundBox.Center
 for kind in ['translation','rotation']:
  for a in range(3):
   for sg in [-1,1]:
    axis=V(*[1 if a==i else 0 for i in range(3)]);q=s.copy();key=f'{m}/{kind}/{a}/{sg}'
    if kind=='translation':q.translate(axis*.8*sg)
    else:q.rotate(c,axis,2*sg)
    S[key]=q
    for target in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL']:pairs.append((key,target))
R=check_pairs(S,pairs,workers=6,pair_timeout=120)
for key in [n for n in S if '/' in n]:
 hits=[dict(target=p[1],mm3=r.volume) for p,r in zip(pairs,R) if p[0]==key and r.volume>1e-5]
 dof.append(dict(probe=key,blocked=bool(hits),contacts=hits))
(ROOT/'final-dof.json').write_text(json.dumps({'all_12_signed_probes_blocked':all(x['blocked'] for x in dof),'limits':'Finite +/-0.8mm translations and +/-2deg rotations only; not a complete contact-Jacobian or backlash proof.', 'probes':dof},indent=2))
# Final saved geometry motion; snapshot changes before mutating only Motion in memory.
S={};pairs=[]
for angle in [-60,0,60]:
 D.Motion.swing=angle;D.recompute()
 for n in ['PendulumFrame','BatteryCase','MainMotor','SideMotorR','SideMotorL','WSMotor','GArmLidR','GArmLidL','GCncShield1','GCncShield2']:
  S[f'{n}@{angle}']=world(D.getObject(n))
 for n in ['BatteryCase','WSMotor']:
  for t in ['PendulumFrame','MainMotor','SideMotorR','SideMotorL','GArmLidR','GArmLidL','GCncShield1','GCncShield2']:pairs.append((f'{n}@{angle}',f'{t}@{angle}'))
R=check_pairs(S,pairs,workers=6,pair_timeout=120)
(ROOT/'sampled-motion.json').write_text(json.dumps({'passed':not any(r.volume>1e-5 for r in R),'angles_deg':[-60,0,60],'collisions':[dict(pair=p,mm3=r.volume) for p,r in zip(pairs,R) if r.volume>1e-5],'continuous_motion_verified':False},indent=2))
