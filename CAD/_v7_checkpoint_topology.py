"""Read completed candidate checkpoint BREP topology without document recomputes."""
import json,os,zipfile
from pathlib import Path
import Part
out=Path(os.environ['REMOTE_OUTPUT_DIR']);root=Path(__file__).resolve().parent;report={}
with zipfile.ZipFile(root/'_v7_geometry_diagnostic.FCStd') as z:
 for name in ['PendulumFrameRaw','PendulumTrimmed','PendulumFrameCut','GCableRibs','GMainLatchHooks','GSledBlock','GWebSled','BatteryCase','GCapFrameMounts','GElectronicsTrays','GArmSaddle']:
  item=name+'.Shape.brp'
  if item not in z.namelist():continue
  path=out/(name+'.brep');path.write_bytes(z.read(item));shape=Part.Shape();shape.importBrep(str(path))
  report[name]={'valid':shape.isValid(),'solids':[{'volume':s.Volume,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]} for s in shape.Solids]}
(out/'v7_checkpoint_topology.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
