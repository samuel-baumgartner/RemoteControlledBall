"""Complete32-part print kit; two existing printedV2shells deliberately reused."""
import os,sys,json,hashlib,shutil
from pathlib import Path
import FreeCAD as App,Part,MeshPart,Mesh
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);src=R/'validation_v7_screwfree/checkpoint_v5';build=json.loads((src/'v7_screwfree_build.json').read_text());meta={'candidate_sha256':build['provenance']['candidate_sha256']};assert hashlib.sha256((src/'Ball_v7.FCStd').read_bytes()).hexdigest()==meta['candidate_sha256']
d=App.openDocument(str(src/'Ball_v7.FCStd'));p=bg.P(d.Params);out=O/'print_kit';out.mkdir();manifest=json.loads((src/'print_checks/manifest.json').read_text())
for row in manifest:
 shutil.copy2(src/'print_checks'/row['file'],out/row['file']);row['brep_bed_z']=row['bed_z'];row['bed_z']=Mesh.Mesh(str(out/row['file'])).BoundBox.ZMin;row['reuse_optional']=False;row['part_source']='exact screwfree candidate'
for name in ('GArmR','GArmL','GArmSpacerR','GArmSpacerL','GPoleAdapterR','GPoleAdapterL','GArmPlateR'):
 s=d.getObject(name).Shape.copy();notes='';optional=True
 if name.startswith('GArmSpacer'):rot=App.Rotation(App.Vector(0,1,0),-90 if name.endswith('R') else 90);orientation='annular flat face down, axialX up';notes='Straight annulus, no roof or enclosed pocket.'
 elif name.startswith('GPoleAdapter'):rot=App.Rotation(App.Vector(0,1,0),-90 if name.endswith('R') else 90);orientation='wide bearing-seat flange down';notes='Existing currentV2bearing adapter; straight open bearing bore.'
 elif name.startswith('GArm') and name!='GArmPlateR':rot=App.Rotation(App.Vector(0,1,0),90 if name.endswith('R') else -90);orientation='broad outer arm face down, keyed socket opens upward';notes='Existing keyed arm; exterior reinforcement rib grows from broad printed arm face.'
 else:rot=App.Rotation(App.Vector(1,0,0),90);orientation='back gear face down,+Yup';notes='Split snap ridge may need a short bridge/support. Supports extract axially through full rearDopening before assembly, not through the smaller ridge throat.'
 s.Placement=App.Placement(App.Vector(),rot).multiply(s.Placement);s.translate(App.Vector(0,0,-s.BoundBox.ZMin));mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False);shift=-mesh.BoundBox.ZMin;mesh.translate(0.,0.,shift);file=name+'.stl';mesh.write(str(out/file));manifest.append({'name':name,'file':file,'orientation':orientation,'support_notes':notes,'bed_z':mesh.BoundBox.ZMin,'mesh_bed_translation_mm':shift,'reuse_optional':optional,'part_source':'unchanged validated part; print unless already physically available'})
assert len(manifest)==32 and len({row['name'] for row in manifest})==32
# Demonstrate a support extraction corridor to the fixed-sun ridge from back.
g=bg.ws_geom(p);corridor=bg.d_section_cyl(p.ws_key_radius,g['gy0']-10.,g['gy1']-1.95,0.0);overlap=corridor.common(d.GArmPlateR.Shape).Volume
r={'ready':all(abs(row['bed_z'])<1e-6 for row in manifest) and overlap<.001,'candidate_sha256':meta['candidate_sha256'],'generator_sha256':bg._GENERATOR_REVISION,'printed_stl_count':32,'reused_existing':['ShellRightJ','ShellLeftJ'],'manifest':manifest,'fixed_sun_support_extraction':{'direction':'rear−Y','d_section_radius_mm':p.ws_key_radius,'flat_x_mm':-p.ws_key_radius*2**-.5,'common_mm3':overlap,'scope':'Open axial corridor stops before the snap ridge; physical support grip/removal still requires a print test.'}}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2));(O/'v7_screwfree_printkit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
