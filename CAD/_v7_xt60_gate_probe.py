"""Targeted removable XT60 hanger-gate prototype against actual released V7."""
import os,sys,json,hashlib,ast
from pathlib import Path
import FreeCAD as App,Part,MeshPart
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen7_screwfree as bg,xt60_lower_gate_candidate as design
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);V=App.Vector;source=R/'validation_v7_screwfree/checkpoint_v4/Ball_v7.FCStd';d=App.openDocument(str(source));p=bg.P(d.Params);g=bg.xt60_geom(p);names=[]
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):names+=list(ast.literal_eval(node.value))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
ss={n:world(d.getObject(n))for n in names};normal=design.gate(g,p);released=design.gate(g,p,.3);ss['gate']=normal
report={'complete':False,'model_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256(Path(design.__file__).read_bytes()).hexdigest(),'dimensions':design.dimensions(g,p),'normal':{'valid':normal.isValid(),'solids':len(normal.Solids),'volume':normal.Volume},'released':{'valid':released.isValid(),'solids':len(released.Solids),'volume':released.Volume},'results':[],'issues':[]}
assert normal.isValid()and len(normal.Solids)==1 and normal.Volume>0
assert released.isValid()and len(released.Solids)==1 and released.Volume>0
pairs=[('gate',n)for n in names];meta=[{'kind':'nominal','blocker':n}for n in names]
def add(label,mover,fixed,positive=False):
 ss[label]=mover
 for n in fixed:pairs.append((label,n));meta.append({'kind':label,'blocker':n,'positive_required':positive})
for label,delta in [('X+',V(.5,0,0)),('X-',V(-.5,0,0)),('Y+',V(0,.5,0)),('Y-',V(0,-.5,0)),('Z+',V(0,0,.5)),('Z-',V(0,0,-.5))]:
 moved=normal.copy();moved.translate(delta);add('gate restraint '+label,moved,['PendulumFrame','GXT60'],True)
moved=ss['GXT60'].copy();moved.translate(V(0,0,-.5));add('plug downward capture',moved,['gate'],True)
for distance in[0,.2,.5,1,2,3,4,6,8,10]:
 moved=released.copy();moved.translate(V(0,-distance,0));add('released lateral '+str(distance),moved,[n for n in names if not n.startswith('Shell')])
for distance in[0,.5,1,2,5,10,20,40]:
 moved=released.copy();moved.translate(V(0,-10,-distance));add('released lowered '+str(distance),moved,[n for n in names if not n.startswith('Shell')])
results=check_pairs(ss,pairs,workers=2,log=lambda s:print(s,flush=True));groups={}
for m,x in zip(meta,results):
 row=dict(m,volume_mm3=x.volume,bounds=x.bounds);report['results'].append(row);groups.setdefault(m['kind'],[]).append(row)
for label,rows in groups.items():
 positive=rows[0].get('positive_required',False);hits=[x for x in rows if x['volume_mm3']>.001]
 if (positive and not hits)or(not positive and hits):report['issues'].append({'kind':label,'hits':hits,'positive_required':positive})
 print('GATE_GROUP',label,[(x['blocker'],x['volume_mm3'])for x in hits],flush=True)
for name,s in [('gate',normal),('released',released)]:s.exportBrep(str(O/(name+'.brep')))
mesh=MeshPart.meshFromShape(Shape=normal,LinearDeflection=.03,AngularDeflection=.1,Relative=False);bb=mesh.BoundBox;mesh.translate(-(bb.XMin+bb.XMax)/2,-(bb.YMin+bb.YMax)/2,-bb.ZMin);mesh.write(str(O/'XT60Gate_Zup.stl'))
report['complete']=len(results)==len(pairs);report['passed']=report['complete']and not report['issues'];(O/'v7_xt60_gate_prototype.json').write_text(json.dumps(report,indent=2));print('GATE_PASS',report['passed'],report['issues'],flush=True)
