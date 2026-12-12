import FreeCAD as A,Part,json,hashlib,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
app=json.loads((ROOT/'application.json').read_text());e=ROOT.parent/'spatial-elbow-cord/environment.json';env=json.loads(e.read_text());assert env['passed']
att=json.loads((e.parent/'integration-attestation.json').read_text());assert att['model_sha256']==app['input_sha256']
radii={}
for p in sorted(ROOT.glob('mount-domain-*.brep')):
 s=Part.Shape();s.importBrep(str(p));radii[p.name]=max(v.Point.Length for v in s.Vertexes)
# All delta additions are polyhedral; a convex norm reaches its maximum at a vertex.
maximum=max(radii.values());minimum=min(env['analytic_minimum_norm_mm'].values())
r={'passed':maximum<94.5 and minimum>maximum,'input_sha256':app['input_sha256'],'output_sha256':app['output_sha256'],'new_mount_maximum_origin_radius_mm':radii,'new_mount_max_radius_mm':maximum,'audited_moving_elbow_minimum_radius_mm':minimum,'continuous_radial_separation_mm':minimum-maximum,'source_motion_evidence_sha256':hashlib.sha256(e.read_bytes()).hexdigest(),'scope':'Reuse unchanged connected-source full shoulder/root0..50/fold-35..35 transmission radial bound; all chassis rotations preserve norm. Internal unchanged motor solids additionally tested with exact CAD pairs. Shell sampled exact pairs are separate; spherical bounds alone do not exclude collar/gear material.'}
(ROOT/'continuous-motion.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
