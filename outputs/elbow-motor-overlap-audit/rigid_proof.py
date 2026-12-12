"""Supplement: rigid common-ancestor pose, actual material core, XML visibility/roles."""
import FreeCAD as A, Part, json, hashlib, zipfile, xml.etree.ElementTree as E, math
from pathlib import Path
O=Path(__file__).resolve().parent;ROOT=O.parents[1]
def read(f):
 s=Part.Shape();s.importBrep(str(O/f));return s
def tx(s,p):
 s=s.copy();s.Placement=p*s.Placement;return s
def bounds(s):
 b=s.BoundBox;return [b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]
def cylinders(s):
 return [dict(radius=f.Surface.Radius,center=list(f.Surface.Center),axis=list(f.Surface.Axis)) for f in s.Faces if type(f.Surface).__name__=='Cylinder']
R=json.loads((O/'audit.json').read_text());P=A.Placement(A.Vector(),A.Rotation(A.Vector(1,0,0),23))
for item,tag in zip(R['inputs'],['connected','compact','powered']):
 a,b,c=[read(tag+'-'+n+'.brep') for n in ['hand-motor','MainGear','body-core']]
 actual_core=a.common(c);hit=actual_core.common(b);moved=tx(a,P).common(tx(b,P));moved_core=tx(actual_core,P).common(tx(b,P))
 item['rigid_common_ancestor_23deg']={'matrix':list(P.toMatrix().A),'method':'Left-multiply BOTH world shapes by same rigid ancestor delta P. Native object placements stay fixed; no expression-driven relative gear spin. Equivalent to Pendulum global placement changing from identity to Rx(23).','whole_common_mm3':moved.Volume,'whole_common_bounds_mm':bounds(moved),'actual_core_common_mm3':moved_core.Volume,'volume_invariance_error_mm3':abs(moved.Volume-item['as_loaded']['whole_motor_gear_common']['volume_mm3'])}
 item['actual_motor_body_core']={'method':'Actual hand motor solid COMMON analytic 34x42x42 source core, then COMMON actual MainGear; excludes all material outside core, including boss/shaft/connector.','actual_core_volume_mm3':actual_core.Volume,'gear_common_mm3':hit.Volume,'gear_common_bounds_mm':bounds(hit),'valid':hit.isValid()}
 actual_core.exportBrep(str(O/(tag+'-actual-body-core.brep')));hit.exportBrep(str(O/(tag+'-actual-core-intersection.brep')))
 item['kinematic_control_caveat']='poses[] changes chassis_angle alone, so MainGear relative spin also changes by (shell_angle-chassis_angle)*ring_teeth/pinion_teeth. Those volumes are a different relative pose, not rigid invariance error. rigid_common_ancestor_23deg supplies the invariant check.'
 item['gear_cylinders_world']=cylinders(b);item['MainMotor_cylinders_world']=cylinders(read(tag+'-MainMotor.brep'))
 r=E.fromstring(zipfile.ZipFile(ROOT/item['input']).read('Document.xml'))
 def obj(n):return next(x for x in r.findall('./ObjectData/Object') if x.attrib['name']==n)
 def props(n):return {p.attrib['name']:E.tostring(p,encoding='unicode') for p in obj(n).findall('./Properties/Property')}
 item['native_XML_role_evidence']={n:{k:v for k,v in props(n).items() if k in ['Visibility','Base','Tool','Shapes','Label','Placement','ExpressionEngine']} for n in ['MainGear','MainGearBody','MainMotor','MainMotorShaftD','GMainBore','GearSleeve','PinionTeeth']}
 for n,o in item['objects'].items():
  p=props(n).get('Visibility','');o['persisted_visibility']= 'true' in p if p else None
 assert hashlib.sha256((ROOT/item['input']).read_bytes()).hexdigest()==item['sha256_before']
 print(tag,'actual material core collision',hit.Volume,'rigid23',moved.Volume,'core23',moved_core.Volume,flush=True)
R['all_input_hashes_final_verified']=True
R['evidence_images']=['interference-overview.png','interference-cutaway-x45.png']
R['renderer']=json.loads((O/'renderer.json').read_text())
( O/'audit.json').write_text(json.dumps(R,indent=2))
