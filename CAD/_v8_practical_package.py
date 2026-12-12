"""Seal only complete hash-pinned V8 practical gates; no CAD work here."""
import ast,json,hashlib,shutil,zipfile,math,argparse
from pathlib import Path
R=Path(__file__).resolve().parent;P=R/'revision_practical_v8';sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest();load=lambda f:json.loads(Path(f).read_text())
ap=argparse.ArgumentParser();ap.add_argument('--check-only',action='store_true');args=ap.parse_args()
required=['evidence/mechanical/practical_probe.json','evidence/service/practical_service.json','evidence/winders/practical_winders.json','evidence/motion/practical_motion.json','evidence/frame_delta/frame_delta.json','evidence/wiring/layout_loading.json','evidence/wiring/loading_continuous_sweep.json','evidence/wiring/layout_wiring.json','evidence/support/practical_support_access.json','print_audit/topology.json','print_audit/layers.json','evidence/export/post_export_seam.json']
missing=[f for f in required if not(P/f).is_file()]
if missing:
 print(json.dumps({'ready':False,'missing_required_reports':missing},indent=2));raise SystemExit(1)
meta=load(P/'candidate/practical_build.json');native=P/'candidate/Ball_v8.FCStd';ns=sha(native);gs=sha(R/'generator/ballgen8_practical.py');bs=sha(R/'_v8_practical.py');assert(ns,gs,bs)==(meta['candidate_sha256'],meta['generator_sha256'],meta['builder_sha256']);assert meta['stage']=='exported'and not meta['errors']and meta['exported']==25 and all(meta['retained_geometry_equivalent'].values());assert meta['sequential_source_construction']['complete']and len(meta['sequential_source_construction']['all_original_cutters_in_order'])==23 and len(meta['source_keepout_residuals_mm3'])==23 and all(abs(v)<1e-7 for v in meta['source_keepout_residuals_mm3'].values())
reports={f:load(P/f)for f in required};mechanical=reports[required[0]];service=reports[required[1]];winders=reports[required[2]];motion=reports[required[3]];support=reports['evidence/support/practical_support_access.json'];top=reports['print_audit/topology.json'];layers=reports['print_audit/layers.json'];seam=reports['evidence/export/post_export_seam.json']
for f,q in reports.items():
 if f.startswith('print_audit/'):continue
 assert q['ready'],f
 pin=q.get('candidate_sha256',q.get('native_sha256'));assert pin==ns,(f,pin,ns)
 if 'generator_sha256'in q:assert q['generator_sha256']==gs,f
 if 'source_sha256'in q:assert q['source_sha256']==gs,f
assert len(mechanical['batches'])==11 and sum(q['pair_count']for q in mechanical['batches'].values())==6282
assert len(service['batches'])==6 and sum(q['pair_count']for q in service['batches'].values())==2930
assert len(winders['batches'])==4 and len(motion['batches'])==3
# The historic helper thresholds do not hide smaller true material contacts.
raw={'ready':True,'reports':{},'rows_above_0p001_mm3':[],'scope':'All accepted raw pair rows, with explicitly named positive capture batches and recorded original taper preload excluded. Values are measured volumes, never rounded to claim mathematical zero.'}
for f,q in reports.items():
 clear=[];captures=[];intentional=[]
 for name,batch in q.get('batches',{}).items():
  assert batch['passed']and not batch['hits'],(f,name)
  if 'pair_count'in batch:assert len(batch['rows'])==batch['pair_count']
  capture=batch.get('capture')or'capture'in name or'contacts_real_leaf'in name
  for row in batch['rows']:
   if capture:captures.append(row);continue
   if row.get('intentional'):intentional.append(row);continue
   assert math.isfinite(row['volume'])and row['volume']>=-1e-6
   clear.append(row)
   if row['volume']>.001:raw['rows_above_0p001_mm3'].append({'report':f,'batch':name,**row})
 if clear or captures:raw['reports'][f]={'report_sha256':sha(P/f),'clear_pair_count':len(clear),'capture_pair_count':len(captures),'max_positive_clear_pair_mm3':max([0.]+[v['volume']for v in clear]),'intentional_rows':intentional}
assert not raw['rows_above_0p001_mm3'],raw['rows_above_0p001_mm3']
assert all(abs(q['full_working_body_missing_mm3'])<1e-5 and abs(q['rounded_band_volume_error_mm3'])<.05 for q in winders['spools'])
assert winders['continuous_WS_enclosure']['required_range_deg']==[-90.,90.]and motion['continuous_WS_enclosure']['required_range_deg']==[-90.,90.]
parent=P/'evidence/parent';integrity=load(parent/'parent_integrity.json');assert integrity['ready'];g=next(q for q in load(parent/'motion_panel_report.json')if q['version']==8);balance=next(q for q in load(parent/'parent_balance_report.json')['models']if q['version']==8);preserve=load(parent/'parent_native_preservation.json');assert preserve['ready']and preserve['candidate_sha256']==ns;assert g['model_sha256']==ns and g['generator_sha256']==gs and g['colors_preserved']and g['motion_panel_visible'];assert balance['candidate_sha256']==ns and balance['extrema_difference_deg']<=.25;assert load(parent/'native_geometry_equivalence.json')['ready']
manifest=load(P/'candidate/print_checks/manifest.json');entries={q['part']:q for q in manifest['parts']};assert len(entries)==25 and manifest['model_sha256']==ns and manifest['generator_sha256']==gs and manifest['builder_sha256']==bs
assert top['passed']and layers['complete']and len(top['parts'])==len(layers['parts'])==25
changed={'PendulumFrame','BatteryCase','CapR','CapL','GArmPlateR'};oldreview=R/'revision_integral_v8/SUPPORT_ACCESS_REVIEW.json';oldparts={q['part']:q for q in load(oldreview)['parts']};parts=[]
for name,e in entries.items():
 mesh=P/'candidate/print_checks'/e['file'];assert Path(e['file']).name==e['file']and sha(mesh)==e['sha256'];tr=next(q for q in top['parts']if Path(q['file']).stem==name);lr=next(q for q in layers['parts']if Path(q['file']).stem==name);assert tr['passed']and tr['sha256']==lr['sha256']==e['sha256'];row={'part':name,'stl_sha256':e['sha256'],'floating_islands':len(lr['floating_islands']),'overhang_layers':len(lr['overhangs_beyond_45_degrees']),'support_required_or_slicer_review':bool(lr['floating_islands']or lr['overhangs_beyond_45_degrees'])}
 if name in changed:
  expected=len(lr['floating_islands'])+len(lr['overhangs_beyond_45_degrees']);actual=[q for q in support['rows']if q['part']==name];assert len(actual)==support['counts'][name]==expected and all(q['ready']and q['clear_routes']and all(z['native_common_mm3']<.001 for z in q['clear_routes'])for q in actual);row.update(access=e['supportnotes'],actual_cleanup_interfaces_reviewed=expected,cleanup_report='evidence/support/practical_support_access.json')
 else:
  prior=oldparts[name];assert prior['stl_sha256']==e['sha256'];row.update(access=prior['access'],inherited_exact_mesh_sha256=e['sha256'],inherited_review_sha256=sha(oldreview))
 parts.append(row)
assert seam['native_unchanged']and seam['native_sha256']==ns and seam['output_mesh_sha256']==entries['PendulumFrame']['sha256']and len(seam['protected_other_meshes_sha256'])==24
post=R/'_v8_practical_post_export.py';assert manifest['post_export_sha256']==sha(post)==seam['helper_sha256']
review={'ready':True,'complete':True,'version':8,'revision':'practical','model_sha256':ns,'generator_sha256':gs,'parts':parts,'unchanged_mesh_count':20,'changed_mesh_count':5,'changed_support_flags_reviewed':support['counts'],'layer_report_sha256':sha(P/'print_audit/layers.json'),'support_report_sha256':sha(P/'evidence/support/practical_support_access.json'),'inherited_review_sha256':sha(oldreview),'limitations':'Geometric external cleanup access before hardware; slicer breakaway, printing quality, physical strength and fatigue remain prototype checks.'}
summary={'ready':True,'version':8,'model_sha256':ns,'generator_sha256':gs,'builder_sha256':bs,'printed_stl_count':25,'reused_existing_shells':['ShellRightJ','ShellLeftJ'],'mechanical_pairs':6282,'service_pairs':2930,'winding_pairs':sum(q['pair_count']for q in winders['batches'].values()),'motion_pairs':sum(q['pair_count']for q in motion['batches'].values()),'nominal_lean_extrema_deg':[balance['negative_max']['lean_deg'],balance['positive_max']['lean_deg']],'nominal_lean_mismatch_deg':balance['extrema_difference_deg'],'stock_shafts_mm':23.5,'bearings_mm':[8,22,7.5],'moving_10Rp_coins':32,'fixed_ballast_coins':0,'pinion_retention':'User physically tested and accepts the unchanged stock-shaft press fit; no integral thrust forks, separate keys or grub screws.','wire_length':'User confirmed sufficient; actual checked preconnected loading and arch retained.','flex_geometry':meta['flex_geometry'],'limits':'CAD geometry and cleanup corridors do not certify printed release force, material strength, fatigue, motor torque or powered operation.'}
if args.check_only:print(json.dumps({'ready':True,'summary':summary,'raw_contacts':raw},indent=2));raise SystemExit(0)
(P/'SUPPORT_ACCESS_REVIEW.json').write_text(json.dumps(review,indent=2)+'\n');(P/'RAW_CONTACT_SUMMARY.json').write_text(json.dumps(raw,indent=2)+'\n')
scope={'ready':True,'accepted_reports':required,'parent_independent':'evidence/parent','mechanical_completion':'Completed11batches6282pairs plus exact same-native transformed-spool coverage, explicitly hash-linked in mechanical report.','unchanged_clearance_transfer':'Prior zero-clearance checks transfer only through native geometry-equivalence and actual material subset certificates. New/changed material has complete continuous enclosure gates.','diagnostic_history':'Initial mesh seam/open-edge report and failed or incomplete envelope attempts remain history and do not establish readiness. Exact-empty OCC subtraction was replaced by independently measured exact common-volume containment. Full360degree connector contacts at135degrees are outside required90degree travel, independently proven.','limits':summary['limits']};(P/'EVIDENCE_SCOPE.json').write_text(json.dumps(scope,indent=2)+'\n')
kit=P/'print_kit';kit.mkdir(exist_ok=True)
for f in kit.iterdir():assert f.is_file();f.unlink()
for e in manifest['parts']:shutil.copy2(P/'candidate/print_checks'/e['file'],kit/e['file'])
(kit/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(kit/'VALIDATION_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
for src,dst in[(P/'ASSEMBLY.md','ASSEMBLY.md'),(P/'SUPPORT_ACCESS_REVIEW.json','SUPPORT_ACCESS_REVIEW.json'),(P/'RAW_CONTACT_SUMMARY.json','RAW_CONTACT_SUMMARY.json'),(P/'print_audit/topology.json','topology.json'),(P/'print_audit/layers.json','layers.json')]:shutil.copy2(src,kit/dst)
sources=P/'sources';sources.mkdir(exist_ok=True)
for f in [R/'generator/ballgen8_practical.py',*R.glob('_v8_practical*.py')]:shutil.copy2(f,sources/(f.stem+'_'+sha(f)+f.suffix))
archive=P/'print_kit.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for f in sorted(kit.iterdir()):z.write(f,f.name)
with zipfile.ZipFile(archive)as z:assert z.testzip()is None and set(z.namelist())=={f.name for f in kit.iterdir()}and all(z.read(f.name)==f.read_bytes()for f in kit.iterdir())
packet={'ready':True,'status':'sealed_ready_for_parent_promotion','version':8,'revision':'practical','candidate':'candidate/Ball_v8.FCStd','candidate_sha256':ns,'generator':'../generator/ballgen8_practical.py','generator_sha256':gs,'builder':'../_v8_practical.py','builder_sha256':bs,'post_export_entry':'_v8_practical_post_export.py','post_export_sha256':sha(post),'collision_checker_sha256':sha(R/'tools/parallel_collision.py'),'kit':'print_kit','archive':'print_kit.zip','archive_sha256':sha(archive),'assembly_guide':'ASSEMBLY.md','support_access_review':'SUPPORT_ACCESS_REVIEW.json','printed_stl_count':25,'reused_shells':['ShellRightJ','ShellLeftJ'],'moving_10Rp_coins':32,'fixed_ballast_coins':0,'battery_x_mm':meta['battery_x_mm'],'nominal_lean_extrema_deg':summary['nominal_lean_extrema_deg'],'nominal_lean_mismatch_deg':summary['nominal_lean_mismatch_deg'],'validated_swing_range_deg':[-90,90],'gates':{k:True for k in['frozen_native_source_builder','all_pinion_bores_teeth_shafts_and_stock_interfaces_preserved','all_integral_pinion_forks_removed_and_loose_sun_loop_absent','actual_rooted_long_sun_and_cap_release_entry_capture','actual_stock_motor_entries_and_service','all23_original_keepouts_and_bounded_Frame_preservation','complete_smooth_spools_wraps_rounded_bands_layin_and_full_WS','affected_continuous_drive_and_shell_motion','actual_preconnected_pack_loading_and_wire_routing','25exact_mesh_topologies_and_layers','all_changed_support_flags_accessible','fresh82proxy_GUI_colors_motion_and_independent_balance','25STL_flatZIP_guide_support_manifest_exact_bytes']},'limitations':[summary['limits']]}
files=[P/'candidate/practical_build.json',P/'candidate/print_checks/manifest.json',P/'ASSEMBLY.md',P/'SUPPORT_ACCESS_REVIEW.json',P/'RAW_CONTACT_SUMMARY.json',P/'EVIDENCE_SCOPE.json',kit/'manifest.json',kit/'VALIDATION_SUMMARY.json']+[f for folder in(P/'evidence',P/'print_audit',sources)for f in folder.rglob('*')if f.is_file()and f.suffix in('.json','.log','.py','.FCMacro','.png','.brep')];packet['evidence']={str(f.relative_to(P)):sha(f)for f in sorted(set(files))};(P/'release.json').write_text(json.dumps(packet,indent=2)+'\n');state=load(P/'WORK_STATE.json');state.update(status='sealed_ready_for_parent',candidate_ready=True,canonical_untouched=True,remaining=[]);state.pop('execution_blocker',None);(P/'WORK_STATE.json').write_text(json.dumps(state,indent=2)+'\n');print('V8_PRACTICAL_SEALED',ns,packet['archive_sha256'],'evidence',len(packet['evidence']))
