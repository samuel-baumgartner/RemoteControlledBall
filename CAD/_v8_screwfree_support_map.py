"""Map independent sections of the exact final STL kit back to actual CAD space."""
import os,json,hashlib
from pathlib import Path
import FreeCAD as App,MeshPart
import ballgen8_functional,ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR'])
manifest_path=R/'screwfree_v8/print_checks.json';manifest=json.loads(manifest_path.read_text());entries={row['part']:row for row in manifest['parts']}
source=R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'
assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['input_sha256']
d=App.openDocument(str(source));audits={}
for path in sorted((R/'screwfree_v8').glob('parent_print_*/*.json')):
 report=json.loads(path.read_text())
 for item in report.get('parts',[]):
  if 'floating_islands'not in item or 'overhangs_beyond_45_degrees'not in item:continue
  name=Path(item['file']).stem
  if name in entries and item['sha256']==entries[name]['sha256']:
   audits[name]=(path,item)
missing=sorted(set(entries)-set(audits));assert not missing,missing
result={'input_sha256':manifest['input_sha256'],'generator_sha256':manifest['generator_sha256'],'manifest_sha256':hashlib.sha256(manifest_path.read_bytes()).hexdigest(),'parts':{}}
for name,(audit_path,item)in audits.items():
 if not(item['floating_islands']or item['overhangs_beyond_45_degrees']):continue
 up=entries[name]['orientation_up'];sh=d.getObject(name).Shape.copy();mesh=MeshPart.meshFromShape(Shape=sh,LinearDeflection=.025,AngularDeflection=.12,Relative=False)
 rot=App.Rotation(App.Vector(*up),App.Vector(0,0,1));mesh.transform(App.Placement(App.Vector(),rot).toMatrix());bb=mesh.BoundBox;shift=App.Vector(bb.XMin,bb.YMin,bb.ZMin)
 def maprow(row):
  a,b,c,e=row['bounds_xy_mm'];z=row['z_mm'];points=[rot.inverted().multVec(App.Vector(x,y,z)+shift)for x in(a,c)for y in(b,e)]
  return {**row,'world_bounds_xyz_mm':[[min(getattr(q,k)for q in points),max(getattr(q,k)for q in points)]for k in('x','y','z')]}
 result['parts'][name]={'stl_sha256':entries[name]['sha256'],'audit_file':str(audit_path.relative_to(R)),'audit_sha256':hashlib.sha256(audit_path.read_bytes()).hexdigest(),'up_vector':up,'rotated_mesh_min_xyz_mm':list(shift),'islands':[maprow(x)for x in item['floating_islands']],'overhangs':[maprow(x)for x in item['overhangs_beyond_45_degrees']]}
p=bg.P(d.Params);result['mount_dimensions']={'board_fit':p.board_fit,'pcb_groove_fit':p.pcb_groove_fit,'pcb_thickness':p.pcb_thickness,'tray_wall':p.tray_wall,'frame_refs':bg.frame_refs(p)}
for name in('cnc','steck','stepdown'):
 b=bg.board(p,name);result['mount_dimensions'][name]={'layout':b,'ends':bg.ends(b),'pcb_normal_bounds':bg.pcb_n(p,b),'slides_vertically':bg.slides_vertically(b)}
(O/'support_map.json').write_text(json.dumps(result,indent=2));print('MAPPED',len(result['parts']),'flagged parts; exact',len(entries),'STL hashes verified',flush=True)
