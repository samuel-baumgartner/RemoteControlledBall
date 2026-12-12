from build_compact_elbow import *
p=parts();report={};poses={}
# Reflection preserves distances exactly; repeat geometry collisions independently on both sides in other scripts.
checks=[('arm','link'),('arm','fore'),('link','fore'),('pitch','incoming'),('pitch','outgoing'),('incoming','outgoing'),('outgoing','arm'),('outgoing','link'),('outgoing','fore'),('incoming','link'),('incoming','fore'),('pitch','fore')]
for a,b in checks:
 best=1e9;at=None
 angles=[(pi,fo) for pi in range(0,41,5) for fo in range(-35,36,5)]
 if 'fore' not in [a,b]:angles=[(pi,0) for pi in range(0,41,5)]
 if {a,b}=={'link','fore'}:angles=[(0,fo) for fo in range(-35,36,5)]
 for pi,fo in angles:
  P=rot(H1,pi);F=P*rot(H2,fo)
  ss=[]
  for k in [a,b]:
   q=p[k].copy()
   if {a,b}=={'outgoing','fore'} and k=='fore':q=q.cut(cyl(10.01,90,135,H2)) # designed seat only
   q.Placement=F if k=='fore' else P if k in ['link','outgoing'] else A.Placement();ss.append(q)
  gap=ss[0].distToShape(ss[1])[0]
  if gap<best:best=gap;at=(pi,fo)
 report[a+'/'+b]={'gap_mm':best,'pose':at}
 print(a,b,best,at,flush=True)
assert min(v['gap_mm'] for v in report.values())>.45,report
(ROOT/'validation_minima.json').write_text(json.dumps(report,indent=2))
