"""Fast actual-component design probe; never modifies or saves native Shapes."""
import os,sys,json,ast,itertools
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v8.FCStd'));d.Params.side_winder_x=43.;d.Params.side_winder_length=19.;d.Params.main_winder_x=60.7;d.Params.main_winder_y0=-3.;d.Params.main_winder_y1=9.;p=b.P(d.Params);names=set()
for node in ast.parse((R/'_v8_practical.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):names.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
sh={n:world(n)for n in names};sh['PendulumFrame']=sh['PendulumFrame'].cut(world('GCapMounts')).fuse(b.simple_cap_mounts(p)).cut(b.simple_cap_window_tools(p)).cut(b._practical_previous_stub(p)).fuse(b.stub(p));sh['Sun']=b.fixed_gear(p);sh['CapTabsR']=b.simple_cap_tabs(p,1);sh['CapTabsL']=b.simple_cap_tabs(p,-1);sh['NewPosts']=b.simple_cap_mounts(p);sh['CapR']=sh['CapR'].cut(world('GCapTabsR')).fuse(sh['CapTabsR']);sh['CapL']=sh['CapL'].cut(world('GCapTabsL')).fuse(sh['CapTabsL']);pairs=[]
for n in('Sun','CapTabsR','CapTabsL'):
 for k in names-{'GArmPlateR','CapR','CapL'}:pairs.append((n,k))
for n,q in zip(('R','L','Main'),b.simple_winder_parts(p)):
 sh['Coil'+n]=q
 for k in names-{'PendulumFrame'}:pairs.append(('Coil'+n,k))
pairs.extend((a,bn)for a in('CapTabsR','CapTabsL','Sun')for bn in('CoilR','CoilL','CoilMain'))
pairs.extend(('PendulumFrame',n)for n in names-{'PendulumFrame','CapR','CapL'})
for side in('R','L'):
 print('MOTOR_BOUND',side,str(sh['SideMotor'+side].BoundBox),flush=True)
 for z in(0.,.2,1.,2.,4.,8.,12.,20.,30.,40.,60.,85.):
  q=sh['SideMotor'+side].copy();q.translate(V(0,0,z));key='MotorEntry'+side+str(z);sh[key]=q;pairs.extend((key,n)for n in('NewPosts','CoilR','CoilL','CoilMain'))
pairs.extend(itertools.combinations(('CoilR','CoilL','CoilMain'),2))
for side in('R','L'):
 for z in(0.,.2,1.,2.,4.,8.,12.,20.,30.,40.,50.,60.,70.,85.):
  q=sh['GArmPinion'+side].copy();q.translate(V(0,0,z));key='PinionEntry'+side+str(z);sh[key]=q;pairs.extend((key,n)for n in('NewPosts','CoilR','CoilL','CoilMain'))
for dist in(0.,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.,85.):
 for name in('MainMotor','MainGear'):
  q=sh[name].copy();q.translate(A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-dist,0)));key=name+'Entry'+str(dist);sh[key]=q;pairs.extend((key,n)for n in('NewPosts','CoilR','CoilL','CoilMain'))
rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.02];r={'rows':rows,'hits':hits,'parts':{k:{'valid':sh[k].isValid(),'solids':len(sh[k].Solids),'volume':sh[k].Volume,'bounds':str(sh[k].BoundBox)}for k in['Sun','CapTabsR','CapTabsL','CoilR','CoilL','CoilMain']}};(O/'shape_probe.json').write_text(json.dumps(r,indent=2));print('SHAPE_PROBE_HITS',hits,flush=True)
