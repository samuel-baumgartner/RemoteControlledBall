"""Early direct-BREP screwfree coin-bank probe; no whole-model recompute."""
import os,sys,json,math
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional
import ballgen7_screwfree as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
base=App.openDocument(str(ROOT/'Ball_v7.FCStd'));p=bg.P(base.getObject('Params'))
shapes={n:base.getObject(n).Shape.copy() for n in ('PendulumFrame','ShellRightJ','ShellLeftJ','GArmPlateR','GBoard_cnc','GBoard_steck','GBoard_stepdown','MainGear','MainMotor','SideMotorR','SideMotorL','WSMotor','GSwitchA','GSwitchB')}
shapes['new_cradle']=bg.case_outer(p).cut(bg.case_cavity(p)).fuse(bg.case_snap(p));shapes['new_coins']=bg.arm_coins(p)
for i in range(2):shapes['new_cover'+str(i)]=bg.coin_retainer(p,i)
def center(s):
 v=sum(q.Volume for q in s.Solids);c=App.Vector()
 for q in s.Solids:c+=q.CenterOfMass*q.Volume
 return list(c/v)
r={'new_parts':{},'old_coins':{},'new_coin_layout':bg.arm_coin_tubes(p),'checks':[]}
for name in ('GCoins',):
 s=base.getObject(name).Shape;r['old_coins']={'solids':len(s.Solids),'volume':s.Volume,'com':center(s)}
for n in ('new_cradle','new_coins','new_cover0','new_cover1'):
 s=shapes[n];s.exportBrep(str(OUT/(n+'.brep')));r['new_parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'com':center(s)}
pairs=[('new_cradle','new_coins'),('new_cradle','new_cover0'),('new_cradle','new_cover1'),('new_cover0','new_coins'),('new_cover1','new_coins')]
fixed=list(shapes)[:14]
for angle in range(-90,91,3):
 for n in ('new_cradle','new_coins','new_cover0','new_cover1'):
  key='swing'+str(angle)+n;s=shapes[n].copy();s.rotate(App.Vector(),App.Vector(0,1,0),-angle);shapes[key]=s
  for other in fixed:
   if other!='WSMotor':pairs.append((key,other))
values=check_pairs(shapes,pairs,workers=4)
r['pairs']=len(pairs);r['hits']=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,values) if v.volume>.05]
# Direct positive coin-floor/cap capture at neutral in both axial directions.
cp=[]
for dy in (-1.,-.3,.3,1.,2.):
 key='coins-withdraw'+str(dy);s=shapes['new_coins'].copy();s.translate(App.Vector(0,dy,0));shapes[key]=s
 for other in ('new_cradle','new_cover0','new_cover1'):cp.append((key,other))
values=check_pairs(shapes,cp,workers=4);r['coin_axial_capture']=[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(cp,values)]
(OUT/'v7_screwfree_coin_probe.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
