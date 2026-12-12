"""Map exact final frame layer islands to real source features and open faces."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App,Part,MeshPart,Mesh
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
root=R/'validation_v7_screwfree';meshpath=root/'print_kit_v5/PendulumFrame.stl';meshhash=hashlib.sha256(meshpath.read_bytes()).hexdigest();matched=None
for report in sorted(root.glob('parent_print_*/*.json'),reverse=True):
 data=json.loads(report.read_text())
 if not isinstance(data,dict):continue
 for row in data.get('parts',[]):
  if 'PendulumFrame' in row.get('file','') and row.get('sha256')==meshhash and 'floating_islands' in row:matched=(report,row);break
 if matched:break
assert matched,'No independent layer report matches exact final Frame mesh'
report,row=matched;islands=row['floating_islands'];src=root/'checkpoint_v5/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params)
# Reproduce the exact print transform, including actual mesh-to-bed shift.
s=d.PendulumFrame.Shape.copy();s.Placement=App.Placement(App.Vector(),App.Rotation(App.Vector(0,1,0),-90)).multiply(s.Placement);pre=s.BoundBox.ZMin;s.translate(App.Vector(0,0,-pre));mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False);post=mesh.BoundBox.ZMin;mesh.translate(0.,0.,-post);replica=O/'PendulumFrame.transform_check.stl';mesh.write(str(replica));actual=Mesh.Mesh(str(meshpath));bounds=lambda b:[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax];bounds_error=max(abs(a-b) for a,b in zip(bounds(actual.BoundBox),bounds(mesh.BoundBox)));assert bounds_error<1e-6
shift=-pre-post
features={o.Name:o.Shape.copy() for o in d.PendulumSolids.Shapes};features.update({o.Name:o.Shape.copy() for o in d.PendulumFrameRaw.Shapes if o.Name!='PendulumTrimmed'});features.update({n:d.getObject(n).Shape.copy()for n in ('GCNCEntryLeaf','GESPEntryLeaf','GPCBLeftBypass')});features['CNCStand']=bg.cnc_stand(p);features['SteckStand']=bg.steck_stand(p);features['StepdownStand']=bg.stepdown_stand(p)
sh=dict(features);pairs=[];rows=[]
for i,entry in enumerate(islands):
 a,b,c,e=entry['bounds_xy_mm'];x=entry['z_mm']-shift;bounds=[x-.1,x+.1,b,e,-c,-a];key='island'+str(i);sh[key]=bg.box(*bounds);rows.append({'index':i,'layer':entry['layer'],'assembly_bounds_xyz_mm':bounds,'print_z_mm':entry['z_mm'],'print_area_mm2':entry['area_mm2']})
 for name in features:pairs.append((key,name))
rs=check_pairs(sh,pairs,workers=3)
for row in rows:
 key='island'+str(row['index']);row['source_contacts']=[{'feature':b,'common_mm3':v.volume} for (a,b),v in zip(pairs,rs) if a==key and v.volume>.001]
r={'ready':all(row['source_contacts'] for row in rows),'model_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'mesh_sha256':meshhash,'layer_report':str(report.relative_to(root)),'print_translation_mm':shift,'transform_replica_sha256':hashlib.sha256(replica.read_bytes()).hexdigest(),'transform_mesh_bounds_error_mm':bounds_error,'transform_scope':'Same exact input BREP and prescribed rigid print rotation; independent tessellation may differ, while all six final bed bounds match actual audited mesh within1e-6mm','rows':rows,'pair_volumes':[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,rs)]};(O/'frame_island_source_map_v5.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
