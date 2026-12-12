"""Resolve coincident-common volume integration via exact construction certificate."""
import os,sys,json,hashlib,re,zipfile,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
H='b3f0fba3e83726d51b83086822b3744c9eb7bf320f942fff9606d1c9b60939c7';G='b9ae1599ee096a8d11cabf921bbdf21ebb5de74d182483f538ed388782e5a453';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();src=R/'screwfree_v8/stepdown_revised_candidate/Ball_v8.FCStd';assert sha(src)==H and sha(bg.__file__)==G
oldpath=R/'backups/v8_before_stepdown_relief_20261101/Ball_v8_d5b5_candidate.FCStd';assert sha(oldpath)=='d5b5b6dc0bdd3b51e34b472148edf17a8ca64df94bf7f5e676377501a43d8227'
z=zipfile.ZipFile(oldpath);xml=ET.fromstring(z.read('Document.xml'));ob=next(x for x in xml.find('ObjectData')if x.get('name')=='PendulumFrame');name=ob.find("./Properties/Property[@name='Shape']/Part").get('file');old=Part.Shape()
with tempfile.NamedTemporaryFile(suffix='.brep')as f:f.write(z.read(name));f.flush();old.importBrep(f.name)
d=App.openDocument(str(src));p=bg.P(d.Params);new=d.PendulumFrame.Shape.copy();cutter=bg.sf_stepdown_release_clearance(p);expected=old.cut(cutter)
num=re.compile(rb'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+)(?:[Ee][-+]?\d+)?')
def norm(data):
 def f(m):
  s=format(float(m[0]),'.12f').rstrip('0').rstrip('.');return('0'if s in('','-0')else s).encode()
 return num.sub(f,data)
a=O/'expected_from_old_cut.brep';b=O/'actual_new_frame.brep';expected.exportBrep(str(a));new.exportBrep(str(b));aa=a.read_bytes();bb=b.read_bytes();r={'ready':False,'model_sha256':H,'generator_sha256':G,'audit_sha256':sha(__file__),'expected_valid':expected.isValid(),'expected_solids':len(expected.Solids),'new_valid':new.isValid(),'new_solids':len(new.Solids),'old_volume':old.Volume,'expected_volume':expected.Volume,'actual_new_volume':new.Volume,'actual_cut_removed_mm3':old.Volume-expected.Volume,'actual_saved_volume_removed_mm3':old.Volume-new.Volume,'expected_brep_sha256':sha(a),'actual_brep_sha256':sha(b),'raw_equal':aa==bb,'normalized12_equal':norm(aa)==norm(bb),'method':'Expected geometry is exact OLD archive Frame.cut(the sole declared cutter); compare topology text and every coordinate to actual saved new Frame. Coincident common volume overshoot is retained as failed integration evidence, never absolute-valued.'}
if not r['normalized12_equal']:
 extra=new.cut(expected);missing=expected.cut(new);r['direct_cut_extra_mm3']=extra.Volume;r['direct_cut_missing_mm3']=missing.Volume;r['direct_cut_extra_null']=extra.isNull();r['direct_cut_missing_null']=missing.isNull()
r['ready']=r['expected_valid']and r['expected_solids']==1 and r['new_valid']and r['new_solids']==1 and abs(r['actual_saved_volume_removed_mm3']-14.99558)<.001 and (r['normalized12_equal']or(r.get('direct_cut_extra_mm3',1)<.001 and r.get('direct_cut_extra_mm3',-1)>=-1e-6 and r.get('direct_cut_missing_mm3',1)<.001 and r.get('direct_cut_missing_mm3',-1)>=-1e-6));r['input_unchanged']=sha(src)==H and sha(bg.__file__)==G;r['ready']=r['ready']and r['input_unchanged'];(O/'frame_cut_certificate.json').write_text(json.dumps(r,indent=2));print('FRAME_CUT_CERTIFICATE',r,flush=True)
assert r['ready']
