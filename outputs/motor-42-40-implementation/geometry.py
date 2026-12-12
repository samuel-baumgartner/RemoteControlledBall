"""Read-only source access; corrected hardware, no original purchase-spec edits."""
from pathlib import Path
import FreeCAD as A,Part,hashlib,json
P=Path(__file__).resolve().parent
SOURCE=P.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd'
SHA='2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b'
V=A.Vector
NAMES=['WSMotor','SideMotorR','SideMotorL','PitchR','PitchL','HandR','HandL']
def open_source():
 assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SHA
 return A.openDocument(str(SOURCE))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
def tx(s,p):
 t=s.copy();t.Placement=p*t.Placement;return t
def corrected():
 # Geometry uses shortest body-face interpretation; envelope covers boss-face reading.
 body=Part.makeBox(40,42,42,V(-20,-21,-21))
 boss=Part.makeCylinder(12,3,V(20,0,0),V(1,0,0))
 shaft=Part.makeCylinder(2.5,23.5,V(20,0,0),V(1,0,0))
 return body.fuse(boss).fuse(shaft).removeSplitter()
def motors(d):
 r={}
 centers={'WSMotor':(0,39.25,-33),'SideMotorR':(25.75,-24.0887018289,-26.7532137172),'SideMotorL':(-25.75,-24.0887018289,-26.7532137172)}
 for n,c in centers.items():
  axis=V(0,1,0) if n=='WSMotor' else V(1 if n.endswith('R') else -1,0,0)
  p=A.Placement(V(*c),A.Rotation(V(1,0,0),axis))
  r[n]=tx(world(d.getObject(n)),p.inverse())
 for n in NAMES[3:]:r[n]=corrected()
 return r
EDITABLE={'PendulumFrame','BatteryCase','CapL','CapR','GArmLidL','GArmLidR'}
REPLACED={'GElbowR','GElbowL','GArmPinionR','GArmPinionL','WSGearPrint'}
def fixed(d):
 names=json.loads((P.parent/'motor-clip-mounts/physical-names.json').read_text())
 return {n:world(d.getObject(n)) for n in names if d.getObject(n) and n not in EDITABLE|REPLACED|set(NAMES)}
