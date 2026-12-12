import os,sys,json,gzip
from pathlib import Path
import FreeCAD as A,Part
R=Path(os.environ['RUN']);root=Path.cwd();sys.path.insert(0,str(root/'CAD/generator'));import ballgen9_practical as b
V=A.Vector;d=A.openDocument(str(root/'CAD/revision_practical_v9/candidate/Ball_v9.FCStd'));p=b.P(d.Params);g=b.ws_geom(p);meta=json.loads((R/'output/flexure-native.json').read_text())['GArmPlateR'];tf=A.Placement(V(*meta['print_translation']),A.Rotation(V(0,1,0),V(0,0,1)));native=d.GArmPlateR.Shape;fixed=native.cut(b.practical_sun_leaves(p,0));out=[]
# Tool travels along native Z from outside the 5mm leaf width, contacts its inner radial edge, then follows that edge outward. Quadratic leaf shear is flat at this pad Y, so edge moves exactly release.
for sg in [-1,1]:
 rows=[]
 for release in [0,.4,.8]:
  x=sg*(4.1+release-.65-.01);tool=Part.makeCylinder(.65,60,V(x,g['gy1']+7.,0),V(0,0,1));leaf=b.practical_sun_leaves(p,release);rows.append(dict(release=release,fixed_common_mm3=tool.common(fixed).Volume,deformed_leaf_common_mm3=tool.common(leaf).Volume,pad_contact_gap_mm=.01))
 # Capsule sweep of tool shaft across full .8mm stroke, for support/fixed clearance. Surface contact reached by .01mm closure only.
 x0=sg*(4.1-.65-.01);x1=x0+sg*.8;y=g['gy1']+7.;sweep=Part.makeCylinder(.65,60,V(x0,y,0),V(0,0,1)).fuse(Part.makeCylinder(.65,60,V(x1,y,0),V(0,0,1))).fuse(Part.makeBox(abs(x1-x0),1.3,60,V(min(x0,x1),y-.65,0)));fcommon=sweep.common(fixed).Volume;sweep.Placement=tf*sweep.Placement;hits=[]
 gs=json.loads(gzip.decompress((R.parent/'slicer-validation-20261105T214840Z/output/GArmPlateR_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_support-slabs.json.gz').read_bytes()))
 for gg in gs:
  lo=gg['z']-gg['height'];hi=gg['z']
  if hi<sweep.BoundBox.ZMin or lo>sweep.BoundBox.ZMax:continue
  rings=gg['polygon']['coordinates'];q=Part.Face(Part.makePolygon([V(x,y,lo)for x,y in rings[0]])).extrude(V(0,0,hi-lo))
  if sweep.BoundBox.intersect(q.BoundBox):
   v=sweep.common(q).Volume
   if v>1e-6:hits.append(dict(component=gg['component'],common_mm3=v))
 out.append(dict(side=sg,rows=rows,full_tool_sweep_fixed_common_mm3=fcommon,support_hits=hits,shaft_length_mm=60,diameter_mm=1.3,contact='Inner radial pad edge at native Y=gy1+7, Z=0; native +Z shaft approach. 0.01mm nominal gap closes at contact. Pad shear t=1 throughout contact.'))
(R/'output/pad-corridors.json').write_text(json.dumps(out,indent=2));print('DONE',flush=True)
