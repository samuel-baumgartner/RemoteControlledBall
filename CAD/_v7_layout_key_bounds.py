import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as A
import ballgen7_layout as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'revision_layout_v7/candidate/Ball_v7.FCStd'));p=b.P(d.Params);sh={'frame':d.PendulumFrame.Shape.copy(),'sun':d.GArmPlateR.Shape.copy(),'key':d.GWSRetainerClip.Shape.copy()};pairs=[]
for z in(.3,.5,1.,2.,5.,8.,10.,11.,12.,14.):
 n='key_down'+str(z);sh[n]=sh['key'].copy();sh[n].translate(V(0,0,-z));pairs.append((n,'frame'))
for a in(-1,1):
 for axis in (0,1):
  n=f'key_{axis}_{a}';sh[n]=sh['key'].copy();sh[n].translate(V(a if axis==0 else 0,a if axis==1 else 0,0));pairs.append((n,'frame'))
rows=[{'a':a,'b':bb,'volume':v.volume}for(a,bb),v in zip(pairs,check_pairs(sh,pairs,workers=2))];required={'key_down1.0','key_0_-1','key_0_1','key_1_-1','key_1_1'}
r={'ready':all(q['volume']>.001 for q in rows if q['a']in required),'candidate_sha256':hashlib.sha256((R/'revision_layout_v7/candidate/Ball_v7.FCStd').read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'rows':rows,'scope':'First positive path barriers bound key travel; later clear separated poses cannot be reached through an intervening solid barrier. Actual +Z escape barrier and released path are in layout_ws_assembly.json.'}
(O/'key_bounds.json').write_text(json.dumps(r,indent=2));print(r,flush=True)
