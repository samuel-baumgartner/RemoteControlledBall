import os,sys,json
from pathlib import Path
import FreeCAD as A,Part,MeshPart
root=Path.cwd();R=Path(os.environ['RUN']);sys.path[:0]=[str(root/'CAD/generator'),str(root/'CAD')]
import ballgen9_practical as b
V=A.Vector;doc=A.openDocument(str(root/'CAD/revision_practical_v9/candidate/Ball_v9.FCStd'));p=b.P(doc.Params)
manifest=json.loads((root/'CAD/revision_practical_v9/candidate/print_checks/manifest.json').read_text());out={}
def bounds(s):
 bb=s.BoundBox;return [bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax]
for name,fn,steps in [('GArmPlateR',b.practical_sun_leaves,[0,.2,.4,.6,.8]),('BatteryCase',b.integral_ws_top_latches,[0,.8,1.6,2.4,3.2])]:
 obj=doc.getObject(name);native=obj.Shape.copy();leaf=fn(p,0);common=native.common(leaf).Volume
 row=dict(native_bounds=bounds(native),leaf_bounds=bounds(leaf),leaf_volume=leaf.Volume,nominal_leaf_common=common,placement=str(obj.Placement),states=[]);out[name]=row
 assert abs(common-leaf.Volume)<.001,(name,row)
 base=native.cut(leaf);entry=next(x for x in manifest['parts'] if x['part']==name);rot=A.Rotation(V(*entry['orientation_up']),V(0,0,1))
 # Frozen export uses local shape, rotate then subtract nominal mesh minimum.
 nm=MeshPart.meshFromShape(Shape=native,LinearDeflection=.025,AngularDeflection=.12,Relative=False);nm.transform(A.Placement(V(),rot).toMatrix());bb=nm.BoundBox;off=V(-bb.XMin,-bb.YMin,-bb.ZMin)
 frozen=__import__('Mesh').Mesh(str(root/'CAD/revision_practical_v9/candidate/print_checks'/f'{name}.stl'));fb=frozen.BoundBox
 shift=V(125-fb.XLength/2,105-fb.YLength/2,0);trans=A.Placement(off+shift,rot).toMatrix();row['print_translation']=list(off+shift)
 for release in steps:
  ll=fn(p,release);q=base.fuse(ll);state=dict(release=release,valid=q.isValid(),leaf_volume=ll.Volume,leaf_into_static_mm3=ll.common(base).Volume,volume=q.Volume)
  for tag,ss in [('leaves',ll),('part',q)]:
   mesh=MeshPart.meshFromShape(Shape=ss,LinearDeflection=.025,AngularDeflection=.12,Relative=False);mesh.transform(trans);mesh.write(str(R/'output'/f'{name}-{release:g}-{tag}.stl'))
  row['states'].append(state)
 (R/'output/flexure-native.json').write_text(json.dumps(out,indent=2))
print('DONE',flush=True)
