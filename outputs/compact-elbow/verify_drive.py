from build_compact_elbow import *
sys.path.insert(0,str(ROOT))
from parallel_collision import check_pairs
os.environ['PATH']=str(ROOT.parent.parent/'reports/v9-resume/deps')+':'+os.environ['PATH']
d=A.openDocument(str(ROOT/'Ball_v8_compact_elbows.FCStd'));p=parts();sh={};pairs=[]
for side in ['R','L']:
 drive=world(d.getObject('GElbow'+side));sh['drive'+side]=drive
 # Only driving cord/pulley contact at origin is removed, outside x103.
 tool=cyl(10.01,103,120) if side=='R' else cyl(10.01,-120,-103)
 sh['drivecontact'+side]=drive.cut(tool)
 for pitch in range(0,41,5):
  for fold in range(-35,36,5):
   P=rot(H1,pitch);F=P*rot(H2,fold)
   for k,s in p.items():
    q=s.copy();q.Placement=F if k=='fore' else P if k in ['link','outgoing','pin2','clip2'] else A.Placement()
    if side=='L':q=q.mirror(V(),V(1,0,0))
    n=f'{side}_{pitch}_{fold}_{k}';sh[n]=q;pairs.append((n,('drivecontact' if k in ['pitch','incoming'] else 'drive')+side))
z=check_pairs(sh,pairs,workers=8,pair_timeout=90)
r={'pairs':len(pairs),'failures':[(a,b,c.volume) for (a,b),c in zip(pairs,z) if c.volume>1e-5]};r['passed']=not r['failures'];(ROOT/'validation_drive.json').write_text(json.dumps(r,indent=2));print(r,flush=True);assert r['passed']
