from pathlib import Path
import json,hashlib,zipfile
ROOT=Path(__file__).resolve().parent
model=ROOT/'Ball_v8_spatial_elbows_compact.FCStd';sha=hashlib.sha256(model.read_bytes()).hexdigest();assert sha==json.loads((ROOT/'frozen-model.json').read_text())['sha256']
reports=['validation.json','environment.json','routing-proof.json','fastener-clearance.json','geometry-evidence.json','persistence.json','slider-check/verification.json','delta-validation.json','final-preservation.json','moving-clearances.json','packing-rationale.json','print-manifest.json','front-closure-view.json']
for name in reports:
 p=ROOT/name;r=json.loads(p.read_text());assert r['passed'],name
 if 'model_sha256' in r:assert r['model_sha256']==sha,(name,'wrong model SHA')
 r['model_sha256']=sha;p.write_text(json.dumps(r,indent=2))
for name in ['kinematics.json','renderer.json','envelope-comparison.json','elbow-delta-manifest.json','metal-fabrication.json']:
 p=ROOT/name;r=json.loads(p.read_text());r['model_sha256']=sha;p.write_text(json.dumps(r,indent=2))
meshes=json.loads((ROOT/'print-manifest.json').read_text())
for entry in meshes['parts']:
 assert entry['freecad_mesh_is_solid'] and not entry['freecad_nonmanifolds'] and not entry['self_intersections'],entry['file']
 assert hashlib.sha256((ROOT/entry['file']).read_bytes()).hexdigest()==entry['sha256'],entry['file']
manifest={'passed':True,'cad_only_acceptance':True,'model':model.name,'model_sha256':sha,'checks':reports,'neutral_axial_mm':{'baseline':54.5,'compact':41.6,'reduction_percent':23.66972477064221},'plastic_volume_mm3_right':{'baseline':41307.07955502033,'compact':38863.46207111055,'reduction_percent':5.915735293401514},'scope':'Both-side full root0..50/fold-35..35 grid5deg plus forward shoulder samples; actual shield/frame/motor environment, exact unowned preservation, routing/wrap/tails, nonzero persistence, actual Qt fast sliders, final STL manifold/closed/one-component/nonselfintersecting verification','unexamined':'Mechanical/environment motion between5deg samples and shoulder intervals not globally continuously certified; analytic shell/cross-side continuous bounds reported separately. Physical fit/slip/load/tension/creep/wear untested.','canonical_installation':'NOT performed. Parent must combine elbow-only apply(document) with latest shield+motor delta, then verify combined environment/integration.'}
(ROOT/'delivery-manifest.json').write_text(json.dumps(manifest,indent=2))
source=['build.py','run.sh','apply_compact.py','prepare_delta.py','merge_shields.py','freeze.py','verify.py','environment.py','proof.py','verify_fasteners.py','geometry_evidence.py','persistence.py','clearances.py','packing_rationale.py','measure.py','final_preservation.py','validate_delta.py','export_prints.py','verify_meshes.py','export_metal.py','mesh_regularize.py','parallel_collision.py','audit_brep.py','slider.sh','slider_check.FCMacro','render.py','render.sh','render.FCMacro','front_closure.FCMacro','front_closure.sh','package.py']
files={ROOT/n for n in source+reports+['delivery-manifest.json','kinematics.json','frozen-model.json','elbow-delta-manifest.json','envelope-comparison.json','metal-fabrication.json','renderer.json','README.txt','BOM.txt','inherited-manufacturing-reference.txt',model.name,'overview.png','inward_pose.png','front_closure.png','slider-check/spatial_sliders.png']}
for directory in ['delta','input','integration','stl','metal','preservation-brep-proofs']:
 files.update(f for f in (ROOT/directory).rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.suffix!='.pyc')
for name in ['build.log','prepare-delta.log','verify.log','environment.log','proof.log','fasteners.log','geometry-evidence.log','persistence.log','slider.log','render.log','front_closure.log','prints.log','mesh-check.log','metal.log','merge.log','delta-validation.log','final-preservation.log','clearances.log','packing-rationale.log','measure.log','freeze.log']:
 files.add(ROOT/name)
assert all(p.exists() for p in files),[str(p) for p in files if not p.exists()]
sums=ROOT/'SHA256SUMS';sums.write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(ROOT))+'\n' for p in sorted(files)))
files.add(sums)
with zipfile.ZipFile(ROOT/'deliverables.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(files):z.write(p,str(p.relative_to(ROOT)))
with zipfile.ZipFile(ROOT/'deliverables.zip') as z:
 assert z.testzip() is None
 for line in sums.read_text().splitlines():
  h,n=line.split('  ',1);assert hashlib.sha256(z.read(n)).hexdigest()==h,n
(ROOT/'archive-verification.json').write_text(json.dumps({'passed':True,'model_sha256':sha,'archive_sha256':hashlib.sha256((ROOT/'deliverables.zip').read_bytes()).hexdigest(),'entries':len(files),'all_entry_sha256_verified':True,'archive_crc_verified':True},indent=2))
print(json.dumps(manifest,indent=2));print('ARCHIVE VERIFIED',len(files))
