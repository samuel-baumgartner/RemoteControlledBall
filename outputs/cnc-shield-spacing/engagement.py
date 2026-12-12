import sys,json
from apply_shields import ROOT,box,transforms,V
import Part
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
s={};pairs=[]
for i,tr in enumerate(transforms(),1):
 c=Part.Shape();c.importBrep(str(ROOT/f'mount-domain-{i}.brep'));s[f'mount{i}']=c
 board=Part.Shape();board.importBrep(str(ROOT/'unchanged-shield-local.brep'));board.translate(V(0,0,3));board.transformShape(tr.toMatrix(),False);s[f'lifted{i}']=board
 release=c.copy()
 for sign in [-1,1]:
  tip=box(33.7,38.2,-11,-5,-2.3,13)
  if sign<0:tip=tip.mirror(V(),V(1,0,0))
  tip.Placement=tr;release=release.cut(tip)
 s[f'released{i}']=release
 pairs.extend([(f'lifted{i}',f'mount{i}'),(f'lifted{i}',f'released{i}')])
r=check_pairs(s,pairs,workers=4,pair_timeout=60)
volumes=[v.volume for v in r]
out={'passed':all(volumes[j]>0.1 and volumes[j+1]<1e-6 for j in [0,2]),'positive_stop_test_lift_mm':3,'geometry':'actual unchanged saved shield BREP including 1.6mm substrate and raised 69x51.4mm top region','unreleased_and_released_intersection_volumes_mm3':volumes,'hook_overlap_mm':.6,'outward_release_required_mm':1.6,'release_model':'Ideal tongue-tip retraction envelope; elastic deformation and real component edge suitability require physical qualification.'}
(ROOT/'engagement.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
