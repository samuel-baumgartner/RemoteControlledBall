from build import *
from apply_compact import NAMES,neutral
manifest={}
for phase,path in [('previous',ROOT/'input/powered-accepted.FCStd'),('compact',ROOT/'Ball_v8_spatial_elbows_compact.FCStd')]:
 d=A.openDocument(str(path));out=ROOT/'delta'/phase;out.mkdir(parents=True,exist_ok=True)
 for name in NAMES:
  p=out/(name+'.brep');neutral(d.getObject(name)).exportBrep(str(p));manifest[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
 if phase=='previous':
  interface={'types':{n:d.getObject(n).TypeId for n in NAMES},'expressions':{n:list(d.getObject(n).ExpressionEngine) for n in NAMES},'joint_geometry':{p:str(getattr(d.Motion,p)) for p in ['Joint1PivotR','Joint1PivotL','Joint2PivotR','Joint2PivotL','Joint1AxisR','Joint1AxisL']}}
  (ROOT/'delta/interface.json').write_text(json.dumps(interface,indent=2))
 A.closeDocument(d.Name)
(ROOT/'delta/files.json').write_text(json.dumps(manifest,indent=2))
