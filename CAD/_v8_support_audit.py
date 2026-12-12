import json,os,sys
from pathlib import Path
import FreeCAD as App
import Part
import ballgen8_functional as bg
r=Path(__file__).parent;d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
frame=d.PendulumFrame.Shape
report={'frame_solids':len(frame.Solids),'frame_valid':frame.isValid(),'rails':[],'stop':[]}
b=bg.board(p,'stepdown');u0,u1,v0,v1=bg.ends(b);ua=u0-p.board_fit-p.tray_wall;ub=u1+p.board_fit+p.tray_wall
for sign in [-1,1]:
 rail,details=bg.rail_u(p,b,sign,ua,ub,sign<0)
 rail=bg.placed(rail,b['th']);remaining=rail.common(frame)
 row={'sign':sign,'original_volume':rail.Volume,'remaining_volume':remaining.Volume,'remaining_solids':len(remaining.Solids),'bounds':str(remaining.BoundBox)}
 print('RAIL',row,flush=True);report['rails'].append(row)
 # Closed +X end retains the board after insertion from -X.
 end=rail.common(Part.makeBox(ub-u1-p.board_fit+0.02,200,200,App.Vector(u1+p.board_fit-.01,-100,-100)))
 retained=end.common(frame)
 row={'sign':sign,'original_stop_volume':end.Volume,'remaining_stop_volume':retained.Volume}
 print('CLOSED_STOP',row,flush=True);report['stop'].append(row)
# Dense actual-solid sweep; placements match the separately verified Motion expressions.
sys.path.insert(0,str(r/'tools'))
from parallel_collision import check_pairs
moving=['BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL','GWSGrub']
fixed=['PendulumFrame','ShellRightJ','ShellLeftJ','Battery','MainMotor','MainGear','GArmGearR','GArmGearL','CapR','CapL','GArmLidR','GArmLidL','GArmPlateR','SideMotorR','SideMotorL','GSwitchA','GSwitchB','GBoard_steck','GBoard_cnc','GBoard_stepdown']
sh={n:d.getObject(n).Shape.copy() for n in fixed};pairs=[]
for angle in range(-90,91,3):
 for n in moving:
  if n in ['WSGearPrint','GWSGrub']:
   continue # Their changing self spin is covered in actual Motion tests.
  key=f'{n}@{angle}';sh[key]=bg.ry(d.getObject(n).Shape,angle);pairs +=[(key,k) for k in fixed]
rr=check_pairs(sh,pairs,workers=3)
report['dense_hits']=[{'pair':pair,'volume':x.volume,'bounds':x.bounds} for pair,x in zip(pairs,rr) if x.volume>.05]
print('DENSE_HITS',json.dumps(report['dense_hits']),flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'v8_support_audit.json').write_text(json.dumps(report,indent=2))
