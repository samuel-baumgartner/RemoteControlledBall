from apply_motors import *
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'));r={}
for n in ['GElbowR','GElbowL']:
 r[n]=[]
 for i,s in enumerate(world(d.getObject(n)).Solids):
  b=s.BoundBox
  r[n].append(dict(index=i,volume_mm3=s.Volume,bounds_mm=[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax],dimensions_mm=[b.XLength,b.YLength,b.ZLength],faces=len(s.Faces),surface_types=sorted(set(type(f.Surface).__name__ for f in s.Faces))))
(ROOT/'compound-motor-inventory.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
