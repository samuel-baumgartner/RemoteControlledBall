"""Private V8 existing-mass layout. Root owns validation and publication."""
import os,sys,json,hashlib,math,time
from pathlib import Path
import FreeCAD as A,FreeCADGui as G,Part,MeshPart
import ballgen8_simple
import ballgen8_layout as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from v8_view import reset_camera
PRINTED=['PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GOutputSpacerR','GOutputSpacerL','GCoinRetainerR','GCoinRetainerL','GWSRetainerClip','GWSMotorKeeper','GMainPinionFork','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate']
HARDWARE=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins']
PHYSICAL=set(PRINTED)|set(HARDWARE)
report={'ready':False,'stage':'building','input_sha256':hashlib.sha256((R/'Ball_v8.FCStd').read_bytes()).hexdigest(),'generator_sha256':bg._GENERATOR_REVISION,'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
def write():(O/'layout_build.json').write_text(json.dumps(report,indent=2))
def failure(k,e,t):report.update(stage='failed',exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=failure;write()
d=A.openDocument(str(R/'Ball_v8.FCStd'));p=d.Params;m=d.Motion
for n in ('swing','arm_angle_r','arm_angle_l','chassis_angle','shell_angle'):setattr(m,n,0.)
removed=['GBalancePod','GBalanceCover','GTrimCoins','GBallast']
if 'balance_x'in p.PropertiesList:p.removeProperty('balance_x')
for old_name in('ballast_coins','ballast_max','coin_diameter','coin_thickness','coin_fit','back_x0','back_y','back_z','back_plug'):
 if old_name in p.PropertiesList:p.setEditorMode(old_name,2)
for n in removed:d.removeObject(n)
if 'battery_x'not in p.PropertiesList:p.addProperty('App::PropertyDistance','battery_x','Existing mass layout','Fixed battery lateral position; WS pivot remains centered')
p.battery_x=float(os.environ.get('V8_BATTERY_X','-4.9'))
p.main_motor_front_x=19.552068401096538
p.main_latch_x=8.5
p.steck_x=-43.
p.main_winder_x=53.5;p.main_winder_y0=-15.7;p.main_winder_y1=-3.7
if 'main_winder_floor_radius'not in p.PropertiesList:p.addProperty('App::PropertyLength','main_winder_floor_radius','Main cable winder','Validated broad floor flange radius')
p.main_winder_floor_radius=5.
if 'main_winder_height'in p.PropertiesList:p.setEditorMode('main_winder_height',2)
# Whole real motor clock, including connector and Dshaft. The20T gear repeats
# after90degrees; its socket clocks with the physical shaft.
for obj in(d.MainMotor,d.MainGear):
 for path,_ in list(obj.ExpressionEngine):
  if path.lstrip('.')=='Placement':obj.setExpression(path,None)
d.MainMotor.setExpression('Placement','placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); Params.main_tilt)) * placement(vector(0 mm; -Params.main_motor_radius; 0 mm); rotation(vector(1; 0; 0); 90 deg)) * placement(vector(0 mm; Params.main_motor_radius; 0 mm); rotation(vector(1; 0; 0); 0 deg))')
d.MainGear.setExpression('Placement','placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); Params.main_tilt)) * placement(vector(0 mm; -Params.main_motor_radius; 0 mm); rotation(vector(1; 0; 0); 90 deg + (<<Motion>>.shell_angle - <<Motion>>.chassis_angle) * Params.ring_teeth / Params.pinion_teeth)) * placement(vector(0 mm; Params.main_motor_radius; 0 mm); rotation(vector(1; 0; 0); 0 deg))')

d.Battery.setExpression('.Placement','placement(vector(Params.battery_x - Params.battery_width / 2; Params.battery_y0; Params.battery_z0); rotation(vector(0; 0; 1); 0))')
for o in d.Objects:
 if hasattr(o,'Kind'):o.Proxy=bg.Gen.__new__(bg.Gen);o.touch()
print('LAYOUT_REBUILD_START',flush=True);t=time.monotonic();d.recompute();print('LAYOUT_REBUILD_SECONDS',time.monotonic()-t,flush=True)
report['errors']=[(o.Name,str(o.State))for o in d.Objects if any(x in o.State for x in('Invalid','Error'))]
report['topology']={n:{'valid':not d.getObject(n).Shape.isNull()and d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume}for n in PHYSICAL}
report['connected']=all(q['valid']and(q['solids']==1 if n in PRINTED else True)for n,q in report['topology'].items())
report['parameters']={n:float(getattr(p,n))for n in('battery_x','main_motor_front_x','main_latch_x','steck_x','motor_shaft_length')}
def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
def center(s):return sum((v.CenterOfMass*v.Volume for v in s.Solids),A.Vector())/sum(v.Volume for v in s.Solids)
ss={n:shape(d.getObject(n))for n in PHYSICAL}
hw={'SideMotorR':280,'SideMotorL':280,'MainMotor':280,'WSMotor':280,'GBoard_cnc':40,'GBoard_steck':13,'GBoard_stepdown':15,'Battery':80,'PoleBearingR':12,'PoleBearingL':12,'GSwitchA':1,'GSwitchB':1,'GXT60':15,'GCoins':96,'ShellRightJ':202.12,'ShellLeftJ':165.66}
MOVING={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'}
mom={'fix':A.Vector(),'mov':A.Vector()};mass={'fix':0.,'mov':0.};rows=[]
for n,s in sorted(ss.items()):
 rho=.553 if n=='PendulumFrame'else .92 if n=='BatteryCase'else .734 if n.startswith('Cap')else .85
 kg=hw.get(n,s.Volume*rho/1000)/1000;group='mov'if n in MOVING else'fix';c=center(s);mom[group]+=c*kg;mass[group]+=kg;rows.append({'part':n,'kg':kg,'com':list(c),'body':group})
for n,kg,group in [('PendulumFrame',.035,'fix'),('WSMotor',.005,'mov')]:mom[group]+=center(ss[n])*kg;mass[group]+=kg
f,a=mom['fix'],mom['mov']
def lean(t):
 t=math.radians(t);x=f.x+a.x*math.cos(t)-a.z*math.sin(t);z=f.z+a.x*math.sin(t)+a.z*math.cos(t);return math.degrees(math.atan2(x,math.hypot(f.y+a.y,z)))
v=[lean(-90+i*.025)for i in range(7201)]
report['mass_balance']={'moments':{k:list(v)for k,v in mom.items()},'mass_kg':mass,'parts':rows,'lean_extrema_deg':[min(v),max(v)],'absolute_max_mismatch_deg':abs(min(v)+max(v))}
for n in ('Pendulum','ShellAssembly'):
 d.getObject(n).ViewObject.Visibility=True
 if hasattr(d.getObject(n).ViewObject,'OverrideMaterial'):d.getObject(n).ViewObject.OverrideMaterial=False
for o in d.Objects:
 if o.ViewObject and o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in PHYSICAL
reset_camera(d,PHYSICAL);G.updateGui();path=O/'Ball_v8.FCStd';d.saveAs(str(path));report.update(stage='candidate_pending_audit',candidate_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),removed=removed);write()
for n in('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
G.updateGui();G.activeDocument().activeView().saveImage(str(O/'v8_layout_internal.png'),1600,1200,'White')
for n in('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
if report['errors']or not report['connected']:raise RuntimeError('Invalid/disconnected existing-mass layout')
old={q['part']:q for q in json.loads((R/'print_screwfree_v8/manifest.json').read_text())['parts']};kit=O/'print_checks';kit.mkdir(exist_ok=True);out=[]
for n in PRINTED:
 if n.startswith('Shell'):continue
 entry=dict(old[n]);s=d.getObject(n).Shape.copy();mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.025,AngularDeflection=.12,Relative=False);mesh.transform(A.Placement(A.Vector(),A.Rotation(A.Vector(*entry['orientation_up']),A.Vector(0,0,1))).toMatrix());b=mesh.BoundBox;mesh.translate(-b.XMin,-b.YMin,-b.ZMin);path=kit/(n+'.stl');mesh.write(str(path));entry.update(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),valid=True,solids=1);out.append(entry)
(kit/'manifest.json').write_text(json.dumps({'parts':out,'model_sha256':report['candidate_sha256'],'generator_sha256':bg._GENERATOR_REVISION,'builder_sha256':report['builder_sha256']},indent=2));report.update(stage='exported',printed=PRINTED,hardware=HARDWARE,exported=len(out));write();print('V8_LAYOUT_EXPORTED',report['mass_balance']['lean_extrema_deg'],report['mass_balance']['moments'],flush=True)
