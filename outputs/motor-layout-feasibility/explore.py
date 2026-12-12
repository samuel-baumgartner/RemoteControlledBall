exec((__import__('pathlib').Path(__file__).parent/'probe.py').read_text().split("r={n:")[0])
import math,itertools
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
S={n:world(d.getObject(n)) for n in names if d.getObject(n)}
for side in 'RL':
 for i,s in enumerate(S.pop('GElbow'+side).Solids):S[f'GElbow{side}.{i}']=s
motor=S['GElbowR.5'].fuse(Part.makeBox(34,42,42,A.Vector(26,-48,0))).removeSplitter(); candidates={}
# reasoned families: rear/up translations, outboard, upper rear and inverted shaft orientations
for label,delta in [('up',(0,0,48)),('rear',(0,71,0)),('out',(41,0,0)),('upper-rear',(0,50,27))]:
 s=motor.copy();s.translate(A.Vector(*delta));candidates[label]=(s,dict(translation=delta,rotation_x=0))
# Body centre initially (43,-27,21), rotate around it then set centre.
for x,y,z,rx,flip in itertools.product([38,43,48],[22,28,34],[-43,-49,-55],[0,20],[False,True]):
 rot=A.Rotation(A.Vector(0,1,0),180) if flip else A.Rotation()
 rot=A.Rotation(A.Vector(1,0,0),rx)*rot
 p=A.Placement(A.Vector(x,y,z),rot)*A.Placement(A.Vector(-43,27,-21),A.Rotation())
 s=motor.copy();s.Placement=p*s.Placement
 key=f'c{x}_{y}_{z}_{rx}_{int(flip)}';candidates[key]=(s,dict(body_center=[x,y,z],rotation_x=rx,reverse_x=flip,matrix=list(p.toMatrix().A)))
# All fixed physical neighbors, exclude only moved motor and its obsolete drive pulley/spans.
neighbors=[k for k in S if k not in ['GElbowR.5','GElbowR.6','GElbowR.7','GElbowR.8']]
# Initial search tests hardware and shell; printable frame/lids may be locally edited.
editable=['PendulumFrame','GArmLidR','GArmLidL','BatteryCase']
hardware=[k for k in neighbors if k not in editable]
# bbox broadphase ranking conservatively; all actual pairs tested for shortlisted families.
def bbover(aa,bb):
 return math.prod(max(0,min(getattr(aa,q+'Max'),getattr(bb,q+'Max'))-max(getattr(aa,q+'Min'),getattr(bb,q+'Min'))) for q in 'XYZ')
# shell bbox is enclosing and useless for ranking. Use analytic enclosing sphere as rejection only.
boxes={n:S[n].BoundBox for n in hardware}
rank=[]
for k,(s,p) in candidates.items():
 bb=s.BoundBox
 score=sum(bbover(bb,boxes[n]) for n in hardware if not n.startswith('Shell'))
 rank.append((score,k))
short=[k for _,k in sorted(rank)[:16]]+['up','rear','out','upper-rear']
pairs=[]
for k in short:
 S[k]=candidates[k][0]
 pairs += [(k,n) for n in neighbors]
R=check_pairs(S,pairs,workers=8,pair_timeout=120)
report={k:dict(pose=candidates[k][1],bounds=bounds(S[k]),collisions=[]) for k in short}
for (k,n),r in zip(pairs,R):
 if r.volume>1e-5:report[k]['collisions'].append(dict(neighbor=n,mm3=r.volume,editable=n in editable))
(ROOT/'exploration.json').write_text(json.dumps(dict(candidates=report,bbox_rank=rank),indent=2))
for k,v in report.items():print(k,v['collisions'],flush=True)
