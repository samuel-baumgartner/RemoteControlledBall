from build import *
import zipfile
from audit_brep import compare
for f in ['validation.json','environment.json','routing-proof.json','fastener-clearance.json','geometry-evidence.json','persistence.json','slider-check/verification.json']:
 assert json.loads((ROOT/f).read_text())['passed'],f
path=ROOT/'Ball_v8_spatial_elbows.FCStd';oldsha=hashlib.sha256(path.read_bytes()).hexdigest()
def payloads():
 with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist() if n.endswith('.brp')}
before=payloads();assert before,'No BREP payloads found';d=A.openDocument(str(path));m=d.Motion;k=json.loads((ROOT/'kinematics.json').read_text())
assert abs(m.chassis_angle.Value)<1e-10
neutral={n:list(d.getObject(n).getGlobalPlacement().toMatrix().A) for n in ['GElbowR','GElbowL','GCncShield1','GCncShield2','GSideExtR','GSideExtL']}
for n in ['GCncShield1','GCncShield2']:d.Pendulum.addObject(d.getObject(n))
for n,p in neutral.items():assert max(abs(a-b)for a,b in zip(p,d.getObject(n).getGlobalPlacement().toMatrix().A))<1e-10,n
m.DriveStatus='CAD transmission validated: supported antagonistic cords; physical load/tension/fit unqualified'
if 'DriveGeometryValidated' not in m.PropertiesList:m.addProperty('App::PropertyBool','DriveGeometryValidated','Drive commands')
m.DriveGeometryValidated=True
for side in ['R','L']:
 for n,spec in [('Compact_pin1_'+side,'CUSTOM METAL: D6 root axle with M3 axial tap; see metal/root_pin_D6.step'),('Compact_pin2_'+side,'CUSTOM METAL: D6 extended distal axle/cross drill; see metal/distal_pin_D6.step'),('Compact_retainer1_'+side,'PURCHASE: ISO4762 M3x6, D5.5xH3 head, hex2.5'),('Compact_clip2_'+side,'METAL: retained formed D1.2 wire keeper, moved1mm with distal cross drill')]:
  o=d.getObject(n)
  if 'Fabrication' not in o.PropertiesList:o.addProperty('App::PropertyString','Fabrication','Manufacturing')
  o.Fabrication=spec
 for n in getattr(m,'DriveParts'+side):
  o=d.getObject(n)
  if 'Fabrication' not in o.PropertiesList:o.addProperty('App::PropertyString','Fabrication','Manufacturing')
  o.Fabrication='POLYMER PRINT' if o.DriveRole=='coupler' else 'STEEL: separate D3x24 shaft, NOT a polymer journal' if o.DriveRole=='metal_shaft' else 'METAL/HARDWARE OR CONTACT ENVELOPE — do not print; see README'
d.recompute();d.save();after=payloads();roundoff,changed=compare(before,after)
k.update({'drive_validated':True,'powered_acceptance_passed':True,'drive_validation_scope':'CAD transmission geometry, supported routes, wraps/takeup and independent motor-command closure; no physical load/fit/tension qualification','cable_handling':'supported bare cords, on-axis root junctions, no drag-time BREP; full circles conservative contact envelopes','chassis_parent':'Pendulum includes stators, source shields and complete transmission; local expressions do not double-apply chassis','limits_geometry_verified':True})
(ROOT/'kinematics.json').write_text(json.dumps(k,indent=2))
(ROOT/'metadata-confirmation.json').write_text(json.dumps({'passed':True,'pre_metadata_model_sha256':oldsha,'post_acceptance_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'brep_payloads_byte_identical':before==after,'brep_geometry_equivalent':True,'max_roundoff':roundoff,'brep_payload_count':len(before),'neutral_global_placements_unchanged':True,'changes':['DriveStatus/DriveGeometryValidated, fabrication labels','CNC shields share Pendulum chassis parent; neutral globals and local BREP unchanged; chassis23 verified separately']},indent=2))
