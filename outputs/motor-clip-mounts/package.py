from pathlib import Path
import json,hashlib,zipfile,datetime
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
model=R/'Ball_v8_spatial_elbows_connected.FCStd'
source=R.parent/'cnc-shield-spacing/Ball_v8_spatial_elbows_connected.FCStd'
compact=R.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd'
assert sha(source)=='54c6eec01c210cba824bfaed16b64d21c25bb55a2c025c98b276513f9278cdb7'
assert sha(compact)=='2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b'
validation=json.loads((R/'validation.json').read_text());assert validation['passed'] and not validation['preservation_errors']
block=json.loads((R/'compact-input-blockers.json').read_text())
assert any(x['pair']==['GElbowR.Solids[5]','MainGear'] and x['mm3']>6500 for x in block['collisions'])
# Explicitly demote an exploratory old sweep implementation; never present its pass as qualification.
p=R/'subassembly-paths.json';d=json.loads(p.read_text());d['exploratory_no_collisions_found']=not d['collisions'];d['passed']=False;d['continuous_proof_accepted']=False;p.write_text(json.dumps(d,indent=2))
rows=[]
for n in ['MainMotor','WSMotor','SideMotorR','SideMotorL']:
 rows.append({'motor':n,'seated_named_motor_check_passed':True,'finite_12_signed_probes_blocked':True,'full_assembly_retention_release_accepted':False,'results':['validation.json','final-dof.json','service.json']})
for n in ['GElbowR','GElbowL']:
 for i,role in [(0,'pitch'),(5,'hand')]:
  rows.append({'motor':f'{n}.Solids[{i}]','role':role,'full_assembly_retention_release_accepted':False,'reason':'Preexisting seated hardware collisions; no qualified clip mount or service path implemented','results':['compound-motor-inventory.json','compound-motor-retention.json','all-motor-seated.json','attested-input-blockers.json','compact-input-blockers.json']})
report={'accepted':False,'canonical_install_allowed':False,'status':'BLOCKED_PRESERVED_HARDWARE_OVERLAP','physical_motor_count':8,'per_motor':rows,'blocker':{'pair':['GElbowR.Solids[5]','MainGear'],'intersection_mm3':6576.599206766931,'verified_in':['attested shield input','exact accepted compact input'],'conflicting_requirements':'Motor body/pose and gear/drive interfaces must both remain exact; mount-only edits cannot remove their physical intersection'},'partial_model_sha256':sha(model),'input_sha256':sha(source),'compact_target_sha256':sha(compact),'compact_delta_applied':False,'actual_existing_shapes_changed':['PendulumFrame','GArmLidR','GArmLidL'],'GElbow_GArm_GArmLink_Cord_unchanged':True,'shield_shapes_placements_clips_unchanged':True,'pending_acceptance':['all eight motor locating seats, positive capture and all 6 rigid-body freedoms','measured backlash/coupled escape','continuous insertion and reverse removal with complete noncircular pre-removal order','connected WS release deformation and finger/tool reach','lead/connector/harness dimensions and envelopes','continuous operating motion','print orientation/support-access qualification','physical printed fit/load/release force/fatigue']}
(R/'report.json').write_text(json.dumps(report,indent=2))
# Remove only our stale run snapshots/backups. No shared input is removed.
for name in ['MainMotor-frame.brep','WSMotor-frame.brep','SideMotorR-frame.brep','SideMotorL-frame.brep']:
 p=R/name
 if p.exists():p.unlink()
for p in R.glob('*.FCBak'):p.unlink()
paths=sorted(p for p in R.iterdir() if p.is_file() and p.name not in ['delivery.zip','manifest.json'])
manifest={'accepted':False,'output_sha256':sha(model),'input_sha256':sha(source),'compact_target_sha256':sha(compact),'artifacts':{p.name:sha(p) for p in paths}}
(R/'manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(R/'delivery.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in paths+[R/'manifest.json']:z.write(p,p.name)
with zipfile.ZipFile(R/'delivery.zip') as z:assert z.testzip() is None
print(json.dumps({'accepted':False,'model_sha256':sha(model),'zip_sha256':sha(R/'delivery.zip'),'zip_bytes':(R/'delivery.zip').stat().st_size},indent=2))
