from apply_motors import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'));S={};pairs=[];rows=[]
for n in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL','MainMotor','WSMotor','SideMotorR','SideMotorL']:
 S[n]=world(d.getObject(n))
for name in ['GElbowR','GElbowL']:
 for index in [0,5]:
  s=world(d.getObject(name)).Solids[index];key=f'{name}.Solids[{index}]';S[key+'/seated']=s
  for t in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL','MainMotor','WSMotor','SideMotorR','SideMotorL']:pairs.append((key+'/seated',t))
  for kind in ['translation','rotation']:
   for a in range(3):
    for sg in [-1,1]:
     v=V(*[int(a==i) for i in range(3)]);q=s.copy();k=f'{key}/{kind}/{a}/{sg}'
     if kind=='translation':q.translate(v*.8*sg)
     else:q.rotate(s.CenterOfMass,v,2*sg)
     S[k]=q
     for t in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL']:pairs.append((k,t))
R=check_pairs(S,pairs,workers=6,pair_timeout=120)
for n in [k for k in S if '/' in k]:
 rows.append(dict(probe=n,contacts=[dict(target=p[1],mm3=r.volume) for p,r in zip(pairs,R) if p[0]==n and r.volume>1e-5]))
(ROOT/'compound-motor-retention.json').write_text(json.dumps({'accepted':False,'note':'Four additional physical motor bodies found inside protected GElbow compounds; no clip-in mount or service qualification implemented for them. Finite probes are diagnostics, not positive latch proof.','probes':rows},indent=2))
