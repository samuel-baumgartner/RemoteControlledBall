"""Private V8 simple-connection revision; parent owns publication."""
import os,sys,json,hashlib,time,ast,math
from pathlib import Path
import FreeCAD as A,FreeCADGui as G,Part,MeshPart
import ballgen8_screwfree
import ballgen8_simple as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from v8_view import reset_camera
PRINTED=['PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GOutputSpacerR','GOutputSpacerL','GCoinRetainerR','GCoinRetainerL','GWSRetainerClip','GWSMotorKeeper','GMainPinionFork','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate','GBalancePod','GBalanceCover']
HARDWARE=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins','GTrimCoins']
PHYSICAL=set(PRINTED)|set(HARDWARE)
report={'ready':False,'stage':'building','input_sha256':hashlib.sha256((R/'Ball_v8.FCStd').read_bytes()).hexdigest(),'generator_sha256':bg._GENERATOR_REVISION,'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
def write():(O/'simple_build.json').write_text(json.dumps(report,indent=2))
def failure(k,e,t):report.update(stage='failed',exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=failure;write()
d=A.openDocument(str(R/'Ball_v8.FCStd'));p=d.Params;m=d.Motion
for name in ('swing','arm_angle_r','arm_angle_l','chassis_angle','shell_angle'):setattr(m,name,0.)
p.addProperty('App::PropertyDistance','balance_x','Physical balance','Large coin pod position on the external trim rail; calibrate actual printed assembly');p.balance_x=float(os.environ.get('V8_BALANCE_X','-28.702025263754287'))
removed=[]
for n in list(d.Objects):
 if n.Name.startswith(('GWinderKeeper','GCapKey')) or n.Name in ('GArmRetainerR','GArmRetainerL'):removed.append(n.Name);d.removeObject(n.Name)
for obj in d.Objects:
 proxy=getattr(obj,'Proxy',None)
 if proxy is not None and type(proxy).__module__=='ballgen8_screwfree':
  cls=getattr(bg,type(proxy).__name__);obj.Proxy=cls.__new__(cls)
for name,kind in [('GBalancePod','BalancePod'),('GBalanceCover','BalanceCover'),('GTrimCoins','BalanceCoins')]:
 o=bg.make(d,name,kind,p);d.Pendulum.addObject(o)
 # Quiet colors: one broad contrasting cover, other structural material matches frame.
 o.ViewObject.ShapeAppearance=(d.GCoins.ViewObject.ShapeAppearance if name=='GTrimCoins' else d.PendulumFrame.ViewObject.ShapeAppearance)
 if name=='GBalanceCover':
  mm=o.ViewObject.ShapeAppearance[0];mm.DiffuseColor=(.95,.55,.1);o.ViewObject.ShapeAppearance=[mm]
for o in d.Objects:
 if hasattr(o,'Kind'):o.touch()
print('SIMPLE_REBUILD_START',flush=True);t=time.monotonic();d.recompute();print('SIMPLE_REBUILD_SECONDS',time.monotonic()-t,flush=True)
errors=[(o.Name,str(o.State))for o in d.Objects if any(x in o.State for x in ('Invalid','Error'))]
report.update(removed=removed,errors=errors,topology={})
for name in PHYSICAL:
 s=d.getObject(name).Shape
 report['topology'][name]={'valid':not s.isNull()and s.isValid(),'solids':len(s.Solids),'volume':s.Volume}
report['connected']=all(q['valid']and(q['solids']==1 if n in PRINTED else True)for n,q in report['topology'].items())
labels={'GSideExtR':'Right extension with exposed integral split head','GSideExtL':'Left extension with exposed integral split head','GArmR':'Right keyed arm retained by integral extension head','GArmL':'Left keyed arm retained by integral extension head','CapR':'Right cap with two integral outside-release catches','CapL':'Left cap with two integral outside-release catches','GWSRetainerClip':'Fixed sun retainer with broad finger loop','GBalancePod':'Fixed trim pod:38x10Rp; two broad linked release pads','GBalanceCover':'Large removable balance-pod cover','GTrimCoins':'38fixed10Rp coins:114g nominal','GCoins':'32lower moving10Rp coins','GCableRibs':'Integral broad stadium cable winders'}
for name,label in labels.items():d.getObject(name).Label=label
for name in ('Pendulum','ShellAssembly'):
 vo=d.getObject(name).ViewObject;vo.Visibility=True
 if hasattr(vo,'OverrideMaterial'):vo.OverrideMaterial=False
for o in d.Objects:
 if o.ViewObject and o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in PHYSICAL
reset_camera(d,PHYSICAL);G.updateGui()
candidate=O/'Ball_v8.FCStd';d.saveAs(str(candidate));report['candidate_sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest();report['stage']='candidate_pending_audit';write()
if errors or not report['connected']:raise RuntimeError('Invalid/ disconnected revised model')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
G.updateGui();G.activeDocument().activeView().saveImage(str(O/'v8_simple_internal.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
# Use established bed orientations for unchanged parts. New pod prints X-up so
# its T slot is through-vertical; the broad cover prints external roof down.
manifest=json.loads((R/'print_screwfree_v8/manifest.json').read_text());old={q['part']:q for q in manifest['parts']}
(O/'print_checks').mkdir(exist_ok=True);out=[]
for name in PRINTED:
 if name.startswith('Shell'):continue
 s=d.getObject(name).Shape.copy();entry=dict(old.get(name,{'part':name}))
 if name=='GBalancePod':entry.update(orientation_up=[1,0,0],supportnotes='X-up: T-slot axis vertical and open through both ends. Supports under exposed cup lips and top carriage remove through full open coin trough and external faces before loading.')
 elif name=='GBalanceCover':entry.update(orientation_up=[0,0,-1],supportnotes='Broad outside roof down; cantilever jaws grow from roof. Open arches and external hooks have direct side access; remove any local supports with cover loose.')
 elif name.startswith('GSideExt'):
  sg=1 if name.endswith('R')else-1;entry.update(orientation_up=[-sg,0,0],supportnotes='Integral split head tip-down: exposed1.6mm split opens at the bed. Both leaf tips start on the bed and join at their root; external flange supports remove from outside.')
 elif name.startswith('Cap'):entry['supportnotes']='Outer/inboard end face down as specified. Integral cap leaves12mm long with fully exterior support access; open radial latch notches, no small Ckeys.'
 elif name=='PendulumFrame':entry['supportnotes']='X-up. Open Ttrack tip needs external support; track has open ends. Remove windinglip supports from outside and clean all board/gear roots before assembly.'
 mmesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.025,AngularDeflection=.12,Relative=False)
 mmesh.transform(A.Placement(A.Vector(),A.Rotation(A.Vector(*entry['orientation_up']),A.Vector(0,0,1))).toMatrix())
 box=mmesh.BoundBox;mmesh.translate(-box.XMin,-box.YMin,-box.ZMin);path=O/'print_checks'/(name+'.stl');mmesh.write(str(path))
 entry.update(file=name+'.stl',sha256=hashlib.sha256(path.read_bytes()).hexdigest(),valid=True,solids=1);out.append(entry)
(O/'print_checks/manifest.json').write_text(json.dumps({'parts':out,'model_sha256':report['candidate_sha256'],'generator_sha256':bg._GENERATOR_REVISION,'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2))
report['printed']=PRINTED;report['hardware']=HARDWARE;report['exported']=len(out);write()
