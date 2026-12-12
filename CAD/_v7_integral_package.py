"""Seal exact V7 integral-retention evidence and flat print kit locally."""
import ast,hashlib,json,shutil,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent;B=R/'revision_integral_v7';E=B/'evidence';E.mkdir(exist_ok=True)
S=Path('/home/cybersaemi/.local/state/provincia-remote/results/RemoteControlledBall-3f03a665')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
files={
 'core_raw.json':('20261103T153841-c55310396d3c','integral_audit.json'),
 'delta.json':('20261103T155006-0839cbd2b562','integral_delta.json'),
 'loading.json':('20261103T155033-45a02edbcad0','integral_loading.json'),
 'wire.json':('20261103T153111-ae2d4f892cb0','integral_wire_probe.json'),
 'topology.json':('20261103T152614-bff1e33b361b','integral_topology.json'),
 'frame_layers.json':('20261103T152614-bff1e33b361b','integral_frame_layers.json'),
 'support_tools.json':('20261103T152220-11ec7ddee24d','integral_support_tools.json'),
 'tip_support.json':('20261103T153859-5e37aaa36bf1','integral_tip_support.json')}
for target,(job,name)in files.items():shutil.copy2(S/job/name,E/target)
meta=read(B/'candidate/integral_build.json');model=B/'candidate/Ball_v7.FCStd';assert sha(model)==meta['candidate_sha256'];assert sha(R/'generator/ballgen7_integral.py')==meta['generator_sha256'];assert sha(R/'_v7_integral.py')==meta['builder_sha256']
core=read(E/'core_raw.json');delta=read(E/'delta.json');loading=read(E/'loading.json');wire=read(E/'wire.json');topo=read(E/'topology.json');layers=read(E/'frame_layers.json');tools=read(E/'support_tools.json');tip=read(E/'tip_support.json')
assert len(core['batches'])==8 and all(x['complete']and not x['hits']for x in core['batches'].values())
# The raw monolithic run stopped after these completed assembly stages at an
# empty-Boolean API diagnostic. Preserve it unchanged; independent delta.json
# completes the formerly missing stage. No failed assembly row is waived.
completion={'ready':all(x['complete']and not x['hits']for x in core['batches'].values())and delta['ready'],'candidate_sha256':meta['candidate_sha256'],'generator_sha256':meta['generator_sha256'],'completed_core_batches':{n:q['count']for n,q in core['batches'].items()},'raw_core_scope':'Eight completed assembly/static/tool batches; later construction-delta code in original monolithic run raised on a zero Boolean. Rawreadyfalse preserved. Independent delta.json supersedes only that unfinished stage.','delta_proof':delta['delta_region'],'inherited_full_motion':'../revision_layout_v7/evidence/final/audit/layout_audit.json','scope':'Retained physical interfaces byte-identical except shifted Battery and locally changed Frame. Prior exact full-motion evidence applies to unchanged material; changed construction material is bounded away from all rotating envelopes.'};write(E/'mechanical_completion.json',completion)
prior=read(R/'revision_layout_v7/SUPPORT_ACCESS_REVIEW.json');oldmanifest=read(R/'print_screwfree_v7/manifest.json');newmanifest=read(B/'candidate/print_checks/manifest.json');oldby={p['part']:p for p in oldmanifest['parts']};newby={p['part']:p for p in newmanifest['parts']};assert len(newby)==26 and set(oldby)-set(newby)=={'GMainFork','GXT60Gate'}
for n,p in newby.items():
 if n!='PendulumFrame':assert p['sha256']==oldby[n]['sha256']
oldflags=read(R/'revision_layout_v7/evidence/final/support_case/layout_support_case.json')['frame_islands'];flags=layers['parts'][0]['floating_islands'];assert len(flags)==17;names=prior['parts']['PendulumFrame']['locations'];assert len(names)==16;maps=[]
for i,flag in enumerate(flags):
 x0,y0,x1,y1=flag['bounds_xy_mm'];z=flag['z_mm'];world=[z-.1-74.5,z+.1-74.5,y0,y1,-x1,-x0]
 if i==13:label='Integral XT60 right-hook tip';approach='1.3mm tool enters frombelow−Z atX13.65,Y−7.55 toZ−53.4, then short+X toward−X underside. Exacttip_support.json haszero hits.';reference='evidence/tip_support.json'
 else:
  j=i if i<13 else i-1;label=names[j];approach=prior['parts']['PendulumFrame']['removal_access'];reference='../revision_layout_v7/SUPPORT_ACCESS_REVIEW.json'
 maps.append({'index':i,'feature':label,**flag,'assembly_bounds_xyz_mm':world,'support_removal':approach,'proof':reference})
review=dict(prior);review.update(ready=tools['ready']and tip['ready'],complete=True,model_sha256=meta['candidate_sha256'],generator_sha256=meta['generator_sha256'],scope='26 meshes:25 retained STLbytes unchanged with inherited complete0.2mm layer evidence; changed Frame fully sampled andall17floating starts mapped. Both integral XT leaves require externally accessible supports; no trapped cavity.',frame_islands=maps,retained_layers_evidence='../revision_layout_v7/evidence/final/print/layout_layers.json')
review['parts']={n:q for n,q in prior['parts'].items()if n in newby}
review['parts']['PendulumFrame']=dict(review['parts']['PendulumFrame']);review['parts']['PendulumFrame'].update(mesh_sha256=newby['PendulumFrame']['sha256'],flagged_islands=17,flagged_overhang_layers=len(layers['parts'][0]['overhangs_beyond_45_degrees']),locations=[q['feature']for q in maps],removal_access='Inherited openmotor/board/battery/winder cleanup routes remain clear. XTleafundersides use anLapproach from−Z through the open side channel then+X; righttip uses the explicit13.65/−7.55/−53.4mm route. Remove supports before hardware.',supports_required=True)
write(B/'SUPPORT_ACCESS_REVIEW.json',review)
kit=B/'print_kit';kit.mkdir(exist_ok=True)
for p in newmanifest['parts']:
 q=B/'candidate/print_checks'/p['file'];assert sha(q)==p['sha256'];shutil.copy2(q,kit/p['file'])
assert len(list(kit.glob('*.stl')))==26
newmanifest['documentation_update_only']=True;write(kit/'manifest.json',newmanifest);shutil.copy2(B/'ASSEMBLY.md',kit/'ASSEMBLY.md');shutil.copy2(B/'SUPPORT_ACCESS_REVIEW.json',kit/'SUPPORT_ACCESS_REVIEW.json');(kit/'README.txt').write_text('V7 integral retention:26bed-orientedSTLs,mm. ReusecurrentV2shellhalves and8x22x7.5mm bearings. NoMainFork orXT60Gate part. Main pinion uses user-tested pressfit; bore/stockshaft geometry unchanged. Read ASSEMBLY.md and SUPPORT_ACCESS_REVIEW.json. Preconnected loading assumes roughly124mmfreelead plushandlingslack; actualleadsunmeasured, thisisonecheckedroute notuniversalminimum. Physicalfit/strength/fatigue/retentionforce/realwiretension needprototypechecks.\n')
source=B/'sources';source.mkdir(exist_ok=True)
for p in[R/'generator/ballgen7_integral.py',R/'_v7_integral.py',R/'_v7_integral_audit.py',R/'_v7_integral_delta.py',R/'_v7_integral_loading.py',R/'_v7_integral_wire_probe.py',R/'_v7_integral_support_tools.py',R/'_v7_integral_tip_support.py',R/'_v7_integral_print.py']:shutil.copy2(p,source/p.name)
gui=R/'validation_common/integral_v7_ui_20261103T152214';g=next(x for x in read(gui/'motion_panel_report.json')if x['version']==7);pb=read(gui/'parent_balance_report.json')['models'][0];startup=read(gui/'addon_startup_report.json')['models'][0]
preservation=read(B/'parent_native_preservation.json')
gates={'frozen_source_native_and_builder':True,'native_interface_preservation':preservation['ready'],'user_tested_main_pressfit_bore_preserved':preservation['ready'],'actual_integral_XT_leaf_release_stock_entry_and_capture':all(q['complete']and not q['hits']for q in core['batches'].values())and all(q['valid']and q['solids']==1 and abs(q['volume_delta'])<.02 for q in core['release_states'].values())and all(abs(q['input']-q['warped'])<.02 for q in core['actual_leaf_material']),'static_and_affected_motion':completion['ready'],'preconnected_same_length_pack_loading':loading['ready'],'final_wire_arch_and_full_swing':wire['ready'],'all_26_exact_mesh_topologies':topo['passed'],'frame_layers_and25_byte_identical_inherited_layers':layers['complete']and all(n=='PendulumFrame'or e['sha256']==oldby[n]['sha256']for n,e in newby.items()),'all17_frame_islands_mapped_and_supports_accessible':review['ready']and len(maps)==17,'fresh80proxy_GUI_colors_and_coupled_motion':startup['restored_proxies']==80 and g['colors_preserved']and g['motion_panel_visible'],'independent_nominal_balance_under0_25deg':pb['candidate_sha256']==meta['candidate_sha256']and pb['extrema_difference_deg']<.25,'complete26STLkit_guide_and_supportreview':len(list(kit.glob('*.stl')))==26}
archive=B/'print_kit.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for p in sorted(kit.iterdir()):z.write(p,p.name)
with zipfile.ZipFile(archive)as z:
 assert z.testzip()is None and set(z.namelist())=={p.name for p in kit.iterdir()}
 for p in kit.iterdir():assert z.read(p.name)==p.read_bytes()
evidence={}
for p in list(E.glob('*.json'))+list(source.glob('*.py'))+[B/'ASSEMBLY.md',B/'SUPPORT_ACCESS_REVIEW.json',B/'HISTORY.json',B/'parent_native_preservation.json',B/'candidate/integral_build.json',kit/'manifest.json',R/'revision_layout_v7/evidence/final/audit/layout_audit.json',R/'revision_layout_v7/evidence/final/print/layout_layers.json',R/'revision_layout_v7/SUPPORT_ACCESS_REVIEW.json']+[gui/n for n in ['parent_integrity.json','motion_panel_report.json','addon_startup_report.json','parent_balance_report.json']]:
 evidence[str(p.relative_to(B))if p.is_relative_to(B)else '../'+str(p.relative_to(R))]=sha(p)
packet={'ready':all(gates.values()),'status':'ready_for_parent_promotion'if all(gates.values())else'failed_gate','version':7,'revision':'integral','candidate':'candidate/Ball_v7.FCStd','candidate_sha256':meta['candidate_sha256'],'generator':'../generator/ballgen7_integral.py','generator_sha256':meta['generator_sha256'],'builder':'../_v7_integral.py','builder_sha256':meta['builder_sha256'],'collision_checker_sha256':sha(R/'tools/parallel_collision.py'),'kit':'print_kit','archive':'print_kit.zip','archive_sha256':sha(archive),'assembly_guide':'ASSEMBLY.md','support_access_review':'SUPPORT_ACCESS_REVIEW.json','printed_parts':28,'printed_stl_count':26,'removed_loose_parts':['GMainFork','GXT60Gate'],'fixed_ballast_coins':0,'moving_10Rp_coins':32,'battery_x_mm':-9.643513042455458,'nominal_lean_extrema_deg':meta['mass_balance']['lean_extrema_deg'],'nominal_lean_mismatch_deg':meta['mass_balance']['absolute_max_mismatch_deg'],'checked_loading_lead_routes_mm':[120.78132964593013,123.12141071365039],'gates':gates,'evidence':evidence,'limitations':['Main pinion axialretention uses user-testedpressfit, not a geometric thrustkey; bore andstockshaft preserved. CAD doesnotpredictfitforce.','Nominalprintedmass/wiring estimates needphysicalbalance calibration.','Actualfreeleadlength andshortendterminal positions unknown. The124mm+slack requirement describesonecheckedloadingroute, notuniversalminimum. Flexiblelead handoff/tension, strength/fatigue andpoweredoperation requirephysicalprototypechecks.']}
write(B/'release.json',packet);assert packet['ready'],gates
for name,digest in evidence.items():assert sha(B/name)==digest
print('V7 READY:',sha(B/'release.json'),'ZIP',sha(archive),'evidence',len(evidence))
