import os,json
from pathlib import Path
import FreeCAD as App,Part
import ballgen8_functional
import ballgen8_screwfree as bg
O=Path(os.environ['REMOTE_OUTPUT_DIR']);R=Path(__file__).parent
s=App.openDocument(str(R/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));p=bg.P(s.Params)
r=[]
for x0,x1 in [(59,62),(62.5,65.3),(65,66)]:
 for y in range(-24,37,6):
  for z in [-36,-30,-24,0,24]:
   b=bg.box(x0,x1,y,y+6,z,z+6);v=b.common(s.PendulumFrame.Shape).Volume
   if v>.01:r.append([x0,x1,y,z,v])
(O/'roots.json').write_text(json.dumps(r));print('ROOTS',r,flush=True)
