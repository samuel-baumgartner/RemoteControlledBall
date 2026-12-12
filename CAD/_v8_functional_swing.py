"""Verify actual regenerated V8 weight-shift motion at both stops and mid-travel.

After fetching the primary GUI job, put its model at
CAD/functional_v8/Ball_v8_candidate.FCStd or Ball_v8.FCStd and run this remotely.
"""
import json
import os
from pathlib import Path
import sys
import FreeCAD as App

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
path=ROOT/'functional_v8'/'Ball_v8.FCStd'
if not path.exists():
    path=path.with_name('Ball_v8_candidate.FCStd')
d=App.openDocument(str(path))
p=d.getObject('Params')
moving=['WSMotor','BatteryCase','WSGearPrint','GCoins']
fixed=['PendulumFrame','ShellRightJ','ShellLeftJ','Battery','MainMotor','MainGear',
       'GArmGearR','GArmGearL','GBoard_cnc','GBoard_steck','GBoard_stepdown',
       'GArmLidR','GArmLidL','CapR','CapL','GArmPlateR']
report=[]
for angle in (-float(p.swing_max_neg),-45,0,45,float(p.swing_max)):
    p.swing=angle
    d.recompute()
    bad=[o.Name for o in d.Objects if any(k in o.State for k in ('Error','Invalid'))]
    if bad:
        raise RuntimeError('Failed recompute '+str(bad))
    shapes={n:d.getObject(n).Shape.copy() for n in moving+fixed}
    pairs=[(a,b) for a in moving for b in fixed]
    result=check_pairs(shapes,pairs,workers=3)
    hits=[{'pair':pair,'volume':r.volume,'bounds':r.bounds} for pair,r in zip(pairs,result) if r.volume>0.05]
    item={'angle':angle,'hits':hits,'cradle_rotation':d.getObject('BatteryCase').Placement.Rotation.Angle,
          'motor_center':list(d.getObject('WSMotor').Shape.CenterOfMass)}
    report.append(item)
    print('WS',json.dumps(item),flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'v8_swing_report.json').write_text(json.dumps(report,indent=2))
if any(x['hits'] for x in report):
    raise RuntimeError('Unresolved weight-shift collision; see report')
