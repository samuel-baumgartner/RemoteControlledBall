import os,json,hashlib
from pathlib import Path
import FreeCAD as A,Part,MeshPart
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=A.openDocument(str(R/'revision_practical_v8/candidate/Ball_v8.FCStd'));p=b.P(d.Params);V=A.Vector
r={'native_sha256':hashlib.sha256((R/'revision_practical_v8/candidate/Ball_v8.FCStd').read_bytes()).hexdigest(),'meshes':[]}
roof=b.integral_ws_top_latches(p);r['roof']={'null':roof.isNull(),'valid':roof.isValid(),'volume':roof.Volume,'solids':len(roof.Solids),'bounds':str(roof.BoundBox)}
entries={q['part']:q for q in json.loads((R/'revision_practical_v8/candidate/print_checks/manifest.json').read_text())['parts']};s=d.PendulumFrame.Shape.copy()
for name,shape,ld,ad in [('fine',s,.012,.08),('refined',s.removeSplitter(),.025,.12)]:
 row={'name':name,'shape_valid':shape.isValid(),'shape_solids':len(shape.Solids),'volume_delta':shape.Volume-s.Volume,'bounds_delta':max(abs(getattr(shape.BoundBox,k)-getattr(s.BoundBox,k))for k in('XMin','XMax','YMin','YMax','ZMin','ZMax'))};m=MeshPart.meshFromShape(Shape=shape,LinearDeflection=ld,AngularDeflection=ad,Relative=False);m.transform(A.Placement(V(),A.Rotation(V(*entries['PendulumFrame']['orientation_up']),V(0,0,1))).toMatrix());bb=m.BoundBox;m.translate(-bb.XMin,-bb.YMin,-bb.ZMin);file=O/('PendulumFrame_'+name+'.stl');m.write(str(file));row.update(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),facets=m.CountFacets);r['meshes'].append(row);(O/'export_probe.json').write_text(json.dumps(r,indent=2))
