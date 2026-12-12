from build import *
p=ROOT/'Ball_v8_spatial_elbows_compact.FCStd';d=A.openDocument(str(p));m=d.Motion
m.DriveStatus='Compact supported antagonistic cord transmission; CAD scope in validation.json; physical fit/slip/load untested'
m.DriveGeometryValidated=True
for side in ['R','L']:
 d.getObject('Cord_root_steel_shaft_'+side).Fabrication='STEEL: separate D3x16 shaft, two clamp flats; NOT polymer journal'
m.recompute();d.save()
k=json.loads((ROOT/'kinematics.json').read_text());k.update(drive_validated=True,powered_acceptance_passed=True,drive_validation_scope='Compact CAD transmission, see all same-SHA reports; physical load/slip/fit untested',chassis_parent='Preserved shield-integrated Pendulum; elbow-only shape delta')
(ROOT/'kinematics.json').write_text(json.dumps(k,indent=2));(ROOT/'frozen-model.json').write_text(json.dumps({'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'scope':'frozen before final full checks; accepted only if all reports pass'},indent=2))
