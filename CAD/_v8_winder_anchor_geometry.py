import json,os
from pathlib import Path
import FreeCAD as App
import ballgen8_functional
d=App.openDocument(str(Path(__file__).parent/'Ball_v8.FCStd'))
rows=[]
for o in d.Objects:
 if ('Main' in o.Name or 'cnc' in o.Name.lower() or o.Name in ('PendulumFrame','Pendulum')) and hasattr(o,'Shape'):
  s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;b=s.BoundBox
  rows.append({'name':o.Name,'placement':str(o.getGlobalPlacement()),'bounds':[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]})
print(json.dumps(rows),flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'frame_anchor_geometry.json').write_text(json.dumps(rows,indent=2))
