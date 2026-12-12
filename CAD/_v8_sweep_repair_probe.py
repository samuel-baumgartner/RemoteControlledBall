import os,time,json
from pathlib import Path
import FreeCAD as App
import ballgen8_functional as bg
r=Path(__file__).parent;d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
start=time.monotonic();s=bg.arm_sweep(p)
print('REPAIRED_SWEEP',time.monotonic()-start,s.Volume,len(s.Solids),s.isValid(),flush=True)
report=[]
for angle in [-90,-75,-60,0,60,75,90]:
 row={'angle':angle}
 for n in ['BatteryCase','GCoins','GCoinRetainerR','GCoinRetainerL']:
  shape=bg.ry(d.getObject(n).Shape,angle);row[n]=shape.cut(s).Volume
 print('COVERAGE',row,flush=True);report.append(row)
s.exportBrep(str(Path(os.environ['REMOTE_OUTPUT_DIR'],'repaired_sweep.brep')))
Path(os.environ['REMOTE_OUTPUT_DIR'],'repaired_sweep_coverage.json').write_text(json.dumps(report,indent=2))
