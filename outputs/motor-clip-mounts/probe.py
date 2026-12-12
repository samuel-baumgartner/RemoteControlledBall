exec(open(__file__.replace('probe.py','inventory_model.py')).read().split('items=[]')[0])
import sys
sys.path.insert(0,str(root.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement();return s
names=json.load(open(root.parent/'spatial-elbow-cord/input/visible.json'))
names=sorted(set(names)|{o.Name for o in d.Objects if o.Name.startswith(('Cord_','Compact_'))})
names=[n for n in names if d.getObject(n) and hasattr(d.getObject(n),'Shape') and not d.getObject(n).Shape.isNull()]
(root/'physical-names.json').write_text(json.dumps(names,indent=2))
motors=['MainMotor','WSMotor','SideMotorR','SideMotorL']
shapes={n:world(d.getObject(n)) for n in names}
for n in motors:shapes[n]=world(d.getObject(n))
pairs=[(m,n) for m in motors for n in names if n!=m]
r=check_pairs(shapes,pairs,workers=6,pair_timeout=120)
print('CONTACTS',json.dumps([dict(pair=p,volume=v.volume) for p,v in zip(pairs,r) if v.volume>1e-5]),flush=True)
for n in names:
 if n in motors or any(x in n for x in ['Frame','Case','Arm','Gear','Pinion']):
  b=shapes[n].BoundBox;print(n,[round(v,3) for v in [b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]],flush=True)
(root/'initial-collisions.json').write_text(json.dumps([dict(pair=p,volume=v.volume) for p,v in zip(pairs,r) if v.volume>1e-5],indent=2))
# Frame sections in each motor coordinates; local motor axes canonicalized x axial, y lateral, z insert
for m in motors:
 s=world(d.PendulumFrame);s.Placement=d.getObject(m).getGlobalPlacement().inverse()*s.Placement
 s.exportBrep(str(root/(m+'-frame.brep')))
