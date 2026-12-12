from apply_motors import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
source=ROOT.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd';d=A.openDocument(str(source));S={};pairs=[]
for name in ['GElbowR','GElbowL']:
 for i in [0,5]:S[f'{name}.Solids[{i}]']=world(d.getObject(name)).Solids[i]
for name in ['MainGear','BatteryCase','GArmLidR','GArmLidL','GSwitchA','GSwitchB']:S[name]=world(d.getObject(name))
for m in [n for n in S if 'Solids' in n]:
 for target in ['MainGear','BatteryCase','GArmLidR','GArmLidL','GSwitchA','GSwitchB']:pairs.append((m,target))
R=check_pairs(S,pairs,workers=6,pair_timeout=120)
(ROOT/'compact-input-blockers.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'collisions':[dict(pair=p,mm3=r.volume,bounds=r.bounds) for p,r in zip(pairs,R) if r.volume>1e-5],'accepted':False,'blocking_constraint':'Right hand motor solid and MainGear are both required to remain exact and overlap in the attested input; motor-local mount additions or relief cannot resolve physical-body overlap.'},indent=2))
