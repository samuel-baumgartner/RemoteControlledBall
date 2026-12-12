"""Kernel-sensitive positive capture witnesses across complete rotor turns."""
import FreeCAD as App,Part,os,sys,json
from pathlib import Path
import ballgen7_functional
import ballgen7_screwfree as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'));from parallel_collision import check_pairs
d=App.openDocument(str(ROOT/'Ball_v7.FCStd'));v=d.getObject('Params');v.arm_gear_gap=9.5;p=bg.P(v)
main=bg.rx(d.getObject('MainGearBody').Shape.copy().cut(bg.main_bore(p)),p.main_tilt)
ws=d.getObject('WSGearTeeth').Shape.copy().fuse(bg.ws_hub(p)).cut(bg.ws_bore(p))
g=bg.arm_gear_geom(p);mg=App.Rotation(App.Vector(1,0,0),p.main_tilt).multVec(App.Vector(0,-p.main_motor_radius,0))
sh={'MainFork':bg.sf_main_fork(p),'WSFork':bg.sf_ws_fork(p),'SideFork':bg.side_lid_fork(p,1)};pairs=[]
for kind,shape,fork,center,axis,slips in [('main',main,'MainFork',mg,App.Vector(1,0,0),(-1.,1.)),('ws',ws,'WSFork',App.Vector(0,0,-bg.ws_geom(p)['d']),App.Vector(0,1,0),(-1.,1.)),('side',bg.arm_pinion(p,1),'SideFork',App.Vector(0,g['y'],g['z']),App.Vector(1,0,0),(-1.,.5))]:
 for angle in range(0,360,15):
  for slip in slips:
   n=kind+str(angle)+'-'+str(slip);s=shape.copy();s.rotate(center,axis,angle);s.translate(axis*slip);sh[n]=s;pairs.append((n,fork))
rs=check_pairs(sh,pairs,workers=4);r={'ready':all(q.volume>.05 for q in rs),'pairs':len(pairs),'captures':[{'a':a,'b':b,'volume':q.volume} for (a,b),q in zip(pairs,rs)]};(OUT/'v7_capture_probe.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
