from build import *
import Mesh
p=ROOT/'print-manifest.json';r=json.loads(p.read_text())
for item in r['parts']:
 m=Mesh.Mesh(str(ROOT/item['file']));item['freecad_mesh_is_solid']=m.isSolid();item['freecad_nonmanifolds']=m.hasNonManifolds();item['self_intersections']=m.hasSelfIntersections()
 assert item['freecad_mesh_is_solid'] and not item['freecad_nonmanifolds'] and not item['self_intersections'],item['file']
 print('INDEPENDENT MESH PASS',item['file'],flush=True)
p.write_text(json.dumps(r,indent=2))
