import FreeCAD as A,Part,json
from pathlib import Path
O=Path(__file__).resolve().parent
r=json.loads((O/'audit.json').read_text())
for item,tag in zip(r['inputs'],['connected','compact','powered']):
 stats={}
 for n in ['actual-body-core','actual-core-intersection']:
  s=Part.Shape();s.importBrep(str(O/(tag+'-'+n+'.brep')))
  pts=[v.Point for v in s.Vertexes]
  stats[n]={'shape_type':s.ShapeType,'solid_count':len(s.Solids),'vertex_extents_mm':[min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts),min(p.z for p in pts),max(p.z for p in pts)],'volume_mm3':s.Volume}
 item['core_topology_details']=stats
 print(tag,stats)
( O/'audit.json').write_text(json.dumps(r,indent=2))
