"""Prove actual side motor+pinion insertion, rather than assume a bare-motor path."""
import os,sys,json
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
d=App.openDocument(str(R/'validation_v7_screwfree/presentation/Ball_v7.FCStd'));sh={'frame':d.PendulumFrame.Shape.copy()};pairs=[]
for side,sign in (('R',1),('L',-1)):
 for distance in (0.,.5,1.,2.,3.,5.,8.,12.,20.,35.,47.,50.,53.,60.,80.):
  for mode in ('module_top','pinion_axial'):
   key=side+mode+str(distance)
   if mode=='module_top':s=Part.makeCompound([d.getObject(n+side).Shape.copy() for n in ('SideMotor','GArmPinion')]);s.translate(App.Vector(0,0,distance))
   else:s=d.getObject('GArmPinion'+side).Shape.copy();s.translate(App.Vector(sign*distance,0,0))
   sh[key]=s;pairs.append((key,'frame'))
rs=check_pairs(sh,pairs,workers=3);r={'ready':False,'pairs':len(pairs),'results':[{'a':a,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,rs)]};r['ready']=all(any(all(row['volume']<.01 for row in r['results'] if row['a'].startswith(side+mode)) for mode in ('module_top','pinion_axial')) for side in ('R','L'));(O/'side_entry.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
