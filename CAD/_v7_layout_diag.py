import os,sys,json
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=A.openDocument(str(R/'revision_layout_v7/diagnostic2/failed_diagnostic.FCStd'))
r={'objects':{},'islands':[]};V=A.Vector
for obj in d.Objects:
 if not hasattr(obj,'Shape')or obj.Shape.isNull():continue
 s=obj.Shape;b=s.BoundBox;r['objects'][obj.Name]={'volume':s.Volume,'solids':len(s.Solids),'bounds':[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax],'kind':getattr(obj,'Kind','')}
for i,s in enumerate(d.PendulumFrame.Source.Shape.Solids):
 a=[]
 for name in ('GMainLatchSupport','GElectronicsTrays','GCableRibs','GPCBLeftBypass','GMainLatchHooks','GMainForkAnchors','GWebMain','GWebSled','GCNCEntryLeaf','GESPEntryLeaf'):
  obj=d.getObject(name)
  if obj:a.append((name,s.common(obj.Shape).Volume))
 r['islands'].append({'i':i,'sources':a})
(O/'diagnosis.json').write_text(json.dumps(r,indent=2))
