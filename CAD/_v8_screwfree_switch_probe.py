import os,json,sys
from pathlib import Path
import FreeCAD as App
import ballgen8_functional,ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params)
sh={'switchA':d.GSwitchA.Shape,'switchB':d.GSwitchB.Shape,'heads_pure':bg.switch_heads(p),'hooks_saved':d.GMainLatchHooks.Shape,'frame':d.PendulumFrame.Shape,'trimmed':d.PendulumTrimmed.Shape,'pocket':bg.switch_keepout(p),'trays':d.GElectronicsTrays.Shape,'saddle':d.GArmSaddle.Shape}
pairs=[(a,b)for a in ('switchA','switchB')for b in ('heads_pure','hooks_saved','frame','trimmed','pocket','trays','saddle')];rr=check_pairs(sh,pairs,workers=3)
rows=[{'pair':pair,'common':r.volume,'bounds':r.bounds}for pair,r in zip(pairs,rr)];(O/'switch_probe.json').write_text(json.dumps(rows,indent=2));print('SWITCH_PROBE',json.dumps(rows),flush=True)
