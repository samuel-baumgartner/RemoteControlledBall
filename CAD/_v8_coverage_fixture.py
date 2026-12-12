import os,sys,json
from pathlib import Path
import FreeCAD as App
import Part
import ballgen8_functional as bg
r=Path(__file__).parent;out=Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0,str(r/'tools'))
import parallel_collision as collision
d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'))
a=bg.ry(d.BatteryCase.Shape,-90)
b=Part.Shape();b.importBrep(str(r/'functional_v8'/'repaired_sweep.brep'))
a.exportBrep(str(out/'case_minus90.brep'));b.exportBrep(str(out/'envelope.brep'))
for n,s in [('case',a),('envelope',b)]:print('INPUT',n,'vol',s.Volume,'placement',s.Placement,'bounds',s.BoundBox,'valid',s.isValid(),flush=True)
print('RAW_DISTANCE',a.distToShape(b)[0],flush=True)
print('RAW_COMMON',a.common(b).Volume,flush=True)
print('RAW_MISSING',a.cut(b).Volume,flush=True)
x,y=collision._crop_overlap_region(a,b)
for n,s in [('case',x),('envelope',y)]:print('CROPPED',n,'vol',s.Volume,'placement',s.Placement,'bounds',s.BoundBox,'valid',s.isValid(),flush=True)
print('CROPPED_DISTANCE',x.distToShape(y)[0],flush=True)
print('CROPPED_COMMON',x.common(y).Volume,flush=True)
print('HELPER',collision.check_pairs({'case':a,'envelope':b},[('case','envelope')],workers=1),flush=True)
