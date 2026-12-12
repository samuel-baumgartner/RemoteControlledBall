import os,sys,json
sys.path.insert(0,os.environ['PYTHONHOME']+'/lib')
import FreeCAD as A
from pathlib import Path
out=Path('outputs/newton-bootstrap');d=A.openDocument(str(out/'input/Ball_v8_spatial_elbows.FCStd'))
r=[]
for o in d.Objects:
 if o.TypeId in ['App::Part','App::DocumentObjectGroup'] or hasattr(o,'Shape') and o.Shape.Solids:
  r.append(dict(name=o.Name,type=o.TypeId,group=[x.Name for x in getattr(o,'Group',[])],parents=[x.Name for x in o.InList],volume=o.Shape.Volume if hasattr(o,'Shape') else None,expr=str(o.ExpressionEngine),placement=str(o.Placement) if hasattr(o,'Placement') else None))
(out/'inventory.json').write_text(json.dumps(r,indent=2))
for n in ['Params','Motion']:
 o=d.getObject(n);(out/(n+'.json')).write_text(json.dumps({p:str(getattr(o,p)) for p in o.PropertiesList},indent=2))
print('INSPECTED',len(r))
