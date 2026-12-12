import os,sys,json,gzip
from pathlib import Path
import FreeCAD as A,Part
R=Path(os.environ['RUN']);root=Path.cwd();sys.path[:0]=[str(root/'CAD/generator')];import ballgen9_practical as b
V=A.Vector;doc=A.openDocument(str(root/'CAD/revision_practical_v9/candidate/Ball_v9.FCStd'));p=b.P(doc.Params);meta=json.loads((R/'output/flexure-native.json').read_text());B=R.parent/'slicer-validation-20261105T214840Z';report={}
def prism(poly,lo,hi):
 def wire(ring):return Part.makePolygon([V(x,y,lo) for x,y in ring])
 q=Part.Face(wire(poly['coordinates'][0])).extrude(V(0,0,hi-lo))
 for ring in poly['coordinates'][1:]:q=q.cut(Part.Face(wire(ring)).extrude(V(0,0,hi-lo)))
 return q
for name,fn,up,steps in [('GArmPlateR',b.practical_sun_leaves,V(0,1,0),[0,.4,.6,.8]),('BatteryCase',b.integral_ws_top_latches,V(0,-1,0),[0,.8,3.2])]:
 gs=json.loads(gzip.decompress((B/'output'/f'{name}_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_support-slabs.json.gz').read_bytes()));rot=A.Rotation(up,V(0,0,1));trans=A.Placement(V(*meta[name]['print_translation']),rot);ss=[]
 for g in gs:
  if g['polygon']['type']!='Polygon':raise ValueError('unexpected multipolygon')
  q=prism(g['polygon'],g['z']-g['height'],g['z']);ss.append((g,q))
 out={'states':[],'pad_tools':[]};report[name]=out
 for release in steps:
  leaf=fn(p,release);leaf.Placement=trans*leaf.Placement;rows=[]
  for g,q in ss:
   if not leaf.BoundBox.intersect(q.BoundBox):continue
   v=leaf.common(q).Volume
   if v>1e-6:rows.append(dict(component=g['component'],z=[g['z']-g['height'],g['z']],common_mm3=v,bounds=[q.BoundBox.XMin,q.BoundBox.YMin,q.BoundBox.XMax,q.BoundBox.YMax]))
  out['states'].append(dict(release=release,exact_support_common_mm3=sum(x['common_mm3'] for x in rows),rows=rows));print(name,release,out['states'][-1]['exact_support_common_mm3'],flush=True)
 if name=='GArmPlateR':
  g=b.ws_geom(p);native=doc.getObject(name).Shape;fixed=native.cut(fn(p,0));fixed.Placement=trans*fixed.Placement
  for sg in [-1,1]:
   # Pad is pushed outward from its inward face; evaluate access to broad pad back face at x=4.1, not a pulling ray from outside.
   pad=V(sg*4.1,g['gy1']+7.,0);direction=V(sg,0,0);tool=Part.makeCylinder(.65,60,pad-direction*60,direction);tool.Placement=trans*tool.Placement
   rows=[dict(component=g['component'],common_mm3=tool.common(q).Volume) for g,q in ss if tool.BoundBox.intersect(q.BoundBox)];out['pad_tools'].append(dict(side=sg,local_contact=list(pad),diameter=1.3,length=60,fixed_common_mm3=tool.common(fixed).Volume,support_common_mm3=sum(x['common_mm3'] for x in rows),support_rows=[x for x in rows if x['common_mm3']>1e-6],note='Straight radial push from opposite side; nonzero common rejects this approach only. Inherited service corridor may be angled.'))
 (R/'output/exact-contact.json').write_text(json.dumps(report,indent=2))
print('DONE',flush=True)
