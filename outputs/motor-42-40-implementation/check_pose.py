"""Exact, completed all-pair pose screen. Not operating/mount acceptance."""
from geometry import *
import math,sys,itertools,time
sys.path.insert(0,str(P.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
q=json.loads((P/'scratch/pose-constructive.json').read_text());D=open_source();F=fixed(D);M=motors(D)
placed={}
for n,v in zip(q['names'],q['q']):
 rv=V(*v[3:]);r=A.Rotation(rv,math.degrees(rv.Length)) if rv.Length>1e-12 else A.Rotation()
 placed[n]=tx(M[n],A.Placement(V(*v[:3]),r))
S={**F,**placed};pairs=[(m,n) for m in placed for n in F]+list(itertools.combinations(placed,2))+[('MainMotor',n) for n in F if n not in {'MainMotor','MainGear'}]
# Cache bound/vertices on caller only; workers import fresh independent BREPs.
class Cached:
 def __init__(self,s):self.s=s;self.BoundBox=s.BoundBox;self.Vertexes=s.Vertexes
 def __getattr__(self,k):return getattr(self.s,k)
results=check_pairs({n:Cached(s) for n,s in S.items()},pairs,workers=1,pair_timeout=120,log=lambda t:print(t,flush=True))
R=[{'a':a,'b':b,'volume_mm3':r.volume,'bounds':r.bounds,'pid':r.pid} for (a,b),r in zip(pairs,results)]
out={'accepted':False,'static_pose_clear':all(r['volume_mm3']<1e-5 for r in R),'pair_count':len(R),'results':R,'pose':q,'missing':['carriers','transmissions','full operating/service validation']}
(P/'static-pair-inventory.json').write_text(json.dumps(out,indent=2))
for n,s in placed.items():s.exportBrep(str(P/'scratch'/f'{n}-placed.brep'))
print('COLLISIONS',json.dumps([r for r in R if r['volume_mm3']>1e-5]),flush=True)
