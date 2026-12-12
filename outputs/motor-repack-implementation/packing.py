"""Coordinated stock-motor packing. Scratch only; exact BREP checks are required."""
import FreeCAD as A, Part, math, json, itertools, random, sys, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd'
assert hashlib.sha256(SRC.read_bytes()).hexdigest()=='2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b'
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
V=A.Vector
d=A.openDocument(str(SRC))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
def tx(s,p):
 t=s.copy();t.Placement=p*t.Placement;return t
def bb(s):
 b=s.BoundBox;return [b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]
def intersection(a,b):
 x=min(a[1],b[1])-max(a[0],b[0])
 if x<=0:return 0
 y=min(a[3],b[3])-max(a[2],b[2])
 if y<=0:return 0
 z=min(a[5],b[5])-max(a[4],b[4])
 return max(0,x*y*z)
names=json.loads((ROOT.parent/'motor-clip-mounts/physical-names.json').read_text())
S={n:world(d.getObject(n)) for n in names if d.getObject(n)}
# Full stock hand cores restored; saved protrusions retained. No stock material removed.
M={n:S[n] for n in ['MainMotor','WSMotor','SideMotorR','SideMotorL']}
for side,sg in [('R',1),('L',-1)]:
 M['Pitch'+side]=S['GElbow'+side].Solids[0]
 core=Part.makeBox(34,42,42,V(26,-48,0))
 if sg<0:core=core.mirror(V(),V(1,0,0))
 M['Hand'+side]=S['GElbow'+side].Solids[5].fuse(core).removeSplitter()
# Only mount/frame/cap/lid internals and authorized inboard drives omitted.
editable={'PendulumFrame','BatteryCase','CapL','CapR','GArmLidL','GArmLidR'}
replaced={'GElbowR','GElbowL','GArmPinionR','GArmPinionL','WSGearPrint'}
fixed={n:s for n,s in S.items() if n not in editable|replaced|set(M)|{'MainGear'}}
fixedboxes={n:bb(s) for n,s in fixed.items()}
boxes={n:b for n,b in fixedboxes.items() if not n.startswith('Shell') and b[0]<80 and b[1]>-80}
centers={'MainMotor':(-.197931598903462,-30.6417777248,25.7115043875),'WSMotor':(0,39.25,-33),'SideMotorR':(25.75,-24.0887018289,-26.7532137172),'SideMotorL':(-25.75,-24.0887018289,-26.7532137172),'PitchR':(41,22,3),'PitchL':(-41,22,3),'HandR':(43,-27,21),'HandL':(-43,-27,21)}
# Normalize each motor to body center; named main body is rotated 50deg around X.
base={}
for n,s in M.items():
 r=A.Rotation(V(1,0,0),-50) if n=='MainMotor' else A.Rotation()
 base[n]=tx(s,A.Placement(V(),r)*A.Placement(-V(*centers[n]),A.Rotation()))
rotations=[]
for ax in [V(1,0,0),V(-1,0,0),V(0,1,0),V(0,-1,0),V(0,0,1),V(0,0,-1)]:
 for roll in [0,45,90,135,180,225,270,315]:
  rotations.append(A.Rotation(ax,roll)*A.Rotation(V(1,0,0),ax))
# Discrete translated AND rotated poses for every motor. Broadphase ranks, never certifies.
allc={};shapes={};pairs=[]
for n in M:
 ranked=[]
 if n=='MainMotor':
  poses=[A.Placement(V(),A.Rotation(V(1,0,0),a)) for a in range(0,360,15)]
  entries=[(tx(Part.makeCompound([M[n],S['MainGear']]),p),p) for p in poses]
 else:
  entries=[]
  for ri,r in enumerate(rotations):
   bshape=tx(base[n],A.Placement(V(),r));b=bb(bshape)
   for x,y,z in itertools.product(range(-56,57,14),range(-56,57,14),range(-56,57,14)):
    # conservative enclosing-box corner test against sphere used for ranking only
    b1=[b[i]+[x,y,z][i//2] for i in range(6)]
    radius=math.sqrt(sum(max(abs(b1[2*i]),abs(b1[2*i+1]))**2 for i in range(3)))
    if radius>96:continue
    overlap=sum(intersection(b1,v) for v in boxes.values())
    if overlap>1500:continue
    score=overlap+0.001*sum((v-w)**2 for v,w in zip((x,y,z),centers[n]))
    ranked.append((score,ri,x,y,z))
  # Keep spatial/orientation diversity, with as many as 600 best material-bbox poses.
  ranked=sorted(ranked)[:600]
  for score,ri,x,y,z in ranked:
   p=A.Placement(V(x,y,z),rotations[ri])*A.Placement(V(),A.Rotation(V(1,0,0),-50) if n=='MainMotor' else A.Rotation())*A.Placement(-V(*centers[n]),A.Rotation())
   entries.append((tx(M[n],p),p))
 for i,(s,p) in enumerate(entries):
  key=f'{n}__{i}';shapes[key]=s
  b=bb(s)
  allc[key]={'motor':n,'matrix':list(p.toMatrix().A),'bbox':b,'fixed_collisions':[]}
  for k,t in fixed.items():
   if intersection(b,fixedboxes[k])>0:pairs.append((key,k))
 print(n,'candidates',len(entries),flush=True)
shapes.update(fixed)
(ROOT/'search-input.json').write_text(json.dumps({'candidates':allc,'pairs':len(pairs),'fixed':list(fixed),'omitted_printable':sorted(editable),'replaced_inboard':sorted(replaced)},indent=2))
class CachedShape:
 def __init__(self,s):
  self.s=s;self.BoundBox=s.BoundBox;self.Vertexes=s.Vertexes
 def __getattr__(self,k):return getattr(self.s,k)
# Caller-only cache avoids repeatedly materializing the same shell vertices.
# Workers still independently import untouched fresh BREP snapshots.
if '--full-screen' not in sys.argv:
 print('Candidate generation complete. Exact all-candidate screen requires --full-screen; prefer main_screen.py plus selected-layout checks.',flush=True)
 sys.exit(0)
R=check_pairs({k:CachedShape(v) for k,v in shapes.items()},pairs,workers=8,pair_timeout=120,log=lambda t:print(t,flush=True))
for (k,n),r in zip(pairs,R):
 if r.volume>1e-5:allc[k]['fixed_collisions'].append({'part':n,'mm3':r.volume})
valid={n:[k for k,v in allc.items() if v['motor']==n and not v['fixed_collisions']] for n in M}
(ROOT/'packing-screen.json').write_text(json.dumps({'candidates':allc,'valid':valid,'passed':False,'status':'Exact fixed-hardware screening only. No transmission or mounts/service acceptance.'},indent=2))
print('VALID',{n:len(v) for n,v in valid.items()},flush=True)
# Randomized coordinated independent-set search. AABB separation is sufficient, conservative.
rng=random.Random(727)
best=[]
for attempt in range(20000):
 order=sorted(M,key=lambda n:len(valid[n])+rng.random()*20)
 chosen=[]
 for n in order:
  options=[k for k in valid[n] if all(intersection(allc[k]['bbox'],allc[j]['bbox'])<1e-8 for j in chosen)]
  if options:chosen.append(rng.choice(options[:100]))
 if len(chosen)>len(best):
  best=chosen;print('PACK',len(best),best,flush=True)
  (ROOT/'packing-best.json').write_text(json.dumps({'selected':{k:allc[k] for k in best},'complete_eight':len(best)==8,'accepted':False},indent=2))
 if len(best)==8:break
for k in best:shapes[k].exportBrep(str(ROOT/(k+'.brep')))
