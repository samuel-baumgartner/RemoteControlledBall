import os,json,sys
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
ROOT=Path(__file__).parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'));from parallel_collision import check_pairs
d=App.openDocument(str(ROOT/'validation_v7_screwfree/checkpoint/Ball_v7.FCStd'));p=bg.P(d.Params);r={}
sh={};pairs=[]
for n in ('PendulumFrameRaw','PendulumFrame','PendulumTrimmed','GCapFrameMounts','GMainThrustFork','GMainLatchHooks','GMainLatchSupport','GElectronicsTrays','GArmDriveCut','GArmSweep','GSledChannel','GCableRibs'):
 o=d.getObject(n)
 if o is None:r[n]={'missing':True};continue
 s=o.Shape;r[n]={'state':list(o.State),'status':o.getStatusString(),'valid':s.isValid(),'solids':[]}
 for i,q in enumerate(sorted(s.Solids,key=lambda x:x.Volume,reverse=True)):
  key=n+str(i);sh[key]=q;row={'key':key,'volume':q.Volume,'bounds':[q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax]};r[n]['solids'].append(row)
  if n=='PendulumFrameRaw':q.exportBrep(str(OUT/(key+'.brep')))
for n in ('GCapFrameMounts','GMainThrustFork','GMainLatchHooks','GMainLatchSupport'):
 for key in [k for k in sh if k.startswith(n)]:pairs.append((key,'PendulumTrimmed0'))
values=check_pairs(sh,pairs,workers=3);r['roots']=[{'a':a,'b':b,'volume':q.volume} for (a,b),q in zip(pairs,values)]
(OUT/'v7_screwfree_topology.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
