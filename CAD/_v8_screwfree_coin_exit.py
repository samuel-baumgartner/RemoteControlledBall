import os,json,sys
from pathlib import Path
import FreeCAD as App
import ballgen8_functional
import ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(R/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));p=bg.P(s.Params)
shapes={'frame':s.PendulumFrame.Shape};pairs=[];records=[]
for side,sign in [('R',1),('L',-1)]:
 for axis in [0,2]:
  for direction in [-1,1]:
   for dd in [0,2,4,8,16,32,60]:
    sh=bg.coin_retainer(p,sign).copy();delta=[0,-10,0];delta[axis]+=dd*direction;sh.translate(App.Vector(*delta));key=f'{side}:{axis}:{direction}:{dd}';shapes[key]=sh;pairs.append((key,'frame'));records.append((side,axis,direction,dd))
rr=check_pairs(shapes,pairs,workers=3);rows=[{'side':x[0],'axis':x[1],'direction':x[2],'distance':x[3],'volume':r.volume}for x,r in zip(records,rr)];(O/'coin_exit.json').write_text(json.dumps(rows,indent=2));print('HITS',[x for x in rows if x['volume']>.001],flush=True)
