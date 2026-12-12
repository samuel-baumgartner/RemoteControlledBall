import FreeCAD as A,Part,sys,json,traceback,hashlib
from pathlib import Path
from apply_motors import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
src=ROOT.parent/'cnc-shield-spacing/Ball_v8_spatial_elbows_connected.FCStd'
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'));old=A.openDocument(str(src))
r={'passed':False};shapes={};pairs=[]
names=json.load(open(ROOT/'physical-names.json'))
try:
 allowed={(n,'Shape') for n in ['PendulumFrame','GArmLidR','GArmLidL']}
 r['preservation_errors']=compare(d,snapshot(old),allowed);assert not r['preservation_errors']
 r['idempotent']=apply(d)=={'already_applied':True}
 for n in names:shapes[n]=world(d.getObject(n))
 for n in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL']:
  shapes[n+'-added']=shapes[n].cut(world(old.getObject(n)))
  if shapes[n+'-added'].Volume<1e-7:continue
  for target in names:
   if target!=n:pairs.append((n+'-added',target))
 for m in MOTORS:
  for n in names:
   if n!=m:pairs.append((m,n))
 results=check_pairs(shapes,pairs,workers=6,pair_timeout=120)
 r['seated_or_added_collisions']=[dict(pair=p,mm3=v.volume) for p,v in zip(pairs,results) if v.volume>1e-5]
 r['topology']={n:dict(valid=d.getObject(n).Shape.isValid(),solids=len(d.getObject(n).Shape.Solids)) for n in ['PendulumFrame','BatteryCase','GArmLidR','GArmLidL']}
 r['passed']=not r['seated_or_added_collisions']
except Exception:r['exception']=traceback.format_exc()
(ROOT/'validation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2),flush=True)
