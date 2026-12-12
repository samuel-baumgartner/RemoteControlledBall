import FreeCAD as App,Part,os,sys,json
from pathlib import Path
import ballgen7_functional
import ballgen7_screwfree as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'));from parallel_collision import check_pairs
d=App.openDocument(str(ROOT/'Ball_v7.FCStd'));p=bg.P(d.getObject('Params'));frame=d.getObject('PendulumFrame').Shape;fork=bg.sf_main_fork(p)
sh={'frame':frame,'motor':d.getObject('MainMotor').Shape};pairs=[];boxes={}
for y0 in (11.3,15.,19.,22.,25.):
 for z0 in (-4.,0.,4.,10.,16.):
  n='anchor'+str(y0)+'z'+str(z0);s=bg.rx(bg.box(30.4,33.2,-40+y0,-40+y0+4.,z0-2.,z0+2.),p.main_tilt);sh[n]=s;boxes[n]=[y0,z0];pairs.extend([(n,'frame'),(n,'motor')])
rs=check_pairs(sh,pairs,workers=4);r={'nearest':str(fork.distToShape(frame)),'candidates':[{'a':a,'b':b,'volume':q.volume,'bounds':q.bounds} for (a,b),q in zip(pairs,rs)]};(OUT/'main_root_probe.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
