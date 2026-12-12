import sys,zipfile,json,math,tempfile
import FreeCAD as A,Part
from apply_shields import ROOT,V,box,transforms
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
app=json.loads((ROOT/'application.json').read_text());ss={};bounds={}
for p in sorted(ROOT.glob('mount-domain-*.brep')):
 s=Part.Shape();s.importBrep(str(p));ss[p.stem]=s
for i,tr in enumerate(transforms(),1):
 b=box(-34.5,34.5,-27,27,0,9.8);b.Placement=tr;ss['shield'+str(i)]=b
sweeps={}
for n,s in ss.items():
 b=s.BoundBox;r=max(math.hypot(v.Point.y,v.Point.z) for v in s.Vertexes)
 sweeps[n]=Part.makeCylinder(r,b.XLength,V(b.XMin,0,0),V(1,0,0));bounds[n]={'xmin':b.XMin,'xmax':b.XMax,'max_yz_radius_mm':r}
with tempfile.TemporaryDirectory(dir=str(ROOT)) as tmp:
 with zipfile.ZipFile(app['input']) as z:
  for n in ['ShellRightJ','ShellLeftJ']:
   p=__import__('pathlib').Path(tmp)/(n+'.brep');p.write_bytes(z.read(n+'.Shape.brp'));s=Part.Shape();s.importBrep(str(p));sweeps[n]=s
 pairs=[(n,en) for n in ss for en in ['ShellRightJ','ShellLeftJ']]
 r=check_pairs(sweeps,pairs,workers=4,pair_timeout=120)
 failures=[{'pair':p,'volume':v.volume} for p,v in zip(pairs,r) if v.volume>1e-5]
 out={'passed':not failures,'failures':failures,'pairs':len(pairs),'bounds':bounds,'scope':'Conservative complete 360-degree origin-X rotation cylinders enclosing unchanged shield cuboids and all added polyhedral mount material, tested against actual shell solids including internal collars and gear. Max YZ norm over a polyhedron is bounded by its vertices.'}
 (ROOT/'continuous-shell.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
