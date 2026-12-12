"""Repair only saved GUI camera and mesh bed alignment, preserving model data."""
import os,sys,json,hashlib,ast,zipfile,re,shutil,xml.etree.ElementTree as E
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Mesh
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from v7_view import reset_camera,settle_gui,assert_camera
src=R/'validation_v7_screwfree/checkpoint/Ball_v7.FCStd';meta=json.loads(src.with_name('v7_screwfree_build.json').read_text());assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['provenance']['candidate_sha256']
contract={}
for n in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(n,ast.Assign):
  for target in n.targets:
   if isinstance(target,ast.Name) and target.id in ('PRINTED','HARDWARE'):contract[target.id]=set(ast.literal_eval(n.value))
physical=contract['PRINTED']|contract['HARDWARE'];Gui.getMainWindow().show();d=App.openDocument(str(src));App.setActiveDocument(d.Name)
def normalized_brep(o):
 text=o.Shape.exportBrepToString()
 def number(m):
  value=round(float(m.group()),12)
  return format(0. if value==0 else value,'.12f')
 return hashlib.sha256(re.sub(r'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?',number,text).encode()).hexdigest()
def snapshot():
 return {'types':{o.Name:o.TypeId for o in d.Objects},'normalized_brep':{n:normalized_brep(d.getObject(n)) for n in physical},'metrics':{n:{'volume':d.getObject(n).Shape.Volume,'bounds':[getattr(d.getObject(n).Shape.BoundBox,k) for k in ('XMin','XMax','YMin','YMax','ZMin','ZMax')],'placement':list(d.getObject(n).Placement.toMatrix().A)} for n in physical},'brep':{n:hashlib.sha256(d.getObject(n).Shape.exportBrepToString().encode()).hexdigest() for n in physical},'expressions':{o.Name:list(getattr(o,'ExpressionEngine',[])) for o in d.Objects},'proxies':{o.Name:{'module':type(o.Proxy).__module__,'class':type(o.Proxy).__name__,'cache':json.dumps(o.Proxy.dumps(),sort_keys=True)} for o in d.Objects if hasattr(o,'Kind')},'groups':{o.Name:[a.Name for a in o.Group] for o in d.Objects if o.TypeId=='App::Part'},'colors':{n:[list(d.getObject(n).ViewObject.ShapeAppearance[0].DiffuseColor),d.getObject(n).ViewObject.Transparency] for n in physical}}
before=snapshot();settle_gui(2.);view=reset_camera(d,physical);bounds=App.BoundBox()
for n in physical:bounds.add(d.getObject(n).Shape.BoundBox)
camera_before=assert_camera(view,bounds);out=O/'Ball_v7.FCStd';d.saveAs(str(out));settle_gui(1.)
# Independently inspect the actual serialized camera, not only a good image.
def saved_camera(path):
 root=E.fromstring(zipfile.ZipFile(path).read('GuiDocument.xml'));text=root.find('.//Camera').attrib['settings']
 def f(n):return [float(v) for v in re.search(r'(?m)^\s*'+n+r'\s+([^\n]+)',text).group(1).split()]
 pos=App.Vector(*f('position'));dist=(pos-bounds.Center).Length;near=f('nearDistance')[0];far=f('farDistance')[0];focal=f('focalDistance')[0]
 assert dist>bounds.DiagonalLength and abs(dist-focal)<.03 and 0<near<dist<far,text
 return {'position':list(pos),'distance':dist,'focal_distance':focal,'near':near,'far':far}
saved_before=saved_camera(out);App.closeDocument(d.Name);d=App.openDocument(str(out));App.setActiveDocument(d.Name);settle_gui(2.);after=snapshot();camera_after=assert_camera(Gui.activeDocument().activeView(),bounds)
proof={n:before[n]==after[n] for n in before if n not in ('brep','metrics')}
metric_deltas={n:{'volume':abs(before['metrics'][n]['volume']-after['metrics'][n]['volume']),'bounds':max(abs(a-b) for a,b in zip(before['metrics'][n]['bounds'],after['metrics'][n]['bounds'])),'placement':max(abs(a-b) for a,b in zip(before['metrics'][n]['placement'],after['metrics'][n]['placement']))} for n in physical}
proof['metrics']=all(q['volume']<1e-6 and q['bounds']<1e-9 and q['placement']<1e-9 for q in metric_deltas.values())
assert all(proof.values()),proof
Gui.activeDocument().activeView().saveImage(str(O/'v7_screwfree_assembly.png'),1800,1400,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();Gui.activeDocument().activeView().saveImage(str(O/'v7_screwfree_interior.png'),1800,1400,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
# Rebed actual mesh vertices, retaining every triangle and model orientation.
(O/'print_checks').mkdir();manifest=json.loads((src.parent/'print_checks/manifest.json').read_text());meshrows=[]
for row in manifest:
 mesh=Mesh.Mesh(str(src.parent/'print_checks'/row['file']));z=mesh.BoundBox.ZMin;mesh.translate(0.,0.,-z);path=O/'print_checks'/row['file'];mesh.write(str(path));row['brep_bed_z']=row['bed_z'];row['bed_z']=mesh.BoundBox.ZMin;row['mesh_bed_translation_mm']=-z;meshrows.append({'name':row['name'],'before_z':z,'after_z':mesh.BoundBox.ZMin})
(O/'print_checks/manifest.json').write_text(json.dumps(manifest,indent=2));r={'ready':True,'input_sha256':meta['provenance']['candidate_sha256'],'candidate_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'generator_sha256':bg._GENERATOR_REVISION,'proof':proof,'raw_brep_changed':[n for n in physical if before['brep'][n]!=after['brep'][n]],'normalized_brep_changed':[n for n in physical if before['normalized_brep'][n]!=after['normalized_brep'][n]],'metric_deltas':metric_deltas,'camera_before':camera_before,'saved_camera':saved_before,'reopened_camera':camera_after,'meshes':meshrows,'input_unchanged':hashlib.sha256(src.read_bytes()).hexdigest()==meta['provenance']['candidate_sha256']};(O/'v7_screwfree_presentation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
