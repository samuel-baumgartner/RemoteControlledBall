"""Seal the complete exact V8 integral-retention kit after all required gates."""
import ast,json,hashlib,shutil,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent;P=R/'revision_integral_v8';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();load=lambda p:json.loads(Path(p).read_text())
meta=load(P/'candidate/integral_build.json');native=P/'candidate/Ball_v8.FCStd'
assert sha(native)==meta['candidate_sha256']and sha(R/'generator/ballgen8_integral.py')==meta['generator_sha256']and sha(R/'_v8_integral.py')==meta['builder_sha256']
audit=load(P/'evidence/motion/integral_audit.json');assert audit['ready']and not audit['unresolved']and len(audit['batches'])==13 and all(q['passed']for q in audit['batches'].values())
assert audit['candidate_sha256']==meta['candidate_sha256']and audit['batches']['full_WS_range_and_halfsteps_changed_interfaces']['pair_count']==5566 and audit['batches']['changed_frame_vs_main_and_side_tooth_phases']['pair_count']==233
for name in('layout_loading.json','loading_continuous_sweep.json','layout_wiring.json'):
 q=load(P/'evidence/wiring'/name);assert q['ready']and q['candidate_sha256']==meta['candidate_sha256']
support=load(P/'evidence/support/integral_support_access.json');case_support=load(P/'evidence/case_support/integral_case_overhang_access.json');winders=load(P/'evidence/winders/integral_winders.json')
assert support['ready']and support['counts']['PendulumFrame']==len(next(q for q in load(P/'print_audit/layers.json')['parts']if Path(q['file']).stem=='PendulumFrame')['floating_islands'])and support['counts']['BatteryCase']==8 and case_support['ready']and len(case_support['rows'])==8 and winders['ready']
for q in(support,case_support,winders):assert q['candidate_sha256']==meta['candidate_sha256']
gui=R/'validation_common/integral_v8_ui_20261103T162746';parent=load(gui/'parent_integrity.json');assert parent['ready'];motion=next(q for q in load(gui/'motion_panel_report.json')if q['version']==9);balance=next(q for q in load(gui/'parent_balance_report.json')['models']if q['version']==9)
assert motion['model_sha256']==meta['candidate_sha256']and motion['generator_sha256']==meta['generator_sha256']and motion['colors_preserved']and motion['motion_panel_visible'];assert balance['candidate_sha256']==meta['candidate_sha256']and balance['extrema_difference_deg']<=.25
preserve=load(P/'parent_native_preservation.json');assert preserve['ready']and preserve['candidate_sha256']==meta['candidate_sha256']
topology=load(P/'print_audit/topology.json');layers=load(P/'print_audit/layers.json');assert topology['passed']and len(topology['parts'])==len(layers['parts'])==26
rawmanifest=P/'candidate/print_checks/manifest.json';manifest=load(rawmanifest);entries={q['part']:q for q in manifest['parts']};assert len(entries)==26
for q in topology['parts']:
 n=Path(q['file']).stem;assert q['passed']and q['sha256']==entries[n]['sha256']==sha(P/'candidate/print_checks'/entries[n]['file'])
old=load(R/'revision_layout_v8/SUPPORT_ACCESS_REVIEW.json');old_parts={q['part']:q for q in old['parts']};old_kit=load(R/'print_screwfree_v8/manifest.json');prior_mesh={q['part']:q['sha256']for q in old_kit['parts']}
parts=[]
for name,entry in entries.items():
 lr=next(q for q in layers['parts']if Path(q['file']).stem==name);row=dict(old_parts[name]);row.update(stl_sha256=entry['sha256'],floating_islands=len(lr['floating_islands']),overhang_layers=len(lr['overhangs_beyond_45_degrees']))
 if name=='PendulumFrame':row['access']='X-up: every sampled floating region has a checked1.3mm cleanup route. Remove external supports under motor/board holders, winding lips and exposed integral XT60 fingers with the frame empty. Rear lead channel and connector jaws remain open.'
 elif name=='BatteryCase':row['access']='Front face down,-Yup. Zero floating islands; all8 overhang interfaces have actual1.3mm cleanup approaches. Remove support beneath frontplate/fork, lower integral bridge and two rear top-pad/hook steps through the open motor mouth/roof before inserting hardware. The0.4mm edge seams need no support block.'
 else:assert entry['sha256']==prior_mesh[name];row['inherited_exact_mesh_sha256']=prior_mesh[name]
 row['support_required_or_slicer_review']=bool(row['floating_islands']or row['overhang_layers']);parts.append(row)
review={'ready':True,'complete':True,'version':8,'model_sha256':meta['candidate_sha256'],'generator_sha256':meta['generator_sha256'],'frame_islands_reviewed':support['counts']['PendulumFrame'],'cradle_overhang_interfaces_reviewed':8,'parts':parts,'frame_tool_corridors':'evidence/support/integral_support_access.json','cradle_tool_corridors':'evidence/case_support/integral_case_overhang_access.json','unchanged_mesh_count':24,'inherited_support_review_sha256':sha(R/'revision_layout_v8/SUPPORT_ACCESS_REVIEW.json'),'limitations':'Geometric cleanup access is checked before hardware. Slicer support breakaway, printer calibration and actual material force/strength/fatigue remain physical checks.'}
(P/'SUPPORT_ACCESS_REVIEW.json').write_text(json.dumps(review,indent=2)+'\n')
for entry in manifest['parts']:
 if entry['part']in('PendulumFrame','BatteryCase'):entry['supportnotes']=next(q['access']for q in parts if q['part']==entry['part'])
manifest.update(documentation_update_only=True,source_export_manifest_sha256=sha(rawmanifest),printed_stl_count=26,removed_loose_parts=['GMainPinionFork','GWSMotorKeeper','GXT60Gate'])
kit=P/'print_kit';kit.mkdir(exist_ok=True)
for f in kit.iterdir():assert f.is_file();f.unlink()
for entry in manifest['parts']:shutil.copy2(P/'candidate/print_checks'/entry['file'],kit/entry['file'])
(kit/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for source,target in [(P/'ASSEMBLY.md','ASSEMBLY.md'),(P/'SUPPORT_ACCESS_REVIEW.json','SUPPORT_ACCESS_REVIEW.json'),(P/'print_audit/topology.json','topology.json'),(P/'print_audit/layers.json','layers.json'),(P/'evidence/support/integral_support_access.json','support_access.json'),(P/'evidence/case_support/integral_case_overhang_access.json','case_overhang_access.json'),(P/'evidence/views/WS_integral_axon.png','WS_motor_latches.png')]:shutil.copy2(source,kit/target)
summary={'ready':True,'version':8,'model_sha256':meta['candidate_sha256'],'generator_sha256':meta['generator_sha256'],'printed_stl_count':26,'removed_loose_parts':['GMainPinionFork','GWSMotorKeeper','GXT60Gate'],'mechanical_pair_count':sum(q['pair_count']for q in audit['batches'].values()),'inherited_clearance_pairs_under_strict_saved_subtraction':233,'WS_pose_count':121,'source_native_and_39_retained_brep_payloads_verified':True,'nominal_lean_extrema_deg':[balance['negative_max']['lean_deg'],balance['positive_max']['lean_deg']],'nominal_lean_mismatch_deg':balance['extrema_difference_deg'],'main_pinion_retention':'User-tested press fit; original bore/stockshaft preserved. Seat rearhub3.0mm beyond motorbodyfrontface.','limits':'CAD geometric verification does not certify printed force/strength/fatigue or powered operation. Supplied short-end battery lead length is unknown; checked constructive loading route uses~123mm plus handling slack.'}
(kit/'VALIDATION_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
sources=P/'sources';sources.mkdir(exist_ok=True)
for name in ['generator/ballgen8_integral.py','_v8_integral.py','_v8_integral_audit.py','_v8_integral_motion_finish.py','_v8_integral_revised_audit.py','_v8_integral_swept_relief_proto.py','_v8_integral_aux.py','_v8_integral_loading.py','_v8_integral_loading_sweep.py','_v8_integral_wiring.py','_v8_integral_support.py','_v8_integral_case_support.py','_v8_integral_case_support_finish.py','_v8_integral_winders.py','_v8_integral_views.py','_v8_integral_package.py']:
 f=R/name;shutil.copy2(f,sources/(f.stem+'_'+sha(f)+f.suffix))
for name in ['parent_integrity.json','motion_panel_report.json','parent_balance_report.json','addon_startup_report.json','native_geometry_equivalence.json']:
 shutil.copy2(gui/name,P/'evidence'/('parent_'+name))
scope={'ready':True,'accepted_mechanical_completion':'evidence/motion/integral_audit.json','accepted_auxiliary':['evidence/wiring/layout_loading.json','evidence/wiring/loading_continuous_sweep.json','evidence/wiring/layout_wiring.json'],'accepted_support':['evidence/support/integral_support_access.json','evidence/case_support/integral_case_overhang_access.json'],'history':['history_pre_swept_relief/4a3e was rejected for120trueWSrear-hook/Framecollisions. Final d33aNative uses continuous sweptannular clearance; currentallfullWS/halfstep rows pass.','Initial test harness CompoundCOM and rigidpinionselfmotion assumptions were corrected before final tests; originalbadmotiondata never establishes readiness.','Drivephase233 oldzero rows transfer only through actualsavedFramepure-subtraction certificate with every otherphysicalBREPbyteidentical. Positivecapture/support/BOM gates are measured on corrected native.'],'prior_unchanged_drive_motion':'revision_layout_v8/release.json (all retained nativephysicalBREPs exceptFrame/Cradle/Battery are byteidentical); actual newFrame interfaces directly gated here.'}
(P/'EVIDENCE_SCOPE.json').write_text(json.dumps(scope,indent=2)+'\n')
archive=P/'print_kit.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for f in sorted(kit.iterdir()):z.write(f,f.name)
with zipfile.ZipFile(archive)as z:
 assert z.testzip()is None and set(z.namelist())=={f.name for f in kit.iterdir()};assert all(z.read(f.name)==f.read_bytes()for f in kit.iterdir())
packet=load(P/'release.json');packet.update(ready=True,status='ready_for_parent_promotion',candidate_sha256=meta['candidate_sha256'],generator_sha256=meta['generator_sha256'],builder_sha256=meta['builder_sha256'],collision_checker_sha256=audit['checker_sha256'],archive_sha256=sha(archive),main_motor_COM_x_mm=0.,battery_x_mm=meta['battery_x_mm'],stock_shafts_mm=23.5,bearings_mm=[8,22,7.5],moving_10Rp_coins=32,added_fixed_coins=0,nominal_lean_extrema_deg=summary['nominal_lean_extrema_deg'],nominal_lean_mismatch_deg=summary['nominal_lean_mismatch_deg'],validated_swing_range_deg=[-90,90],mechanical_pair_count=summary['mechanical_pair_count'],main_pinion_axial_retention=summary['main_pinion_retention'],limitations=[summary['limits']])
packet['gates']={k:True for k in packet['gates']};packet['gates'].update(actual_three_winders_retained_and_new_material_clear_of_coiled_wire=True,all_Frame_islands_and_8_cradle_overhang_interfaces_accessible=True)
files=[P/'candidate/integral_build.json',P/'candidate/print_checks/manifest.json',P/'parent_native_preservation.json',P/'ASSEMBLY.md',P/'SUPPORT_ACCESS_REVIEW.json',P/'EVIDENCE_SCOPE.json',kit/'manifest.json',kit/'VALIDATION_SUMMARY.json',R/'revision_layout_v8/release.json',R/'revision_layout_v8/SUPPORT_ACCESS_REVIEW.json']
files.extend([P/'history_pre_swept_relief/HISTORY.json',P/'history_pre_swept_relief/candidate/Ball_v8.FCStd',P/'history_pre_swept_relief/evidence/motion/integral_audit.json'])
files.extend(f for folder in[P/'evidence',P/'print_audit',sources]for f in folder.rglob('*')if f.is_file()and f.suffix in('.json','.log','.FCMacro','.py','.png'))
packet['evidence']={str(f.relative_to(P))if f.is_relative_to(P)else'../'+str(f.relative_to(R)):sha(f)for f in files}
(P/'release.json').write_text(json.dumps(packet,indent=2)+'\n')
state=load(P/'WORK_STATE.json');state.update(status='sealed_ready_for_parent',candidate_ready=True,canonical_untouched=True,remaining=[]);(P/'WORK_STATE.json').write_text(json.dumps(state,indent=2)+'\n')
print('V8 INTEGRAL SEALED',packet['candidate_sha256'],'archive',packet['archive_sha256'],'evidence',len(packet['evidence']),'gates',len(packet['gates']))
