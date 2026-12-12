import os,sys,json
from pathlib import Path
import FreeCAD as A,Part,MeshPart,Mesh
R=Path(os.environ['RUN']);root=Path.cwd();sys.path.insert(0,str(root/'CAD/generator'));import ballgen9_practical as b
V=A.Vector;d=A.openDocument(str(root/'CAD/revision_practical_v9/candidate/Ball_v9.FCStd'));p=b.P(d.Params);native=d.PendulumFrame.Shape.copy();rot=A.Rotation(V(1,0,0),V(0,0,1));m=MeshPart.meshFromShape(Shape=native,LinearDeflection=.025,AngularDeflection=.12,Relative=False);m.transform(A.Placement(V(),rot).toMatrix());bb=m.BoundBox;fm=Mesh.Mesh(str(root/'CAD/revision_practical_v9/candidate/print_checks/PendulumFrame.stl')).BoundBox;tf=A.Placement(V(-bb.XMin+125-fm.XLength/2,-bb.YMin+105-fm.YLength/2,-bb.ZMin),rot);native.Placement=tf*native.Placement;rows=[]
for axis,vec in [('top',V(0,0,1)),('bottom',V(0,0,-1)),('front',V(0,-1,0)),('back',V(0,1,0))]:
 center=V(155,96.2285,82.9);tool=Part.makeCylinder(.65,60,center,vec);q=native.common(tool);rows.append(dict(approach=axis,center=list(center),diameter_mm=1.3,length_mm=60,native_common_mm3=q.Volume))
features=[]
for name,fn,release in [('CNC latch',b.sf_cnc_latch,1.4),('main motor fork',b.sf_main_fork,0)]:
 q=fn(p,release);q.Placement=tf*q.Placement;bb=q.BoundBox;features.append(dict(name=name,release_mm=release,print_bounds=[bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax],overlaps_wall_z=bb.ZMax>=82.6 and bb.ZMin<=138.6))
(R/'output/frame-tools.json').write_text(json.dumps(dict(tools=rows,feature_localization=features,scope='Four bounded60mm shaft approaches to measured wall grid channel; native only. Positive common rejects that approach. Support and alternate approaches not certified. CNC1.4 stroke localized; main fork nominal only since no stroke claimed here.'),indent=2));print('DONE',flush=True)
