from geometry import *
import sys
sys.path.insert(0,str(P.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
D=open_source();ns=json.loads((P.parent/'motor-clip-mounts/physical-names.json').read_text());old={n:world(D.getObject(n)) for n in ns if D.getObject(n)}
D.recompute();new={n:world(D.getObject(n)) for n in old}
changed=[n for n in old if old[n].exportBrepToString()!=new[n].exportBrepToString()]
print('CHANGED REPRESENTATIONS',changed,flush=True)
S={};pairs=[]
for n in changed:S[n+'-old']=old[n];S[n+'-new']=new[n];pairs.append((n+'-old',n+'-new'))
rows=check_pairs(S,pairs,workers=1,pair_timeout=120,log=lambda t:print(t,flush=True)) if pairs else []
r={n:{'old_volume':old[n].Volume,'new_volume':new[n].Volume,'common_volume':v.volume,'volume_equivalent':abs(old[n].Volume-v.volume)<1e-5 and abs(new[n].Volume-v.volume)<1e-5} for n,v in zip(changed,rows)}
(P/'source-recompute-probe.json').write_text(json.dumps({'source_sha256':SHA,'changes':r,'accepted_integrated':False},indent=2));print(json.dumps(r,indent=2))
