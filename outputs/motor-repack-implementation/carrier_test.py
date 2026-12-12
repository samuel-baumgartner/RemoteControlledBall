import FreeCAD as A,Part,json,sys,math
from pathlib import Path
from clip_carrier import build,box
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'motor-clip-mounts'))
from release_geometry import bend
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
V=A.Vector
# Actual named stock motor in normalized local coordinates, not an invented box motor.
d=A.openDocument(str(ROOT.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd'))
s=d.SideMotorR.Shape.copy();s.translate(V(-25.75,24.08870182891889,26.75321371718619))
carrier,tongues,spec=build(connector=(-19.75,-10.35,-8.1,8.1,-29.15,-21.15))
neutral=carrier
released=carrier
for leaf in tongues:
 actual=leaf.common(carrier)
 bent=bend(actual,2,spec['root_z_mm'],21.15+.3+2.2,0,2)
 released=released.cut(actual).fuse(bent).removeSplitter()
assert released.isValid() and len(released.Solids)==1,('released connectivity',len(released.Solids))
# Analytic whole path union of actual body, boss, shaft and connector enclosing prisms.
bounds=[[-19.75,19.75,-21.15,21.15,-21.15,21.15],[19.75,22.25,-11,11,-11,11],[19.75,43.25,-2.5,2.5,-2.5,2.5],[-19.75,-10.35,-8.1,8.1,-29.15,-21.15]]
base=Part.makeCompound([box(*b) for b in bounds]);assert s.cut(base).Volume<1e-5
sweep=Part.makeCompound([box(*b[:5],b[5]+100) for b in bounds])
S={'motor':s,'carrier':carrier,'released':released,'sweep':sweep}
pairs=[('motor','carrier'),('sweep','released')]
for tag,delta,angle,axis in [('wplus',(0,0,.8),0,None),('wminus',(0,0,-.8),0,None),('uplus',(.8,0,0),0,None),('uminus',(-.8,0,0),0,None),('vplus',(0,.8,0),0,None),('vminus',(0,-.8,0),0,None)]+[(f'r{i}{sg}',(0,0,0),sg*2,i) for i in range(3) for sg in [-1,1]]:
 t=s.copy()
 if axis is not None:t.rotate(V(),[V(1,0,0),V(0,1,0),V(0,0,1)][axis],angle)
 t.translate(V(*delta));S[tag]=t;pairs.append((tag,'carrier'))
r=check_pairs(S,pairs,workers=6,pair_timeout=120)
rows=[{'pair':p,'mm3':v.volume} for p,v in zip(pairs,r)]
report={'carrier_valid_one_solid':True,'released_valid_one_solid':True,'spec':spec,'pairs':rows,'passed':r[0].volume<1e-5 and r[1].volume<1e-5 and all(v.volume>1e-5 for v in r[2:]),'qualification':'Local carrier prototype only. No installed frame roots, tool corridor, loaded force or fatigue qualification.'}
for n in ['motor','carrier','released','sweep']:S[n].exportBrep(str(ROOT/('carrier-prototype-'+n+'.brep')))
(ROOT/'carrier-test.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
