from apply_motors import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'));names=json.load(open(ROOT/'physical-names.json'));S={n:world(d.getObject(n)) for n in names};pairs=[]
for name in ['GElbowR','GElbowL']:
 for i in [0,5]:
  key=f'{name}.Solids[{i}]';S[key]=world(d.getObject(name)).Solids[i]
  for n in names:
   if n!=name:pairs.append((key,n))
R=check_pairs(S,pairs,workers=6,pair_timeout=120)
(ROOT/'all-motor-seated.json').write_text(json.dumps({'passed':not any(x.volume>1e-5 for x in R),'collisions':[dict(pair=p,mm3=r.volume,bounds=r.bounds) for p,r in zip(pairs,R) if r.volume>1e-5]},indent=2))
