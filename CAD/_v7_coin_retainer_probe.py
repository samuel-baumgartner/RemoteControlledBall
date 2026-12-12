"""Validate six removable coin covers without rebuilding the native assembly."""
import os,sys,json,itertools
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
root=Path(__file__).resolve().parent;out=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'_v7_geometry_diagnostic.FCStd'));d.getObject('Params').stepdown_d=66.5;p=bg.P(d.getObject('Params'))
cradle=bg.case_outer(p).cut(bg.case_cavity(p)).fuse(bg.case_snap(p))
shapes={'cradle':cradle,'coins':bg.arm_coins(p)}
for i in range(6):shapes['cap'+str(i)]=bg.coin_retainer(p,i)
fixed=('PendulumFrameRaw','CapR','CapL','ShellRightJ','ShellLeftJ','GBoard_cnc','GBoard_steck','GBoard_stepdown','GArmPlateR','GSwitchA','GSwitchB','GCapScrews')
for n in fixed:
 o=d.getObject(n)
 if o:shapes[n]=bg.board_box(p,'stepdown') if n=='GBoard_stepdown' else o.Shape.copy()
pairs=list(itertools.combinations(('cradle','coins')+tuple('cap'+str(i) for i in range(6)),2))
for angle in (-90.,-75.,-72.,-45.,0.,45.,72.,75.,90.):
 for i in range(6):
  key='swing'+str(angle)+'cap'+str(i);shape=shapes['cap'+str(i)].copy();shape.rotate(App.Vector(),App.Vector(0,1,0),-angle);shapes[key]=shape
  for n in fixed:
   if n in shapes:pairs.append((key,n))
rs=check_pairs(shapes,pairs,workers=3)
report={'parts':{n:{'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume} for n,s in shapes.items() if n=='cradle' or n.startswith('cap')},'pairs':len(pairs),'hits':[{'a':a,'b':b,'volume':r.volume,'bounds':r.bounds} for (a,b),r in zip(pairs,rs) if r.volume>.05]}
(out/'v7_coin_retainer_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
