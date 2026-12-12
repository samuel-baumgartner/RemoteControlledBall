import json,os,sys,time
from pathlib import Path
import FreeCAD as App
import ballgen8_functional as bg
root=Path(__file__).parent
sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'functional_v8'/'checkpoint.FCStd'))
p=bg.P(d.Params)
print('TUBES',bg.arm_coin_tubes(p),'counts',[bg._coin_count(p,a,b) for x,z,a,b in bg.arm_coin_tubes(p)],flush=True)
t0=time.monotonic()
cradle=bg.case_outer(p).cut(bg.case_cavity(p)).fuse(bg.arm_snaps0(p)).removeSplitter()
coins=bg.arm_coins(p)
caps={side:bg.coin_retainer(p,sign) for side,sign in [('R',1),('L',-1)]}
for side,cap in caps.items():
 print('CAP',side,'valid',cap.isValid(),'solids',len(cap.Solids),'cup_overlap',cap.common(cradle).Volume,'coin_overlap',cap.common(coins).Volume,flush=True)
print('CRADLE',cradle.isValid(),len(cradle.Solids),cradle.Volume,'coins',len(coins.Solids),'seconds',time.monotonic()-t0,flush=True)
fixed=['PendulumFrame','ShellRightJ','ShellLeftJ','Battery','MainMotor','MainGear','GArmGearR','GArmGearL','CapR','CapL','GArmLidR','GArmLidL','GArmPlateR','SideMotorR','SideMotorL','GSwitchA','GSwitchB','GBoard_steck','GBoard_cnc','GBoard_stepdown']
sh={n:d.getObject(n).Shape.copy() for n in fixed}
pairs=[]
for angle in range(-90,91,3):
 for n,shape in [('case',cradle),('coins',coins)]+[('cap'+side,cap) for side,cap in caps.items()]:
  key=f'{n}_{angle}'
  s=bg.ry(shape,angle)
  sh[key]=s
  pairs += [(key,b) for b in fixed]
rr=check_pairs(sh,pairs,workers=3)
hits=[{'pair':pair,'volume':r.volume,'bounds':r.bounds} for pair,r in zip(pairs,rr) if r.volume>.05]
print('HITS',json.dumps(hits),flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'cup_sweep.json').write_text(json.dumps({'single_solid':len(cradle.Solids),'coins':len(coins.Solids),'angles':list(range(-90,91,3)),'hits':hits},indent=2))
cradle.exportBrep(str(Path(os.environ['REMOTE_OUTPUT_DIR'],'cradle.brep')))
