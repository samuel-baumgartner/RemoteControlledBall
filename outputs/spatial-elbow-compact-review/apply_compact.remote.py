"""Elbow-only, placement-preserving delta. Run inside FreeCAD Python.
apply(document) is idempotent and never restores frame, shield, or motor bodies.
"""
import FreeCAD as A, Part
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PREFIXES=['GArmLink{side}','GArm{side}','Cord_root_steel_shaft_{side}','Cord_root_extension_{side}','Cord_front_shaft_screw_{side}','Cord_shaft_bearing_{side}','Cord_shaft_cap_{side}','Cord_shaft_cap_bolt__1_{side}','Cord_shaft_cap_bolt_1_{side}']
PREFIXES += ['Cord_root_p_shoe_{side}','Cord_root_p_screw_{side}']
for sg in ['p','m']:
 PREFIXES += ['Cord_root_'+sg+'_incoming_{side}','Cord_motor_root_'+sg+'_contact_{side}','Cord_motor_root_'+sg+'_shoe_{side}','Cord_motor_root_'+sg+'_screw_{side}']
 for guide in ['first','turn']:
  for part in ['wheel','bearing','pin','inner_spacer_plus','inner_spacer_minus','retainer']:
   PREFIXES.append('Cord_root_'+sg+'_'+guide+'_'+part+'_{side}')
NAMES=[n.format(side=s) for s in ['R','L'] for n in PREFIXES]
def neutral(o):
 z=o.Shape.copy();z.Placement=A.Placement();return z
def digest(z):return hashlib.sha256(z.exportBrepToString().encode()).hexdigest()
def snapshot(d):
 result={}
 for o in d.Objects:
  props={p:str(getattr(o,p)) for p in o.PropertiesList if (o.getGroupOfProperty(p) not in ['Base','Object Style'] or o.Name in ['CncShieldDelta','Motion']) and not p.startswith('_') and p not in ['Shape','Placement','ExpressionEngine','ShapeMaterial']}
  result[o.Name]={'placement':list(o.Placement.toMatrix().A) if hasattr(o,'Placement') else None,'expressions':list(o.ExpressionEngine),'parent':o.getParentGeoFeatureGroup().Name if hasattr(o,'getParentGeoFeatureGroup') and o.getParentGeoFeatureGroup() else None,'properties':props}
  if hasattr(o,'Shape') and o.Name not in NAMES:result[o.Name]['neutral_brep_sha256']=digest(neutral(o))
 return result
def equivalent(a,b):
 if abs(a.Volume-b.Volume)>1e-5:return False
 # Full solid symmetric difference detects translated/mirrored internal geometry.
 return a.cut(b).Volume+b.cut(a).Volume<1e-5
def apply(document):
 interface=json.loads((ROOT/'delta/interface.json').read_text())
 for p,v in interface['joint_geometry'].items():assert str(getattr(document.Motion,p))==v,('joint interface',p)
 for n,ex in interface['expressions'].items():assert [list(x) for x in document.getObject(n).ExpressionEngine]==ex,('drive expression interface',n)
 before=snapshot(document)
 manifest=json.loads((ROOT/'delta/files.json').read_text())
 def load(phase,name):
  path=ROOT/'delta'/phase/(name+'.brep')
  assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest[str(path.relative_to(ROOT))],('delta integrity',name)
  z=Part.Shape();z.read(str(path));return z
 sources={name:load('compact',name) for name in NAMES}
 priors={name:load('previous',name) for name in NAMES}
 transaction=False
 try:
  for name in NAMES:
   target=document.getObject(name);source=sources[name];prior=priors[name]
   assert target is not None,name
   assert target.TypeId==interface['types'][name],(name,'unexpected feature interface')
   assert target.getParentGeoFeatureGroup()==document.Pendulum,(name,'unexpected parent')
   z=neutral(target)
   assert (digest(z) in [digest(prior),digest(source)]) or equivalent(z,prior) or equivalent(z,source),(name,'stale/unexpected interface geometry')
  document.openTransaction('Compact elbow delta');transaction=True
  for name in NAMES:
   target=document.getObject(name);source=sources[name]
   z=source.copy();z.Placement=target.Placement;target.Shape=z
   target.recompute()
   assert digest(neutral(target))==digest(source) or equivalent(neutral(target),source),(name,'replacement did not persist')
  after=snapshot(document)
  errors={n:{k:[v,after[n].get(k)] for k,v in row.items() if v!=after[n].get(k)} for n,row in before.items() if row!=after[n]};assert not errors,errors
 except Exception:
  if transaction:document.abortTransaction()
  raise
 else:document.commitTransaction()
 return {'passed':True,'changed_shape_objects':NAMES,'preserved_snapshot':before,'preservation':'Exact neutral BREP SHA256 for all unowned shapes, all placements/expressions/parents/user properties including Motion and CncShieldDelta Specification/PrintOrientation; object-only recompute'}
