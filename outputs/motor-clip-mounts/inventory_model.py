import FreeCAD as A,Part,json
from pathlib import Path
root=Path(__file__).resolve().parent
d=A.openDocument(str(root.parent/'cnc-shield-spacing/Ball_v8_spatial_elbows_connected.FCStd'))
items=[]
for o in d.Objects:
 if hasattr(o,'Shape') and not o.Shape.isNull() and o.TypeId!='App::Part':
  s=o.Shape.copy();s.Placement=o.getGlobalPlacement();b=s.BoundBox
  row=dict(name=o.Name,label=o.Label,volume=s.Volume,solids=len(s.Solids),bounds=[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax],placement=str(o.Placement),parents=[p.Name for p in o.InList])
  items.append(row)
  if any(t in (o.Name+o.Label).lower() for t in ['motor','frame','battery','lid','cradle']):print(json.dumps(row),flush=True)
(root/'inventory.json').write_text(json.dumps(items,indent=2))
