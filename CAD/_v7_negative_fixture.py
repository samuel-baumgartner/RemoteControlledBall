"""Export the actual old mirrored pinion and unchanged fork at the bad pose."""
import os,sys,json,hashlib,zipfile,importlib.util
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);src=R/'validation_v7_screwfree/checkpoint_v2/Ball_v7.FCStd';assert hashlib.sha256(src.read_bytes()).hexdigest()=='6620198cc988805a428d08521353a6187a3bebea33291909ca38d3aee230b87f'
oldsrc=R/'backups/screwfree_v7_20261031/ballgen7_screwfree.a562.py';assert hashlib.sha256(oldsrc.read_bytes()).hexdigest()=='a562bf245ea3c49162a28c8ee8b3bd27b764f57a451732788c4788a49fd6ca2e'
spec=importlib.util.spec_from_file_location('v7_negative_fixture_source',oldsrc);old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)
d=App.openDocument(str(src));p=old.P(d.Params);g=old.arm_gear_geom(p);pinion=d.GArmPinionL.Shape.copy();pinion.rotate(App.Vector(0,g['y'],g['z']),App.Vector(-1,0,0),90.);pinion.translate(App.Vector(-.5,0,0));fork=old.side_lid_fork(p,-1)
a=O/'v7_left_pinion90_slip05.brep';b=O/'v7_left_lid_fork.brep';pinion.exportBrep(str(a));fork.exportBrep(str(b))
r={'model_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':hashlib.sha256(oldsrc.read_bytes()).hexdigest(),'source_job':'20261101T003231-834e4462e6b5','source_report_index':157,'source_report_raw_common_mm3':-48.1581667648864,'pose':{'axis':[-1,0,0],'center':[0,g['y'],g['z']],'angle_deg':90.,'translation_mm':[-.5,0,0]},'pinion_source':'Exact stored GArmPinionL BREP from immutable662019; no recompute','fork_source':'Reconstructed unchanged side_lid_fork using frozen a562 source and exact saved Params','files':{a.name:hashlib.sha256(a.read_bytes()).hexdigest(),b.name:hashlib.sha256(b.read_bytes()).hexdigest()},'parts':{'pinion':{'volume':pinion.Volume,'valid':pinion.isValid(),'solids':len(pinion.Solids)},'fork':{'volume':fork.Volume,'valid':fork.isValid(),'solids':len(fork.Solids)}},'serial_common_mm3':pinion.common(fork).Volume}
j=O/'provenance.json';j.write_text(json.dumps(r,indent=2))
with zipfile.ZipFile(O/'v7_negative_common_fixture.zip','w',zipfile.ZIP_DEFLATED)as z:
 for path in (a,b,j):z.write(path,path.name)
print(json.dumps(r),flush=True)
