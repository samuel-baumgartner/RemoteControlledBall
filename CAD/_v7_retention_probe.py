import os,sys,json,math,itertools
from pathlib import Path
import FreeCAD as App,Part,MeshPart
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path[:0]=[str(R),str(R/'tools')];from parallel_collision import check_pairs
import _v7_retention_design as des
d=App.openDocument(str(R/'validation_v7_screwfree/presentation/Ball_v7.FCStd'));p=bg.P(d.Params)
sh={n:d.getObject(n).Shape.copy() for n in ('PendulumFrame','SideMotorR','SideMotorL','MainMotor','MainGear','GArmPinionR','GArmPinionL','GArmGearR','GArmGearL','CapR','CapL','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','ShellRightJ','ShellLeftJ')}
# Remove only obsolete integral fork. Its oldroot intersects base38.76mm3;
# reconstruct the union from original linkedframeinputs, not cutfunctionalbase.
base=d.PendulumTrimmed.Shape.copy()
for ob in d.PendulumFrameRaw.Shapes:
 if ob.Name not in ('PendulumTrimmed','GMainThrustFork'):base=base.fuse(ob.Shape.copy())
sh['base']=base;sh['receiver']=des.main_anchors(p);sh['key']=des.main_key(p);sh['releasedkey']=des.main_key(p,.9)
sh['frame']=base.cut(des.main_slots(p)).cut(des.lid_slots(p)).fuse(sh['receiver']).fuse(des.lid_counterfaces(p))
for side,sign in (('R',1),('L',-1)):sh['lid'+side]=des.lid(p,sign);sh['releasedlid'+side]=des.lid(p,sign,1.3)
r={'ready':False,'diagnostic_only':True,'parts':{},'batches':{},'hits':[]}
for n in ('frame','receiver','key','releasedkey','lidR','lidL','releasedlidR','releasedlidL'):
 s=sh[n];r['parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'solid_details':[{'volume':q.Volume,'bounds':[q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax]} for q in s.Solids]};s.exportBrep(str(O/(n+'.brep')))
def batch(label,pairs,capture=False):
 values=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,values)];r['batches'][label]=rows
 if not capture:r['hits'] +=[row for row in rows if row['volume']>.01]
 (O/'v7_retention_probe.json').write_text(json.dumps(r,indent=2));return values
pairs=[]
for n in ('key','lidR','lidL','receiver'):
 for other in ('SideMotorR','SideMotorL','MainMotor','MainGear','GArmPinionR','GArmPinionL','GArmGearR','GArmGearL','CapR','CapL','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','ShellRightJ','ShellLeftJ'):
  pairs.append((n,other))
for n in ('key','lidR','lidL'):pairs.append((n,'frame'))
batch('static',pairs)
# Actualbaremotor+lidpaths; pinions fit axially after the bare motors seat.
pairs=[]
for side in ('R','L'):
 for distance in (0.,.3,.5,1.,2.,3.,5.,10.,20.,35.,47.,50.,53.,60.,80.):
  for name in ('SideMotor'+side,'releasedlid'+side):
   key=name+str(distance);s=sh[name].copy();s.translate(App.Vector(0,0,distance));sh[key]=s;pairs.append((key,'frame'))
  key='lidcaught'+side+str(distance);s=sh['lid'+side].copy();s.translate(App.Vector(0,0,distance));sh[key]=s
batch('side_install',pairs)
pairs=[('lidcaught'+side+str(distance),'frame') for side in ('R','L') for distance in (.3,.5,1.)];batch('lid_positive_capture',pairs,True)
# Forkkey is insertedAFTERmotors/lids/mainmodule, fromworld+Y, WS moduleoff.
pairs=[]
for distance in (0.,.3,.5,1.,2.,3.,5.,10.,20.,35.,50.,70.):
 key='keyentry'+str(distance);s=sh['releasedkey'].copy();s.translate(App.Vector(0,distance,0));sh[key]=s
 for other in ('frame','lidR','lidL','MainMotor','MainGear','SideMotorR','SideMotorL','GArmPinionR','GArmPinionL'):pairs.append((key,other))
batch('fork_insert',pairs)
pairs=[]
for distance in (-.5,.5,1.):
 key='keycapture'+str(distance);s=sh['key'].copy();s.translate(App.Vector(0,distance,0));sh[key]=s;pairs.append((key,'frame'))
batch('key_positive_capture',pairs,True)
# Pinionwithdrawal heldatbothaxialdirectionsacross24completephases.
pairs=[];c=des.center(p)
for angle in range(0,360,15):
 for distance in (-1.,1.):
  key='gearcap'+str(angle)+'-'+str(distance);s=sh['MainGear'].copy();s.rotate(c,App.Vector(1,0,0),angle);s.translate(App.Vector(distance,0,0));sh[key]=s;pairs.append((key,'key'))
batch('gear_capture',pairs,True)
r['ready']=not r['hits'] and all(v['valid'] and (v['solids']==1 or n=='receiver') for n,v in r['parts'].items()) and all(row['volume']>.05 for label in ('lid_positive_capture','key_positive_capture','gear_capture') for row in r['batches'][label]);(O/'v7_retention_probe.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
(O/'print_checks').mkdir();s=sh['key'].copy();s.Placement=App.Placement(App.Vector(),App.Rotation(App.Vector(0,1,0),-90)).multiply(s.Placement);s.translate(App.Vector(0,0,-s.BoundBox.ZMin));mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False);mesh.translate(0,0,-mesh.BoundBox.ZMin);mesh.write(str(O/'print_checks/GMainFork.stl'))
