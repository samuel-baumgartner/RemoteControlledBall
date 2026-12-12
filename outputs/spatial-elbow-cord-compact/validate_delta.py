from build import *
from apply_compact import apply,snapshot,NAMES,neutral,digest
src=ROOT/'input/shield-integrated.FCStd';d=A.openDocument(str(src));m=d.Motion
m.chassis_angle=23
for side in ['r','l']:
 m.setExpression('elbow_pitch_'+side,None)
 for p,v in [('arm_angle',60),('elbow_pitch',25),('elbow_fold',-20)]:setattr(m,p+'_'+side,v)
d.recompute();before=snapshot(d);r=apply(d);one={n:digest(neutral(d.getObject(n))) for n in NAMES};apply(d);assert one=={n:digest(neutral(d.getObject(n))) for n in NAMES}
r['idempotent_exact_changed_brep_hashes']=True;r['nonzero_pose']={'chassis':23,'shoulder':60,'root':25,'fold':-20};r['input_sha256']=hashlib.sha256(src.read_bytes()).hexdigest();r['CncShieldDelta_properties']=r['preserved_snapshot']['CncShieldDelta'];assert 'Specification' in r['CncShieldDelta_properties']['properties'] and 'PrintOrientation' in r['CncShieldDelta_properties']['properties']
# Reject unexpected joint interface before mutation.
original=m.Joint1PivotR;m.Joint1PivotR=original+V(.1,0,0)
try:apply(d)
except AssertionError:r['rejects_unexpected_interface']=True
else:raise AssertionError('stale interface accepted')
m.Joint1PivotR=original
(ROOT/'delta-validation.json').write_text(json.dumps(r,indent=2))
