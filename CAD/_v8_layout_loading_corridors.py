"""Finite lead corridors for constructive loading-path design."""
import os,sys,json
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=A.openDocument(str(R/'revision_layout_v8/candidate/Ball_v8.FCStd'));V=A.Vector;p=b.P(d.Params);frame=d.PendulumFrame.Shape.copy();r={'rows':[]}
for z in(-80.,-70.,-60.,-50.,-40.,-30.,-24.,-20.,-16.,-12.,-8.,0.,4.,8.,12.,16.):
 for x in(-6.6,-4.2,-3.2,-1.7,-.8,1.7):
  tube=Part.makeCylinder(1.6,80,V(x,-3,z),V(0,-1,0));q=frame.common(tube);bb=q.BoundBox;r['rows'].append({'x':x,'z':z,'volume':q.Volume,'bounds':[bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax]if q.Volume>.001 else None})
(O/'loading_corridors.json').write_text(json.dumps(r,indent=2));print('CORRIDORS_DONE',flush=True)
