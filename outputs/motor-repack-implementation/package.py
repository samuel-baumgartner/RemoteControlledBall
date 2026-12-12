"""Package unaccepted implementation evidence. Never writes an input or canonical CAD."""
import hashlib,json,zipfile,socket,platform
from pathlib import Path
R=Path(__file__).resolve().parent
P=R.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected='2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b'
assert sha(P)==expected
prior=[R.parent/'motor-clip-mounts/README.md',R.parent/'motor-layout-feasibility/README.md',R.parent/'elbow-motor-overlap-audit/README.md',R.parent/'elbow-motor-overlap-audit/audit.json']
proof={'accepted_input_sha256':sha(P),'matches_required_exact_hash':True,'input_written':False,'prior_outputs_written':False,'canonical_laptop_accessed':False,'integrated_modified_assembly_exists':False,'scope':'Input integrity only. No final integrated assembly geometry/frame-preservation claim is possible. All prototype artifacts are separate scratch files.','read_only_reference_hashes':{str(p.relative_to(R.parents[1])):sha(p) for p in prior}}
(R/'protected-geometry.json').write_text(json.dumps(proof,indent=2)+'\n')
local=json.loads((R/'carrier-test.json').read_text());doc=json.loads((R/'prototype-document.json').read_text());main=json.loads((R/'main-screen.json').read_text());pack=json.loads((R/'broadphase-best.json').read_text())
validation={'accepted':False,'complete':False,'installable':False,'status':'INCOMPLETE_IMPLEMENTATION_DO_NOT_INSTALL','local_carrier_checks_passed':local['passed'],'local_document_save_reopen_idempotence_passed':doc['passed_local_document_checks'],'complete_main_pair_screen':{'pairs':len(main['pairs']),'passing_rigid_trial_poses':main['valid'],'gear_phase_correction_tested':False},'coordinated_broadphase':{'tested_pose_count':4224,'randomized_combinations':4096,'best_subset_motor_count':len(pack['selected']),'complete_eight':False,'transmissions_connected':False},'all_candidate_10388_pair_batch':'INTERRUPTED_INCOMPLETE_FAIL_CLOSED','final_physical_pairs':'NOT_RUN_NO_FINAL_ASSEMBLY','operating_combined_environment_joint_sweeps':'NOT_RUN_NO_FINAL_ASSEMBLY','installed_motor_belt_mount_motion_sweeps':'NOT_RUN_NO_FINAL_ASSEMBLY','all_eight_assembly_reverse_service':'NOT_DESIGNED','installed_release_tool_corridors':'NOT_RUN','stock_belt_hubs_bearings_tensioning_ratios':'NOT_DESIGNED','combined_slider_expressions':'NOT_VALIDATED','printable_frame_roots_and_support_access':'NOT_VALIDATED','physical_fit_force_fatigue_qualification':False,'pitch_shaft_projection_beyond_stationary_boss_mm':0.2,'additional_electronics_scope_requested':False}
(R/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')
files=sorted(p for p in R.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name not in {'manifest.json','partial-handoff.zip'} and not p.name.endswith('.FCStd1'))
manifest={'status':'UNACCEPTED_PARTIAL_HANDOFF','host':socket.gethostname(),'packaging_python':platform.python_version(),'source_sha256':expected,'artifacts':{str(p.relative_to(R)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in files}}
(R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(R/'partial-handoff.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in files+[R/'manifest.json']:z.write(p,str(p.relative_to(R)))
print(json.dumps({'accepted':False,'zip':str(R/'partial-handoff.zip'),'sha256':sha(R/'partial-handoff.zip'),'source_verified':sha(P)==expected,'files':len(files)+1},indent=2))
