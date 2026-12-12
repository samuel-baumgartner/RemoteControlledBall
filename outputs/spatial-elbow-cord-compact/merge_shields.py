from build import *
from apply_compact import apply
source=ROOT/'input/shield-integrated.FCStd'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='54c6eec01c210cba824bfaed16b64d21c25bb55a2c025c98b276513f9278cdb7'
d=A.openDocument(str(source));r=apply(d);r['shield_source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest();r['idempotent_second_apply']=apply(d)['passed']
d.Motion.DriveStatus='Compact transmission prototype: validation pending; physical fit/load/slip untested'
d.Motion.DriveGeometryValidated=False
d.Motion.recompute();d.saveAs(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'))
(ROOT/'elbow-delta-manifest.json').write_text(json.dumps(r,indent=2))
