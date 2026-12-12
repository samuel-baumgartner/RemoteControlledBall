"""Tiny isolated preflight of actual leaf gap and cassette mesh after topology fix."""
import os,sys,json
from pathlib import Path
import FreeCAD as A,Part,MeshPart
import ballgen7_simple as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v7.FCStd'));p=d.Params
for n,v in [('trim_x',-36.443359375),('trim_z',-67.9),('trim_y0',-27.),('trim_coin_count',26),('trim_index',1),('trim_coin_diameter',21.05),('trim_coin_thickness',1.65),('trim_coin_mass_g',4.)]:
 if n not in p.PropertiesList:p.addProperty('App::PropertyInteger'if n in('trim_coin_count','trim_index')else'App::PropertyFloat',n,'Balance trim')
 setattr(p,n,v)
pp=b.P(p);s=b.simple_trim_cassette(pp);assert s.isValid()and len(s.Solids)==1
tool=Part.makeCylinder(.65,120.,V(b.trim_center(pp)-13.4,-80.,float(p.trim_z)),V(0,1,0));rr=check_pairs({'tool':tool,'case':s},[('tool','case')],workers=1);assert rr[0].volume<.001
s.Placement=A.Placement(V(),A.Rotation(V(1,0,0),-90)).multiply(s.Placement);s.translate(V(0,0,-s.BoundBox.ZMin));m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False);m.translate(0,0,-m.BoundBox.ZMin);m.write(str(O/'GTrimCassette.stl'))
(O/'gap_preflight.json').write_text(json.dumps({'ready':True,'generator_sha256':b._GENERATOR_REVISION,'gap_mm':1.6,'tool_diameter_mm':1.3,'common_mm3':rr[0].volume},indent=2))
