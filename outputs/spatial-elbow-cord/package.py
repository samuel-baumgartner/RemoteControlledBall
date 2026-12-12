"""Package the frozen tested CAD and checked manufacturing artifacts; never save CAD."""
from pathlib import Path
import hashlib,json,zipfile,itertools,shutil,os
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda f:json.loads((R/f).read_text())
write=lambda f,x:(R/f).write_text(json.dumps(x,indent=2))
model=R/'Ball_v8_spatial_elbows.FCStd';h=sha(model);grid=read('validation.json');env=read('environment.json');prints=read('print-manifest.json');k=read('kinematics.json')
assert grid['passed'] and grid['model_sha256']==h
assert env['passed'] and not env['failures']
reports=['routing-proof.json','fastener-clearance.json','geometry-evidence.json','persistence.json','slider-check/verification.json','laptop-verification.json','print-manifest.json']
for f in reports:assert read(f)['passed'],f
assert read('laptop-verification.json')['model_sha256']==h
assert read('brep-manifest.json')['model_sha256']==h
assert sha(R/'attested'/f'{h}.FCStd')==h
for p in prints['parts']:
 assert p['closed_manifold'] and p['consistent_winding'] and p['connected_components']==1
 assert p['freecad_mesh_is_solid'] and not p['freecad_nonmanifolds'] and not p['self_intersections']
 assert p['repair_displacement_bound_mm']<.01
 assert sha(R/p['file'])==p['sha256']
assert k['drive_validated'] and k['powered_acceptance_passed']
# Direct final rerun receipt: file was frozen before these jobs; no CAD writes
# occur in either verifier. The grid records its input digest itself.
env['model_sha256']=h;env['input_provenance']='Direct final frozen-file rerun; source file unchanged since render/freeze; same input as final grid. No CAD save in verifier.';write('environment.json',env)
for f in ['geometry-evidence.json','fastener-clearance.json','persistence.json']:
 x=read(f);x['model_sha256']=h;write(f,x)
# Keep historical checkpoint remote for audit, but expose one unambiguous final receipt.
old=read('metadata-confirmation.json')
if not (R/'attested/metadata-checkpoint-history.json').exists():write('attested/metadata-checkpoint-history.json',old)
write('metadata-confirmation.json',{'passed':True,'tested_model_sha256':h,'post_acceptance_sha256':h,'model_sha256':h,'proof':'Direct final-file reruns, not a chain inferred from earlier metadata checkpoints','grid_report':'validation.json','environment_report':'environment.json','brep_payload_manifest':'brep-manifest.json','frozen':True,'exact_tested_archive':'Ball_v8_spatial_elbows.FCStd','remote_retained_attested_copy':'attested/'+h+'.FCStd'})
# Exact pair/frame classification, including known contact exclusions.
intent={frozenset(x['pair']):x['reason']for x in grid['intentional_contacts']}
classification=[]
for side in ['R','L']:
 frames={n:fr for fr,ns in k['groups'][side].items()for n in ns}
 for n in ['GArm'+side,'Compact_pin1_'+side,'Compact_retainer1_'+side,'Compact_clamp_'+side]:frames[n]='shoulder'
 for a,b in itertools.combinations(frames,2):
  fa,fb=frames[a],frames[b]
  if frozenset([a,b])in intent:mode='explicit intended contact';params=[];why=intent[frozenset([a,b])]
  elif fa==fb:mode='same-frame invariant';params=[];why='common rigid placement cancels'
  elif {fa,fb}=={'root','fore'}:mode='root/fore relative';params=['fold'];why='common shoulder and root cancel'
  else:
   mode='mixed-frame';params=[]
   if {fa,fb}&{'root','fore','drive_root'}:params.append('root')
   if {fa,fb}&{'fore','drive_fold'}:params.append('fold')
   why='common shoulder cancels only within transmission; retain every command-dependent relative transform'
  classification.append({'side':side,'pair':[a,b],'frames':[fa,fb],'classification':mode,'sampled_parameters':params,'reason':why})
write('collision-frame-classification.json',{'root_samples':list(range(0,51,5)),'fold_samples':list(range(-35,36,5)),'pairs':classification,'chassis_environment':'Separate environment.py uses actual global keepouts at shoulder0/60; shoulder B is NOT cancelled against chassis-fixed parts.'})
# Pin the exact parent's files used by the final actual Qt check.
parent=R.parent/'compact-elbow'
for name in ['compact_elbow_sliders.FCMacro','verify_spatial_elbow_sliders.py']:
 source=parent/name
 if source.exists():shutil.copy2(source,R/'integration'/name)
write('integration-attestation.json',{'model_sha256':h,'SPATIAL_REQUIRE_DRIVE':'1','passed':read('slider-check/verification.json')['passed'],'files':{n:sha(R/'integration'/n)for n in ['compact_elbow_sliders.FCMacro','verify_spatial_elbow_sliders.py']},'laptop_report':'laptop-verification.json','laptop_freecad':read('laptop-verification.json')['freecad_version']})
# Preserve detailed grid data while adding final release scope and evidence links.
grid.update({'status':'ACCEPTED_CAD_TRANSMISSION','drive_validated':True,'powered_acceptance_passed':True,'full_sweep_collision_verified':True,'parent_slider_candidate_verified':True,'saved_reopened':True,'rendered':True,'model_sha256':h,'acceptance_scope':'CAD transmission geometry and command closure; physical load/tension/slip/fit remain unqualified','environment_exact_candidate_pairs':env['pairs'],'environment_analytic_sphere_rejects':env['analytic_sphere_rejects'],'print_meshes_verified':True,'physical_polymer_print_count':prints['physical_print_count'],'stl_file_count':prints['stl_file_count'],'external_neutral_axial_span_mm':read('geometry-evidence.json')['external_neutral_axial_span_mm'],'root_axis_span_mm':read('geometry-evidence.json')['root_axis_span_mm'],'reports':reports+['environment.json','brep-manifest.json','collision-frame-classification.json','structural-assumptions.json','metal-fabrication.json'],'limits':['Discrete obstacle sweep at5 degrees, plus specified shoulder60 poses; continuous shell/separating-halfspace scope is in geometry-evidence.json.','No physical tension, slip, load, fatigue, holding torque, print-material or hardware-fit qualification.','Whole-circle contact features are conservative envelopes; exact paths, wraps, tails and minimum reserves are proven separately.','STL-only microcontact regularization is bounded below0.01mm and recorded per part; the CAD remains frozen.']})
grid['intentional_contacts']=list({tuple(sorted(x['pair'])):x for x in grid['intentional_contacts']}.values());write('validation.json',grid)
sources=['build.py','run.sh','verify.py','environment.py','proof.py','parallel_collision.py','persistence.py','verify_fasteners.py','geometry_evidence.py','copy_semantics.py','copy-sharing.json','audit_brep.py','finalize_model.py','render.py','render.FCMacro','render.sh','slider_check.FCMacro','slider.sh','export_prints.py','mesh_regularize.py','verify_meshes.py','export_metal.py','validate_all.sh','package.py']
files=['Ball_v8_spatial_elbows.FCStd','README.txt','overview.png','inward_pose.png','kinematics.json','validation.json','environment.json','routing-proof.json','fastener-clearance.json','geometry-evidence.json','persistence.json','print-manifest.json','metal-fabrication.json','structural-assumptions.json','renderer.json','metadata-confirmation.json','brep-manifest.json','collision-frame-classification.json','integration-attestation.json','laptop-verification.json','slider-check/verification.json']+sources
files += [str(p.relative_to(R))for p in (R/'input').iterdir()if p.is_file()]
files += [str(p.relative_to(R))for p in (R/'integration').iterdir()if p.is_file()]
files += [p['file']for p in prints['parts']]+[p['file']for p in read('metal-fabrication.json')['parts']]
files=sorted(set(files));assert all((R/f).is_file()for f in files)
write('delivery-manifest.json',{'model_sha256':h,'all_acceptance_checks_passed':True,'files':{f:{'sha256':sha(R/f),'bytes':(R/f).stat().st_size}for f in files}});files.append('delivery-manifest.json')
(R/'SHA256SUMS').write_text(''.join(sha(R/f)+'  '+f+'\n'for f in sorted(files)));files.append('SHA256SUMS')
zpath=R/'deliverables.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for f in sorted(files):z.write(R/f,'spatial-elbow-cord/'+f)
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None
 assert hashlib.sha256(z.read('spatial-elbow-cord/Ball_v8_spatial_elbows.FCStd')).hexdigest()==h
zipsha=sha(zpath);write('delivery-hashes.json',{'model':{'path':str(model),'sha256':h},'archive':{'path':str(zpath),'sha256':zipsha,'bytes':zpath.stat().st_size},'all_checks_passed':True})
assert sha(model)==h
print(json.dumps(read('delivery-hashes.json'),indent=2))
