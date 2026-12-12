"""Read-only new-frame CNC flex connectivity supplement."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App
import ballgen8_functional,ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);src=R/'screwfree_v8/stepdown_revised_candidate/Ball_v8.FCStd';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();H='b3f0fba3e83726d51b83086822b3744c9eb7bf320f942fff9606d1c9b60939c7';G='b9ae1599ee096a8d11cabf921bbdf21ebb5de74d182483f538ed388782e5a453';assert sha(src)==H and sha(bg.__file__)==G
d=App.openDocument(str(src));p=bg.P(d.Params);frame=d.PendulumFrame.Shape.copy();r={'ready':False,'model_sha256':H,'generator_sha256':G,'audit_sha256':sha(__file__),'release':[]}
for amount in(0,.35,.7,1.05,1.4):
 s=frame.cut(bg.sf_cnc_latch_slot(p)).fuse(bg.sf_cnc_latch(p,amount));r['release'].append({'release_mm':amount,'valid':s.isValid(),'solids':len(s.Solids),'volume_mm3':s.Volume})
r['input_unchanged']=sha(src)==H and sha(bg.__file__)==G;r['ready']=r['input_unchanged']and all(x['valid']and x['solids']==1 for x in r['release']);(O/'cnc_release_delta.json').write_text(json.dumps(r,indent=2));print('CNC_RELEASE_DELTA',r,flush=True)
assert r['ready']
