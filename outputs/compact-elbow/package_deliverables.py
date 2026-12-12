from pathlib import Path
import json,zipfile,hashlib
r=Path(__file__).resolve().parent
load=lambda n:json.loads((r/n).read_text())
f=load('validation_final.json');assert f['passed'],f['failures']
d=load('validation_drive.json');assert d['passed']
p=load('validation_persistence.json');assert p['passed']
m=load('metrics.json');m['new_structural_plastic_mm3']=m['new_plastic_mm3'];(r/'metrics.json').write_text(json.dumps(m,indent=2))
base=load('validation.partial.json')
v={'passed':True,'failures':[], 'metrics':m,'moving_grid':{'pitch_deg':[0,40,5],'relative_fold_deg':[-35,35,5],'sides':['R','L'],'baseline_complete_moving_pair_checks':13770,'final_changed_feature_pair_checks':f['keeper_pair_count'],'coverage':'Baseline full pairs for all original compact pieces, plus full final grid pairs involving every changed arm, screw, formed-wire keeper. Thus all final component pairs covered. Intentional cord/seat, keeper/pin and collar screw/thread contact excluded.'},'final_environment':f,'drive_vs_all_final_moving_features':d,'minimum_gaps':load('validation_minima.json'),'shoulder_fit':load('validation_mount.json'),'bores':load('validation_bores.json'),'persistence':p,'unchanged_source_shape_count':base['unchanged_shape_count'],'renderer':load('renderer.json'),'limits':base['limits']+['Shoulder output features co-rotate with the arms; their neutral interface check is invariant under shoulder rotation.','M3 radial collar screw and mating tapped thread are smooth envelopes; threads and clamping torque/slip unverified.','BatteryCase saved shape frozen as Part::Feature, retaining name, group and swing expression; original input retains editable Boolean history.','Other legacy source Python proxies remain unchanged. Modified arms explicitly have Proxy=None, with XML and reopen proof.'],'development_findings_resolved':['BatteryCase Boolean recomputed to different geometry; frozen original saved solid.','Inherited socket overlap106.5367mm3 fixed by collar; raised key interference0.51646mm3 fixed by small clearance pocket.','All-face offset failed (null), translated spline-cut attempts split or invalid; none were used in candidate. Simple cylindrical socket and rectangular key pocket used instead.','Earlier broad environment/distance loops interrupted after full moving batches; final optimized cached-bounding-box environment batch completed with strict exact checks for all intersecting boxes.']}
(r/'validation.json').write_text(json.dumps(v,indent=2))
text=f'''PASS: all final required sampled collision batches, valid single-solid pieces, through bores and persistence.
Axial span58.4 ->32.0mm; hinge centers46 ->32mm; cheeks28 ->22mm.
Printed material57285.17 ->{m['new_plastic_mm3']:.2f}mm3 ({m['plastic_reduction_percent']:.2f}% less).
Parts7 ->12 per side, including cords, retainers and collar screw; no fewer-parts claim.
Full moving pairs:13770 baseline +{f['keeper_pair_count']} final changed feature checks.
Drive/new components:{d['pairs']} checks. Environment:{f['environment_pair_count']} exact-candidate pairs plus{f['cached_bound_box_rejects']} cached bounding-box rejects.
Pitch0..40, fold-35..35, 5deg grid both sides. Shoulder-180..180 at5deg separately at neutral elbows.
Root body gap1.0mm; distal body0.7mm; noncontact cord/structure>=1.5mm; loops>=3mm apart.
Pin radial fits0.2mm; shoulder socket minimum0.1624mm. No continuous-envelope, strength, slip or print-support validation.
Renderer:isolated Xvfb Mesa llvmpipe, software rendering. Source SHA2566777a8b78168a46b8607df7c7a93536fdc1adfafe1f917a34458e1eb4b2d2bd3.
Read validation.json and README.txt for scope, exclusions, print orientation/supports and Boolean preservation detail.
'''
(r/'validation.txt').write_text(text)
files=['Ball_v8_compact_elbows.FCStd','README.txt','build_compact_elbow.py','compare_compact.py','verify_compact.py','verify_final.py','verify_drive.py','verify_minima.py','verify_bores.py','verify_mount_final.py','clear_legacy_proxies.py','finalize_compact.py','parallel_collision.py','render_compact.py','render.FCMacro','renderer_probe.py','make_montage.py','run_validation.sh','package_deliverables.py','metrics.json','validation.json','validation.txt','validation_final.json','validation_drive.json','validation_minima.json','validation_bores.json','validation_mount.json','validation_persistence.json','renderer.json','visible.json','shoulder_interface.brep','closeup.png','assembly.png','poses.png','verify.log','final_check.log','drive_check.log','minima.log','bore_check.log','mount_final.log','persistence.log']
with zipfile.ZipFile(r/'deliverables.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in files:assert (r/n).is_file(),n;z.write(r/n,n)
for n in ['Ball_v8_compact_elbows.FCStd','deliverables.zip']:
 p=r/n;print(n,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
