import FreeCAD as A,Part,json,zipfile,tempfile
from apply_shields import ROOT
app=json.loads((ROOT/'application.json').read_text())
with tempfile.TemporaryDirectory(dir=str(ROOT)) as tmp:
 from pathlib import Path
 p=Path(tmp)/'shield.brep'
 with zipfile.ZipFile(app['input']) as z:p.write_bytes(z.read('GCncShield1.Shape.brp'))
 s=Part.Shape();s.importBrep(str(p));b=s.BoundBox;s.translate(A.Vector(-(b.XMin+b.XMax)/2,-(b.YMin+b.YMax)/2,-b.ZMin))
 print('vertices',[list(v.Point) for v in s.Vertexes]);print('faces',[(f.Area,list(f.CenterOfMass)) for f in s.Faces])
 s.exportBrep(str(ROOT/'unchanged-shield-local.brep'))
