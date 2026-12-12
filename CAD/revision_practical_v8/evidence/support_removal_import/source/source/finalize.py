from pathlib import Path
import json,hashlib,zipfile,gzip,base64,re
R=Path(__file__).resolve().parents[1];B=R.parent/'slicer-validation-20261105T214840Z'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
logs=[]
for p in sorted((R/'logs').glob('*gcode*.log')):
 lines=p.read_text(errors='replace').splitlines();warnings=[s for s in lines if re.search(r'warning|error|critical|lost branch|invalid|failed',s,re.I)];logs.append(dict(file=str(p.relative_to(R)),warnings_errors=warnings,exported=any('Slicing result exported' in s for s in lines)))
(R/'output/new-slicer-log-review.json').write_text(json.dumps(logs,indent=2))
# The actual original model triangles and coordinates are untouched in slicer-only blocker files.
import xml.etree.ElementTree as E
with zipfile.ZipFile(B/'output/PendulumFrame_baseline_DIAGNOSTIC_NOT_FOR_PRINTER.3mf') as z:original=E.fromstring(z.read('3D/3dmodel.model'))
ns='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}';ov=list(original.find('.//'+ns+'vertices'));ot=list(original.find('.//'+ns+'triangles'));ver=[]
for p in sorted((R/'config').glob('Frame-support-grid*.3mf')):
 with zipfile.ZipFile(p) as z:e=E.fromstring(z.read('3D/3dmodel.model'))
 vv=list(e.find('.//'+ns+'vertices'));tt=list(e.find('.//'+ns+'triangles'));ver.append(dict(file=p.name,original_vertices_unchanged=[v.attrib for v in ov]==[v.attrib for v in vv[:len(ov)]],original_triangles_unchanged=[v.attrib for v in ot]==[v.attrib for v in tt[:len(ot)]],original_build_transform_unchanged=original.find('.//'+ns+'item').attrib==e.find('.//'+ns+'item').attrib))
(R/'output/blocker-model-integrity.json').write_text(json.dumps(ver,indent=2))
guide='''V8 support-cleanup guide — PARTIAL; Frame and fixed sun are not released.
Use the frozen bed-oriented STL files and the supplied explicit PrusaSlicer2.8.1 effective config: Generic PETG,0.4mm nozzle,0.20mm SPEED,automatic snug supports35deg,spacing2mm,three interface layers,top/bottom gap0.2mm,bottom-interface0,XY spacing80%,support width0.4mm. This is a compatibility profile, not exact historical-profile reproduction. Remove supports before fitting hardware.
BatteryCase: use a1.3mm diameter pick with60mm exposed shaft; no cutter-jaw clearance is claimed. First release bed/contact bonds and remove components0,1,2 downward. Approach hook towers3,4 from the motor mouth at Z24.85mm; move each3mm toward-Y,then lift upward. Approach films5,6 from above at Z6.65mm,shift respectively1mm toward-X/+X,then lift. Remove7,8 toward+Y;9 toward-X;10 toward+X. Finally peel terminal films11,12 from their exposed edges using the offset5mm grid,maximum5x5x0.2mm fragments,in the32-step order in BatteryCase-films-offset.json. Transport and pick-contact paths include still-present supports. Fracture placement at every grid boundary is not independently certified; the film sequence remains a practical candidate.
CapL/CapR: reuse the accepted lower-body front exit after terminal-layer separation,then the151/150 finite terminal-fragment lateral-then-vertical routes,maximum4.10mm lateral shift. Do not rerun those accepted checks.
PendulumFrame: do not release this print. The snug baseline still lacks a complete cutting/access sequence at the tray/lid/channel scaffold,27.162x20.681x42.6mm component,and20.305x1.257x56mm wall. Radius0 alone failed. At X155,Y95.6–96.857,Z82.6–83.2mm,the1.4mm blocker grid with radius0 leaves only0.744mm deposited clearance,too narrow for the checked1.3mm pick. The saved2.2mm blocker-grid derivative creates1.544mm measured support clearance in that same finite strip and is the concrete compensation candidate; it needs a complete native-clear cutting/removal order and affected support-coverage review before release.
GArmPlateR fixed sun: do not release either orientation. The original center/side-slot support below the nine accepted upper groups lacks a complete tool/segmentation order; representative side-slot bounds are X117.217–118.552,Y102.533–107.467,Z1–9mm. The separate180deg-X,bed-aligned derivative preserves layer-plane directions but also lacks a complete removal sequence. Do not substitute it silently.
No trapped cavity has been proved. PETG break force,adhesion,calibration and fatigue remain normal prototype checks; they are not the reason for the unresolved geometric status.'''
(R/'guide.txt').write_text(guide+'\n')
summary=dict(status='INCOMPLETE_NOT_READY',run=str(R),goal_completed=False,no_trapped_cavity_proven=True,battery=dict(whole_routes=11,whole_tool_approaches=11,terminal_fragments=32,terminal_transport_and_pick_contacts_pass=32,cut_plane_access_fully_certified=False),caps='accepted inherited151/150 terminal fragments;not rerun',frame=dict(baseline_fragment_transport_and_pick_candidates=6015,additional_exact_slab_candidates=1367,remaining_after_bounded_search=1694,fracture_planes_not_certified=True,closing_radius0_alone='11components/4unresolved;rejected as solution',segmented_radius0=dict(components=660,largest_nodes=75331,largest_z=[0,131.2],thin_wall_actual_gap_mm=.744,checked_pick_diameter_mm=1.3),minimal_compensation_candidate='2.2mm blockers/radius0 on5mm grid;measured1.544mm finite thin-wall gap;not selected as a finished package'),fixed_sun=dict(original_1p3_pick_remaining=188,diagonal_hemisphere_remaining=186,needle_0p3mm_2mm_fragments_remaining=508,flipped_fragment_candidates=124,flipped_remaining=124,flipped_selected=False),configuration=dict(exact_historical_reproduction=False,missing_support_keys=[],effective_ini_sha256=sha(R/'config/effective-2.8.1.ini'),historical_profile_sha256=sha(R/'config/saved-profile.ini'),compatibility_review='config/compatibility-review.json'),frozen=dict(frame_stl_sha256=sha(R/'input/meshes/PendulumFrame.stl'),native_sha256=sha(B/'input/Ball_v9.FCStd')),accepted_raw_zip=dict(file='accepted-raw-transfer-lzma.zip',bytes=(R/'accepted-raw-transfer-lzma.zip').stat().st_size,sha256=sha(R/'accepted-raw-transfer-lzma.zip')),guide='guide.txt',limitations=['This is a bounded incomplete investigation,not a finished print package.','Transport/pick contact does not certify every proposed fracture plane.','Slab/mesh evidence does not prove native BREP clearance at arbitrary tiny margins.'])
(R/'summary.json').write_text(json.dumps(summary,indent=2))
(R/'evidence/tolerances.txt').write_text('Inherited native-derived tessellation uses LinearDeflection0.025mm,AngularDeflection0.12rad; no new full native collision/layer/cap gate run. Source STL deviation is not independently re-bounded here. Extrusion polygons include WIDTH/2+0.006mm;arc chord bound0.005mm;connectivity vertical tolerance0.025mm. New geometry tests use0.0001mm2 intersection threshold;slab-interior inset0.00001mm excludes coincident planar touching only. These numerical thresholds do not supply a machining clearance or compensate every native-to-mesh deviation.5mm bands conservatively over-project shapes;exact-slab follow-up retains full deposited pieces. Current finite grid break planes require access proof;none is inferred from a point or clear ray.\n')
(R/'evidence/failed-strategies.txt').write_text('Preserved: baseline5mm band peeling;exact-slab follow-up;fixed-sun layer/diagonal/hemisphere/0.3needle/core-quarter/fine-shift trials;flipped derivative;Frame radius0;1.4blockers radius2 andradius0;2.2wide compensation candidate. Original organic Frame remains rejected and was not rerun. Initial prefix-serialized3MF rejected as invalid;default-namespace rewrite accepted. Own initial Frame slow PID1356352 and uncached sun PID1358305 were terminated and replaced privately;no unrelated process was killed.\n')
manifest={str(p.relative_to(R)):sha(p) for folder in ['source','config','input','evidence','output','logs'] for p in sorted((R/folder).rglob('*')) if p.is_file()};manifest['guide.txt']=sha(R/'guide.txt');manifest['summary.json']=sha(R/'summary.json');(R/'hashes.json').write_text(json.dumps(manifest,indent=2))
import tarfile
with tarfile.open(R/'source-code.tar.xz','w:xz',preset=9) as tar:
 for p in sorted((R/'source').glob('*.py')):tar.add(p,arcname='source/'+p.name)
small=R/'support-transfer.zip'
with zipfile.ZipFile(small,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in [R/'guide.txt',R/'summary.json',R/'hashes.json']+[R/'source-code.tar.xz']+list((R/'config').glob('*.ini'))+[p for p in (R/'config').glob('*.json') if p.name!='effective-gcode-config.json']+list((R/'config').glob('*.diff')):
  z.write(p,str(p.relative_to(R)))
 for n in ['config-compatibility.json','tolerances.txt','failed-strategies.txt']:
  z.write(R/'evidence'/n,'evidence/'+n)
 for n in ['BatteryCase-whole-routes.json','BatteryCase-whole-tool-access-vertical.json','BatteryCase-films-offset.json','wall-channel-measurement.json','new-slicer-log-review.json','blocker-model-integrity.json','sun-flip-provenance.json','channel-check.json']:
  if (R/'output'/n).exists():z.write(R/'output'/n,'output/'+n)
assert small.stat().st_size<=60*1024
with zipfile.ZipFile(R/'run-only.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for folder in ['source','config','input','evidence','output','logs']:
  for p in sorted((R/folder).rglob('*')):
   if p.is_file():z.write(p,str(p.relative_to(R)))
 for n in ['guide.txt','summary.json','hashes.json']:z.write(R/n,n)
rows=[]
for p in [small,R/'accepted-raw-transfer-lzma.zip',R/'run-only.zip']:
 row=dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p));rows.append(row)
 if p.name!='run-only.zip':
  payload=gzip.compress(p.read_bytes(),mtime=0);(R/(p.stem+'.gzip.base64.txt')).write_text(base64.b64encode(payload).decode()+'\n');row['gzip_sha256']=hashlib.sha256(payload).hexdigest()
(R/'archives.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2));print(json.dumps(summary))
