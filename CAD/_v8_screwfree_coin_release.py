import os,json,sys
from pathlib import Path
import FreeCAD as App
import ballgen8_functional
import ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(R/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));s.Params.ws_side_bottom=-49.5;s.Params.ws_hub_length=4.2;p=bg.P(s.Params)
case=bg.arm_outer0(p).cut(bg.arm_cavity0(p));r={'nominal_difference':{},'paths':[]}
for side,sign in [('R',1),('L',-1)]:
 a=bg.sf_coin_released(p,sign,0);b=s.getObject('GCoinRetainer'+side).Shape;r['nominal_difference'][side]=a.cut(b).Volume+b.cut(a).Volume
 for dd in [0,1,3,6,10,16]:
  sh=bg.sf_coin_released(p,sign,.8);sh.translate(App.Vector(0,-dd,0));shapes={'cover':sh,'case':case,'frame':s.PendulumFrame.Shape,'motor':s.WSMotor.Shape,'coins':s.GCoins.Shape};pp=[('cover',n)for n in shapes if n!='cover'];rr=check_pairs(shapes,pp,workers=3)
  row={'side':side,'withdraw_minusY':dd,'valid':sh.isValid(),'solids':len(sh.Solids),'overlaps':[x.volume for x in rr]};r['paths'].append(row);print(row,flush=True)
(O/'coin_release.json').write_text(json.dumps(r,indent=2))
