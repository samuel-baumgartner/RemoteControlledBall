from apply_motors import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
D=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'))
def sweep(s,v):
 bits=[s]
 for f in s.Faces:
  p=f.extrude(v)
  if abs(p.Volume)>1e-7:
   if p.Volume<0:p.reverse()
   bits.append(p)
 return Part.makeCompound(bits)
S={};pairs=[]
for n in ['PendulumFrame','MainMotor','SideMotorR','SideMotorL','GCncShield1','GCncShield2','GArmLidR','GArmLidL','Battery','GXT60']:
 S[n]=world(D.getObject(n))
for m in ['GArmPinionR','GArmPinionL','MainGear']:
 n=m+'-sweep';S[n]=sweep(world(D.getObject(m)),V(-90 if m.endswith('L') else 90,0,0))
 for t in ['PendulumFrame','GCncShield1','GCncShield2','GArmLidR','GArmLidL']:pairs.append((n,t))
S['WS-module-sweep']=sweep(Part.makeCompound([world(D.getObject(n)) for n in ['BatteryCase','WSMotor','WSGearPrint']]),V(0,100,0))
for t in S.copy():
 if t.endswith('-sweep'):continue
 pairs.append(('WS-module-sweep',t))
R=check_pairs(S,pairs,workers=6,pair_timeout=120)
(ROOT/'subassembly-paths.json').write_text(json.dumps({'passed':False,'continuous_proof_accepted':False,'exploratory_no_collisions_found':not any(x.volume>1e-5 for x in R),'shell_and_arm_gears_removed':True,'collisions':[dict(pair=p,mm3=r.volume) for p,r in zip(pairs,R) if r.volume>1e-5]},indent=2))
