import os,sys,json,itertools
from pathlib import Path
import FreeCAD as App
import Part
sys.path.insert(0,str(Path(__file__).parent/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(Path(__file__).parent/'Ball_v8.FCStd'))
p=d.getObject('Params')
print('PARAMS',[(n,str(getattr(p,n))) for n in p.PropertiesList if any(k in n for k in ['angle','swing','bearing','shaft','arm_gear','arm_motor','arm_axis','ring_','pinion'])],flush=True)
vis=[]
for o in d.Objects:
 if hasattr(o,'Shape') and getattr(o,'Visibility',False):
  s=o.Shape
  b=s.BoundBox
  print('SHAPE',o.Name,'solids',len(s.Solids),'valid',s.isValid(),'vol',s.Volume,'bb',b,'expr',o.ExpressionEngine,flush=True)
  if o.Name not in ['Pendulum','ShellAssembly']:vis.append(o.Name)
print('VISIBLE',vis,flush=True)
for a,b in [('GArmGearR','GSideExtR'),('GSideExtR','GArmR'),('GArmPinionR','SideMotorR'),('MainGear','MainMotor'),('GPoleAdapterR','ShellRightJ')]:
 x,y=d.getObject(a),d.getObject(b)
 if x and y:print('INTERFACE',a,b,'gap',x.Shape.distToShape(y.Shape)[0],flush=True)
sh={n:d.getObject(n).Shape.copy() for n in vis}
pairs=list(itertools.combinations(vis,2))
r=check_pairs(sh,pairs,workers=4)
report=[dict(pair=pair,volume=x.volume,bounds=x.bounds) for pair,x in zip(pairs,r) if x.volume>0.05]
print('HITS',json.dumps(report),flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'v8_probe.json').write_text(json.dumps(report,indent=2))
