import json,os
from pathlib import Path
import FreeCAD as A
import ballgen8_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR'])
d=A.openDocument(str(R/'Ball_v8.FCStd'));p=b.P(d.Params)
def bbox(s):
 q=s.BoundBox;return [q.XMin,q.XMax,q.YMin,q.YMax,q.ZMin,q.ZMax]
out={'ws_geom':b.ws_geom(p),'xt60_geom':b.xt60_geom(p),'bay':b.bay_geom(p),'bounds':{n:bbox(d.getObject(n).Shape)for n in ['BatteryCase','WSMotor','GXT60','GWSMotorKeeper','PendulumFrame','MainGear']},'params':{n:str(getattr(d.Params,n))for n in d.Params.PropertiesList if n.startswith(('ws_','motor_','xt60_','arm_'))},'case_dependencies':{'Shapes':[o.Name for o in d.BatteryCase.Shapes]}}
for n in ['BatteryCase','WSMotor','PendulumFrame','GXT60']:
 d.getObject(n).Shape.exportBrep(str(O/(n+'.brep')))
(O/'measure.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2),flush=True)
