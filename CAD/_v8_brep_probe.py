from pathlib import Path
import FreeCAD as App
import Part
import ballgen8_functional as bg
r=Path(__file__).parent
s=Part.Shape();s.importBrep(str(r/'functional_v8'/'repaired_sweep.brep'))
c=Part.Shape();c.importBrepFromString(s.exportBrepToString())
for n,v in [('file',s),('string',c)]:print('BREP',n,v.Volume,v.Placement,v.BoundBox,'null',v.isNull(),flush=True)
d=App.newDocument('Probe')
for n,v in [('file',s),('string',c)]:
 if not v.Placement.isIdentity():v=Part.makeCompound([v])
 o=d.addObject('Part::Feature',n);o.Shape=v
 print('FEATURE',n,o.Shape.Volume,o.Placement,o.Shape.BoundBox,flush=True)
d2=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'))
a=bg.ry(d2.BatteryCase.Shape,-90)
print('SERIAL_COVERAGE',a.Volume,'dist',a.distToShape(c)[0],'common',a.common(c).Volume,'missing',a.cut(c).Volume,flush=True)
