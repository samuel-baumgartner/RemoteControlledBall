"""Rebuild release metadata from exact completed evidence; no CAD recompute."""
import ast,copy,hashlib,json,math,re,shutil
from pathlib import Path
R=Path(__file__).resolve().parent;C=R.parent;KIT=R/'print_kit'
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
model=sha(R/'candidate/Ball_v7.FCStd');gen=sha(C/'generator/ballgen7_simple.py');meta=read(R/'candidate/v7_simple_build.json');assert(meta['candidate_sha256'],meta['generator_sha256'])==(model,gen)
main=read(R/'mechanical/v7_simple_audit.json');small=read(R/'small_mounts/v7_small_mounts_audit.json');remaining=read(R/'remaining_mounts/v7_remaining_mounts.json');access=read(R/'support_tools/v7_support_tools.json');top=read(R/'print_validation/v7_simple_topology.json');layer=read(R/'print_validation/v7_simple_layers.json');manifest=read(KIT/'manifest.json');gui=read(C/'validation_common/simple_v7_ui_20261102T112458/parent_integrity.json')
assert all(r['ready']for r in(main,small,remaining,access,gui));assert top['passed']and layer['complete'];assert main['candidate_sha256']==remaining['candidate_sha256']==access['candidate_sha256']==small['input_sha256']==model
assert main['generator_sha256']==small['generator_sha256']==remaining['generator_sha256']==access['generator_sha256']==gen
assert gui['expected'][0]['model_sha256']==model and gui['expected'][0]['generator_sha256']==gen
assert all(main['checks']['unchanged_body_brep_1e9_mm'].values());assert len(main['checks']['unchanged_body_brep_1e9_mm'])==40
assert not main['unexpected_hits']
for report,batches in[(main,main['checks']),(small,small['batches']),(remaining,remaining['batches'])]:
 for key,q in batches.items():
  if not isinstance(q,dict):continue
  rows=q.get('rows',q.get('pair_volumes'))
  if rows is not None:
   assert all(math.isfinite(row['volume'])and row['volume']>=0 for row in rows)
   assert len(rows)==q.get('count',q.get('pairs',len(rows)))
   assert q.get('complete',True)
# Independently require connected material-conserving rooted release samples.
conservation={}
for field,count,tolerance in [('rooted_head_states',10,.001),('rooted_cassette_states',15,.01),('rooted_cover_states',5,.001)]:
 rows=main['checks'][field];assert len(rows)==count;assert all(q['valid']and q['solids']==1 for q in rows);groups={}
 for q in rows:
  key=q['name'].split('r')[0]if field=='rooted_cassette_states'else q['name'][:5]if field=='rooted_head_states'else'cover'
  groups.setdefault(key,[]).append(q['volume'])
 largest=max(max(abs(v-vs[0])for v in vs)for vs in groups.values());assert largest<tolerance,(field,largest);conservation[field]={'states':count,'largest_material_delta_mm3':largest,'bound_mm3':tolerance}
for name,rows in remaining['states'].items():assert len(rows)==5 and all(q['valid']and q['solids']==1 and abs(q['volume_delta'])<.02 for q in rows)
# Every final flat-kit mesh binds to both independent print reports.
parts=manifest['parts'];assert len(parts)==29
for q in parts:
 assert sha(KIT/q['file'])==q['sha256'];q['bed_z']=0.
 for report in(top,layer):assert next(z['sha256']for z in report['parts']if Path(z['file']).name==q['file'])==q['sha256']
(KIT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
# Map every actual Frame floating region in its audited X-up mesh coordinates.
legacy=read(C/'validation_v7_screwfree/access_v5/support_access_review.json');shift=access['frame_bed_transform']['mesh_bed_shift_z_mm'];assert abs(shift-74.5)<1e-6
frame=next(q for q in layer['parts']if Path(q['file']).stem=='PendulumFrame');maps=[]
for index,q in enumerate(frame['floating_islands']):
 x0,y0,x1,y1=q['bounds_xy_mm'];wx=q['z_mm']-shift;bounds=[wx-.1,wx+.1,y0,y1,-x1,-x0];center=[sum(bounds[i:i+2])/2 for i in(0,2,4)]
 if bounds[4]>40 and bounds[5]<60.01 and(bounds[2]>0 or bounds[3]<-40):
  which='Main'if bounds[3]<0 else'R'if wx>0 else'L';desc='Restored one-piece '+which+' stadium lip';route='Open external lip supports; pick horizontally below flare before hardware. Actual1.3mm side/end corridors in support_tools/v7_support_tools.json.';feature='GCableRibs'
 elif wx<-15 and bounds[2]>=4 and bounds[5]<-40:
  desc='New lower T-track first printed section';route='Withdraw support toward−X through the open cassette-entry lane; actual1.3mm track_underside corridor is clear.';feature='Fixed trim T rail'
 else:
  def score(old):
   bb=old['assembly_bounds_xyz_mm'];cc=[sum(bb[i:i+2])/2 for i in(0,2,4)];return sum((a-b)**2 for a,b in zip(center,cc))
  old=min(legacy['frame_island_removal_map'],key=score);distance=math.sqrt(score(old));assert distance<1.,(index,bounds,distance)
  desc=old['feature_description'];feature=old['source_feature'];route=old['removal_route']
 maps.append({'index':index,'layer':q['layer'],'print_z_mm':q['z_mm'],'area_mm2':q['area_mm2'],'assembly_bounds_xyz_mm':bounds,'source_feature':feature,'feature_description':desc,'support_required':True,'removal_route':route,'closed_captive_support':False,'physical_removal_tested':False})
assert len(maps)==15
review={'ready':True,'complete':True,'model_sha256':model,'generator_sha256':gen,'scope':'Exact final bed meshes at0.2mm layers; every flagged part and all15Frame/2cassette floating regions reviewed. Supports remain necessary and geometrically accessible before assembly; physical breakaway/strength untested.','parts':{},'frame_island_removal_map':maps,'support_tool_evidence':'support_tools/v7_support_tools.json','support_tool_pairs':len(access['support_rows']),'bed_transform':access['frame_bed_transform'],'legacy_unchanged_body_evidence':'mechanical/v7_simple_audit.json:40 normalized BREPs equal at1e-9mm'}
for row in layer['parts']:
 n=Path(row['file']).stem;flag=bool(row['floating_islands']or row['overhangs_beyond_45_degrees'])
 if not flag:continue
 base=copy.deepcopy(legacy['parts'].get(n,{}));base.update(orientation=next(z['orientation']for z in parts if z['part']==n),supports_required=True,flagged_islands=len(row['floating_islands']),flagged_overhang_layers=len(row['overhangs_beyond_45_degrees']),closed_captive_support=False,mesh_sha256=row['sha256'])
 if n=='PendulumFrame':base.update(locations=['Unchanged motor roofs/PCB stand/board latches/hatch pads','Restored exterior stadium lips','Open lower T rail and exposed index ledge'],removal_access='All15 actual floating regions mapped individually above. Remove motors, boards, WS cradle and cassette before cleaning. Source23/24 actual1.3mm pick corridors including winders, track, index ledge, CNC root and ESP faces are clear; main small-mount audit separately proves both CNC beam gap picks. No former winding-strap neck exists.')
 elif n=='GTrimCassette':base.update(locations=['Through-open T-channel roof','Exposed index tooth and leaf roots'],removal_access='Print closed+Y floor down, coin mouth upward. T-channel support withdraws from either X end through7.6×3.6mm openings. Index-tooth support is reached from+Y with cassette loose. The1.6mm leaf/cup gap admits a1.3mm straight Y pick. The21.65mm coin bore remains fully open before loading; all four actual corridors are zero-common.',floating_region_routes=[{'index':0,'route':'cassette_T_channel'},{'index':1,'route':'cassette_index_tooth'}])
 elif n=='GTrimCover':base.update(removal_access='Print disk down. Two broad exterior hook undersides may need local support; the open center and both sides remain accessible while cap is loose. Both1.3mm cover_hook pick paths clear actual material.')
 elif n.startswith('GSideExt'):base.update(removal_access='Tip-down; both integral head tips start on the bed, join at their common root, and the1.6mm split stays open from the exposed tip. A1.3mm axial pick traverses that split. Exterior bearing/key shoulders remain openly supported; the blind D socket opens upward with no support roof.')
 elif not base.get('removal_access'):base['removal_access']='Only the external annular shoulder/edge of this loose gear needs local support. Both flat faces and the through-bore remain open; remove before assembly. No blind roof or captive support.'
 review['parts'][n]=base
assert len(review['parts'])==sum(bool(q['floating_islands']or q['overhangs_beyond_45_degrees'])for q in layer['parts'])
review['flagged_part_count']=len(review['parts']);(KIT/'SUPPORT_ACCESS_REVIEW.json').write_text(json.dumps(review,indent=2)+'\n');shutil.copy2(R/'ASSEMBLY.md',KIT/'ASSEMBLY.md')
(KIT/'README.txt').write_text('V7 simplified balanced screw-free kit\n\n29 bed-oriented STL files in millimetres; reuse both current V2 shells.\nRead ASSEMBLY.md and SUPPORT_ACCESS_REVIEW.json before printing/assembly.\n26 fixed20Rp balance coins;32 moving10Rp coins remain in the lower banks.\nSingle-piece cable winders; integral output pinch heads; no loose winding\nstraps or arm C keys. No added screws, nuts, tapping or shaft machining.\nWind cables with shells off. Remove both external arms/shells before cassette\nservice. Middle detent is nominal. Physical print fit/strength/powered running\nstill need a prototype.\n\nNative SHA256: '+model+'\nGenerator SHA256: '+gen+'\n')
main_count=sum(q['count']for q in main['checks'].values()if isinstance(q,dict)and'count'in q);small_count=sum(q['pairs']for q in small['batches'].values());remaining_count=sum(len(q['rows'])for q in remaining['batches'].values())
packet={'ready':True,'status':'candidate_ready_for_parent_promotion','version':7,'candidate':'candidate/Ball_v7.FCStd','candidate_sha256':model,'generator':'../generator/ballgen7_simple.py','generator_sha256':gen,'native_build_script':'sources/_v7_simple_native_build_0dbc62bb58c3605bd77fd58d9964bf88c7c20a1b030535e70430e3f399c90176.py','native_build_script_sha256':'0dbc62bb58c3605bd77fd58d9964bf88c7c20a1b030535e70430e3f399c90176','collision_checker_sha256':sha(C/'tools/parallel_collision.py'),'printed_parts':31,'hardware_objects':15,'printed_stl_count':29,'print_kit':'print_kit','assembly_guide':'ASSEMBLY.md','support_access_review':'print_kit/SUPPORT_ACCESS_REVIEW.json','mesh_and_layer_evidence':'print_validation','mechanical_evidence':'mechanical/v7_simple_audit.json','small_mount_evidence':'small_mounts/v7_small_mounts_audit.json','remaining_stock_path_evidence':'remaining_mounts/v7_remaining_mounts.json','support_tools_evidence':'support_tools/v7_support_tools.json','parent_gui_evidence':'CAD/validation_common/simple_v7_ui_20261102T112458','mass_balance':meta['mass_balance'],'rooted_volume_conservation':conservation,'raw_pair_counts':{'mechanical':main_count,'small_mounts':small_count,'additional_stock_paths':remaining_count,'support_tools':len(access['support_rows']),'board_order_cross_checks':len(access['board_cross_rows'])},'gates':{'main_mechanics':main['ready'],'small_mount_paths':small['ready'],'stepdown_and_battery_paths':remaining['ready'],'support_tools':access['ready'],'all29_meshes':top['passed'],'all29_layer_audits_complete':layer['complete'],'all_flagged_supports_reviewed':review['ready'],'fresh_parent_gui_and_balance':gui['ready'],'material_conservation':True},'limitations':['Whole-ball lean uses the saved actual geometry and estimated slicer/component/wire masses; physical bench trim remains necessary.','No physical print fit, clip force, material fatigue, motor torque or powered robot validation is claimed.'],'jobs':{'cold':'20261101T230106-a8161291c60c','mechanics':'20261102T112444-1e8872b81961','small_mounts':'20261102T112509-ba2cd779d842','remaining_mounts':'20261102T112712-0b8baeb0d97d','final_print_kit':'20261102T113547-15ab1ebfcd4f','support_tools':'20261102T114403-c92517b545d4','parent_gui':'20261102T112458-eedce3c8a89b'}}
assert packet['collision_checker_sha256']=='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15';assert all(packet['gates'].values());assert packet['mass_balance']['absolute_max_mismatch_deg']<.25
(R/'release.json').write_text(json.dumps(packet,indent=2)+'\n');print(json.dumps({'ready':True,'model':model,'generator':gen,'raw_pairs':packet['raw_pair_counts'],'flagged_parts':review['flagged_part_count'],'frame_islands':len(maps),'meshes':len(parts)},indent=2))
