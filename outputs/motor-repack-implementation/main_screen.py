from pathlib import Path
exec((Path(__file__).parent/'packing.py').read_text().split('# Discrete translated')[0])
j=json.loads((ROOT/'search-input.json').read_text());C={k:v for k,v in j['candidates'].items() if v['motor']=='MainMotor'}
shapes=dict(fixed);pairs=[]
for k,v in C.items():
 p=A.Placement(A.Matrix(*v['matrix']));s=tx(Part.makeCompound([M['MainMotor'],S['MainGear']]),p);shapes[k]=s
 for n,b in fixedboxes.items():
  if intersection(v['bbox'],b)>0:pairs.append((k,n))
class Cached:
 def __init__(self,s):self.s=s;self.BoundBox=s.BoundBox;self.Vertexes=s.Vertexes
 def __getattr__(self,k):return getattr(self.s,k)
r=check_pairs({k:Cached(s) for k,s in shapes.items()},pairs,workers=4,pair_timeout=120,log=lambda t:print(t,flush=True))
rows=[{'pair':p,'mm3':v.volume} for p,v in zip(pairs,r)]
for row in rows:
 if row['mm3']>1e-5:C[row['pair'][0]]['fixed_collisions'].append(row)
(ROOT/'main-screen.json').write_text(json.dumps({'candidates':C,'pairs':rows,'valid':[k for k,v in C.items() if not v['fixed_collisions']],'qualification':'Seated pair screening only. Ring phase, motion, drive and service not validated.'},indent=2))
print('VALID',[k for k,v in C.items() if not v['fixed_collisions']],flush=True)
