"""Read stored BREP topology without recomputing the document."""
import json,os,zipfile
from pathlib import Path
import Part
out=Path(os.environ['REMOTE_OUTPUT_DIR'])
root=Path(__file__).resolve().parent
report={}
with zipfile.ZipFile(root/'Ball_v7.FCStd') as z:
 for name in ['PendulumFrame','PendulumTrimmed','PendulumFrameCut','GCableRibs','BatteryCase','CaseWithSnap','CaseCut','GCaseOuter','GCaseSnap','GElectronicsTrays','GArmSaddle']:
  item=name+'.Shape.brp'
  if item not in z.namelist():continue
  path=out/(name+'.brep');path.write_bytes(z.read(item))
  shape=Part.Shape();shape.importBrep(str(path))
  report[name]=[{'volume':s.Volume,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]} for s in shape.Solids]
(out/'v7_topology.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
