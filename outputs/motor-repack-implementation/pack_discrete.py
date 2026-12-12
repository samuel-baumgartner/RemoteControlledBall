"""Conservative broadphase coordinated search; selected layouts require exact checking."""
import json,math,random
from pathlib import Path
R=Path(__file__).resolve().parent
j=json.loads((R/'search-input.json').read_text());C=j['candidates'];I=json.loads((R.parent/'motor-layout-feasibility/inventory.json').read_text())
def overlap(a,b):
 x=min(a[1],b[1])-max(a[0],b[0]);y=min(a[3],b[3])-max(a[2],b[2]);z=min(a[5],b[5])-max(a[4],b[4]);return max(0,x)*max(0,y)*max(0,z)
B=[I[n]['bounds'] for n in j['fixed'] if not n.startswith('Shell')]
valid={n:[] for n in dict.fromkeys(v['motor'] for v in C.values())}
for k,v in C.items():
 b=v['bbox']
 if v['motor']=='MainMotor':
  if k not in json.loads((R/'main-screen.json').read_text())['valid']:continue
 elif any(overlap(b,t)>1e-5 for t in B):continue
 if v['motor']!='MainMotor' and sum(max(abs(b[2*i]),abs(b[2*i+1]))**2 for i in range(3))>94**2:continue
 valid[v['motor']].append(k)
print({n:len(a) for n,a in valid.items()},flush=True)
rng=random.Random(727);best=[]
for attempt in range(4096):
 order=sorted(valid,key=lambda n:len(valid[n])+rng.random()*50);chosen=[]
 for n in order:
  options=[k for k in valid[n] if all(overlap(C[k]['bbox'],C[l]['bbox'])<=1e-8 for l in chosen)]
  if options:chosen.append(rng.choice(options))
 if len(chosen)>len(best):
  best=chosen;print('BEST',len(best),best,flush=True)
  (R/'broadphase-best.json').write_text(json.dumps({'selected':{k:C[k] for k in best},'screen':'bounding boxes only; not an exact clearance result','complete_eight':len(best)==8,'accepted':False,'valid_counts':{n:len(v) for n,v in valid.items()}},indent=2))
 if len(best)==8:break
