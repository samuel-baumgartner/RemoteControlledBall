"""Save/reopen/idempotence for a LOCAL CARRIER TEST ONLY, not a motor repack delta."""
import FreeCAD as A,Part,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SPEC='shaft-face-carrier-prototype-v1'
def apply(document):
 existing=document.getObject('MotorCarrierPrototype')
 if existing:
  assert existing.Label==SPEC
  return {'already_applied':True}
 assert not document.Objects,'Prototype operates only on a new empty scratch document'
 group=document.addObject('App::Part','MotorCarrierPrototype');group.Label=SPEC
 for name,filename in [('Carrier','carrier-prototype-carrier.brep'),('StockMotor','carrier-prototype-motor.brep')]:
  s=Part.Shape();s.importBrep(str(ROOT/filename));o=document.addObject('PartDesign::Feature',name);o.Shape=s;group.addObject(o)
 document.recompute()
 return {'already_applied':False}
if __name__=='__main__':
 d=A.newDocument('LocalCarrierPrototype');apply(d);before={n:d.getObject(n).Shape.copy() for n in ['Carrier','StockMotor']}
 assert apply(d)['already_applied'];out=ROOT/'scratch-carrier-prototype.FCStd';d.saveAs(str(out));A.closeDocument(d.Name)
 d=A.openDocument(str(out));errors=[]
 for n,s in before.items():
  t=d.getObject(n).Shape
  if not t.isValid() or len(t.Solids)!=1 or abs(t.Volume-s.Volume)>1e-6 or s.cut(t).Volume+t.cut(s).Volume>1e-6:errors.append(n)
 assert apply(d)['already_applied']
 report={'passed_local_document_checks':not errors,'save_reopen_errors':errors,'idempotent':True,'minimum_seated_surface_gap_mm':d.Carrier.Shape.distToShape(d.StockMotor.Shape)[0],'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'integrated_repack_accepted':False}
 (ROOT/'prototype-document.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
