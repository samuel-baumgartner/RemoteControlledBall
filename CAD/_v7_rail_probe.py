"""Search PCB stand placement against the saved cradle envelope, without document recomputes."""
import os,json,zipfile
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
out=Path(os.environ['REMOTE_OUTPUT_DIR']);root=Path(__file__).resolve().parent
d=App.openDocument(str(root/'Ball_v7.FCStd'));p=d.getObject('Params')
with zipfile.ZipFile(root/'Ball_v7.FCStd') as z:
 path=out/'GSledChannel.brep';path.write_bytes(z.read('GSledChannel.Shape.brp'))
 sweep=Part.Shape();sweep.importBrep(str(path))
report={}
for distance in [58.5,62.5,66.5]:
 p.stepdown_d=distance
 stand=bg.stepdown_stand(bg.P(p))
 cut=stand.cut(sweep).cut(bg.board_relief(bg.P(p)))
 report[str(distance)]=[{'volume':s.Volume,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]} for s in cut.Solids]
 (out/'v7_rail_probe.json').write_text(json.dumps(report,indent=2))
 print(distance,report[str(distance)],flush=True)
