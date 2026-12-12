import os,sys,json
from pathlib import Path
import FreeCAD as App
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
d=App.openDocument(str(R/'validation_v7_screwfree/checkpoint_v3/Ball_v7.FCStd'));d.Params.ws_switch_z=-27.;p=bg.P(d.Params);sh={};pairs=[]
for source in d.PendulumFrameRaw.Shapes:
 if source.Name=='GMainLatchHooks':continue
 sh[source.Name]=source.Shape.copy()
for i,s in enumerate(bg.switch_heads(p).Solids):
 n='head'+str(i);sh[n]=s
 for k in list(sh):
  if not k.startswith('head'):pairs.append((n,k))
rr=check_pairs(sh,pairs,workers=3);r=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,rr)];(O/'v7_stop_contacts.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
