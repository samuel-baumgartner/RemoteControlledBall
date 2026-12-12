import FreeCAD as A,Part,json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd'
assert hashlib.sha256(SRC.read_bytes()).hexdigest()=='2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b'
d=A.openDocument(str(SRC))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement();return s
def bounds(s):
 b=s.BoundBox;return [b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]
names=json.loads((ROOT.parent/'motor-clip-mounts/physical-names.json').read_text())
r={n:dict(bounds=bounds(world(d.getObject(n))),placement=list(d.getObject(n).getGlobalPlacement().toMatrix().A),volume=world(d.getObject(n)).Volume) for n in names if d.getObject(n)}
r['elbowR']=[dict(index=i,bounds=bounds(s),volume=s.Volume) for i,s in enumerate(world(d.GElbowR).Solids)]
r['cylindersR']=[dict(center=list(f.Surface.Center),axis=list(f.Surface.Axis),radius=f.Surface.Radius) for f in world(d.GElbowR).Solids[5].Faces if isinstance(f.Surface,Part.Cylinder)]
r['expressions']={n:list(d.getObject(n).ExpressionEngine) for n in ['GElbowR','GArmR','GArmLinkR']}
(ROOT/'inventory.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if not k.startswith('Cord')},indent=2))
