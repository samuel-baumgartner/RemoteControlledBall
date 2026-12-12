"""Install the capped WS module on the bare stub, then the retained fixed sun."""
import os,sys,json
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
root=Path(__file__).resolve().parent;out=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'_v7_ws_candidate.FCStd'));p=bg.P(d.getObject('Params'))
moving={'BatteryCase','GCoins','WSMotor','WSGearPrint','GWSGrub'}|{'GCoinRetainer'+str(i) for i in range(6)}
shapes={'frame':d.getObject('PendulumFrame').Shape};pairs=[]
for distance in (0.,.5,1.,2.,5.,10.,20.,40.,60.):
 for name in moving:
  key='module'+str(distance)+name;s=d.getObject(name).Shape.copy();s.translate(App.Vector(0,distance,0));shapes[key]=s;pairs.append((key,'frame'))
# Relieve only the actual0.9mm-long snap ridge: this is the elastic insertion
# feature, not a removal of rigid gear or frame material elsewhere.
g=bg.ws_geom(p);relief=bg.d_section_cyl(p.ws_key_radius,g['gy1']-1.75,g['gy1']-.85,.15)
relieved=d.getObject('GArmPlateR').Shape.cut(relief)
for n in moving:shapes[n]=d.getObject(n).Shape.copy()
for distance in (0.,.5,1.,2.,5.,10.,20.):
 key='sun'+str(distance);s=relieved.copy();s.translate(App.Vector(0,distance,0));shapes[key]=s
 for obstacle in moving|{'frame'}:pairs.append((key,obstacle))
rs=check_pairs(shapes,pairs,workers=4)
r={'ready':all(v.volume<.05 for v in rs),'entry_from':[0,1,0],'insertion_toward_seat':[0,-1,0],'parts_preassembled':sorted(moving),'elastic_feature':'Only the fixed-sun split snap ridge is relieved for insertion proof; real plastic flex remains untested.','pair_count':len(pairs),'hits':[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,rs) if v.volume>.05]}
(out/'v7_ws_entry.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
