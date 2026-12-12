"""Read-only audit of the saved V7 assembly, using isolated collision workers."""
import os, sys, json, itertools
from pathlib import Path
import FreeCAD as App
sys.path.insert(0,str(Path(__file__).resolve().parent/'tools'))
from parallel_collision import check_pairs
root=Path(__file__).resolve().parent
out=Path(os.environ['REMOTE_OUTPUT_DIR'])
d=App.openDocument(str(root/'Ball_v7.FCStd'))
names=['PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GAxleClampR','GAxleClampL','SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins']
sh={n:d.getObject(n).Shape.copy() for n in names if d.getObject(n)}
report={'parts':{n:{'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]} for n,s in sh.items()}}
(out/'v7_audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
pairs=list(itertools.combinations(sh,2))
rs=check_pairs(sh,pairs,workers=4)
report['overlaps']=[{'a':a,'b':b,'volume':r.volume,'bounds':r.bounds} for (a,b),r in zip(pairs,rs) if r.volume>0.05]
report['pair_count']=len(pairs)
(out/'v7_audit.json').write_text(json.dumps(report,indent=2))
print('OVERLAPS',json.dumps(report['overlaps']),flush=True)
