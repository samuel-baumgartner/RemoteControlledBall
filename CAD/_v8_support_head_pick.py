"""Check a cleanup pick reaches the exposed left switch-head support edge."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App,Part
import ballgen8_functional,ballgen8_screwfree
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
source=R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='d5b5b6dc0bdd3b51e34b472148edf17a8ca64df94bf7f5e676377501a43d8227'
d=App.openDocument(str(source));sh={'frame':d.PendulumFrame.Shape.copy()};pairs=[];defs=[]
for z in (29.4,34.85,35.15,35.95):
 key=str(z);origin=App.Vector(-39.8,25.8,z);sh[key]=Part.makeCylinder(.65,45,origin,App.Vector(0,0,1));pairs.append((key,'frame'));defs.append({'origin':list(origin),'direction':[0,0,1],'length_mm':45,'tool_diameter_mm':1.3})
rows=check_pairs(sh,pairs,workers=3)
report={'input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'rows':[dict(x,frame_common_mm3=y.volume,bounds=y.bounds)for x,y in zip(defs,rows)]}
(O/'left_switch_support_pick.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
