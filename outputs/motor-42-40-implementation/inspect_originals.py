import FreeCAD as A, Part,json,sys,hashlib,platform
from pathlib import Path
P=Path(__file__).resolve().parent
D=A.openDocument(str(P.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd'))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
r={}
for n in ['MainMotor','WSMotor','SideMotorR','SideMotorL']:
 s=world(D.getObject(n));r[n]={'volume':s.Volume,'bounds':str(s.BoundBox),'planes':[],'cylinders':[]}
 for f in s.Faces:
  if isinstance(f.Surface,Part.Plane) and f.Area>200:r[n]['planes'].append({'area':f.Area,'center':list(f.CenterOfMass),'axis':list(f.Surface.Axis)})
  if isinstance(f.Surface,Part.Cylinder):r[n]['cylinders'].append({'r':f.Surface.Radius,'center':list(f.Surface.Center),'axis':list(f.Surface.Axis),'bounds':str(f.BoundBox)})
(P/'original-motors.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r,indent=2))
