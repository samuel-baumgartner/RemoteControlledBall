from apply_motors import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
from sweeps import motor_sweep
D=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'))
N=json.load(open(ROOT/'physical-names.json'))
S={n:world(D.getObject(n)) for n in N};pairs=[]
for m,p in systems(D).items():
 vec=p.Rotation.multVec(V(0,0,80))
 if m.startswith('SideMotor'):vec=V(0,0,-90)
 if m=='WSMotor':vec=V(0,-90,0) # original axial rear-loading cradle
 sw=motor_sweep(D,m,vec);key=m+'-sweep';S[key]=sw
 for n in N:
  if n==m or n.startswith(('Shell','Cord_','Compact_')):continue
  pairs.append((key,n))
r=check_pairs(S,pairs,workers=6,pair_timeout=120)
report=[dict(pair=p,mm3=v.volume) for p,v in zip(pairs,r) if v.volume>1e-5]
(ROOT/'unreleased-path-obstacles.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
