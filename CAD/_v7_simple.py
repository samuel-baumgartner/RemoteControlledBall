"""Build private simplified balanced V7. Canonical release is never overwritten."""
import os,sys,json,hashlib,ast,math
from pathlib import Path
import FreeCAD as A,FreeCADGui as G,Part,MeshPart
import ballgen7_screwfree as previous
import ballgen7_simple as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from v7_view import reset_camera
PRINTED=['PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL','GCoinRetainer0','GCoinRetainer1','GMainFork','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate','GTrimCassette','GTrimCover']
HARDWARE=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins','GBallast']
PHYSICAL=set(PRINTED)|set(HARDWARE)
V=A.Vector
report={'ready':False,'phase':'build','generator_sha256':b._GENERATOR_REVISION,'checks':{},'limitations':['Masses and infill densities are estimates, not measured final printed parts.','Physical fit, material fatigue, strength and powered operation require bench testing.']}
def save_report():(O/'v7_simple_build.json').write_text(json.dumps(report,indent=2))
def failure(t,e,tb):report.update(phase='failed',exception=str(e));save_report();sys.__excepthook__(t,e,tb)
sys.excepthook=failure
src=R/'validation_v7_screwfree/parent_candidate_v5/Ball_v7.FCStd';assert hashlib.sha256(src.read_bytes()).hexdigest()=='8a5d56eb5d3840f063b9a0bd367bc223c593f4b579c45d13396b8011afd66a48'
report['input_sha256']=hashlib.sha256(src.read_bytes()).hexdigest();d=A.openDocument(str(src));p=d.Params;m=d.Motion
for n in ('arm_angle_r','arm_angle_l','shell_angle','chassis_angle','swing'):setattr(m,n,0.)
removed=['GWinderKeeperR','GWinderKeeperL','GWinderKeeperMain','GArmKeeperR','GArmKeeperL']
def shape(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
def center(s):return sum((q.CenterOfMass*q.Volume for q in s.Solids),V())/sum(q.Volume for q in s.Solids)
oldsh={o.Name:shape(o.Name)for o in d.Objects if hasattr(o,'Shape')and not o.Shape.isNull()}
for n,v in [('trim_x',-37.),('trim_z',-67.9),('trim_y0',-27.),('trim_coin_count',26),('trim_index',1),('trim_coin_diameter',21.05),('trim_coin_thickness',1.65),('trim_coin_mass_g',4.)]:
 if n not in p.PropertiesList:p.addProperty('App::PropertyInteger'if n in('trim_coin_count','trim_index')else'App::PropertyFloat',n,'Balance trim')
 setattr(p,n,v)
p.removeProperty('trim_index');p.addProperty('App::PropertyIntegerConstraint','trim_index','Balance trim');p.trim_index=(1,0,2,1)
pp=b.P(p)
hw={'SideMotorR':280,'SideMotorL':280,'MainMotor':280,'WSMotor':280,'GBoard_cnc':40,'GBoard_steck':13,'GBoard_stepdown':15,'Battery':80,'PoleBearingR':6,'PoleBearingL':6,'GSwitchA':1,'GSwitchB':1,'GXT60':15,'GCoins':96,'GBallast':104,'ShellRightJ':202.12,'ShellLeftJ':165.66}
MOVING={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'}
def rho(n):return .553 if n=='PendulumFrame'else .92 if n=='BatteryCase'else .734 if n in('CapR','CapL')else .85
def moments(shapes):
 mom={'fix':V(),'mov':V()};mass={'fix':0.,'mov':0.};rows=[]
 for n in sorted(PHYSICAL):
  s=shapes[n];c=center(s);kg=hw.get(n,rho(n)*s.Volume/1000)/1000;g='mov'if n in MOVING else'fix';mom[g]+=c*kg;mass[g]+=kg;rows.append({'part':n,'kg':kg,'com':[c.x,c.y,c.z],'body':g})
 for g,n,kg in [('fix','PendulumFrame',.035),('mov','WSMotor',.005)]:mom[g]+=center(shapes[n])*kg;mass[g]+=kg
 return mom,mass,rows
# Solve with actual geometric additions before doing one full document rebuild.
base=oldsh['PendulumFrame'].fuse(b.cable_winders(pp))
def trial(x):
 p.trim_x=x;ss={n:oldsh[n]for n in PHYSICAL if n in oldsh};ss.update(PendulumFrame=b.simple_trim_frame(base,pp),GTrimCassette=b.simple_trim_cassette(pp),GTrimCover=b.simple_trim_cover(pp),GBallast=b.simple_trim_coins(pp),GSideExtR=b.side_ext(pp,1),GSideExtL=b.side_ext(pp,-1));return moments(ss)[0]['fix'].x
lo,hi=-42.,-32.;fl,fh=trial(lo),trial(hi);assert fl<0<fh,(fl,fh)
for i in range(9):
 mid=(lo+hi)/2;fm=trial(mid)
 if fm<0:lo=mid
 else:hi=mid
p.trim_x=(lo+hi)/2;report['nominal_trim_x_mm']=float(p.trim_x);report['nominal_trim_center_x_mm']=b.trim_center(pp);print('Solved fixed balance cupX',b.trim_center(pp),'trackreferenceX',p.trim_x,flush=True)
for n in removed:d.removeObject(n)
for o in d.Objects:
 if hasattr(o,'Kind'):o.Proxy=b.Gen.__new__(b.Gen)
for n in ('PendulumFrameRaw','SmallMountFrameUnion'):d.getObject(n).Proxy=b.FrameUnion.__new__(b.FrameUnion)
d.PendulumFrame.Proxy=b.ConnectedFrame.__new__(b.ConnectedFrame)
for n,k in [('GTrimCassette','TrimCassette'),('GTrimCover','TrimCover')]:
 o=b.make(d,n,k,p,n);d.Pendulum.addObject(o)
o=d.getObject('GBallast');o.Kind='TrimCoins';o.Proxy=b.Gen.__new__(b.Gen);d.Pendulum.addObject(o)
for o in d.Objects:
 if hasattr(o,'Kind')or o.Name in ('PendulumFrameRaw','PendulumFrame','SmallMountFrameUnion'):o.touch()
print('Normal full geometry rebuild',flush=True);d.recompute();print('Rebuild complete',flush=True)
report['checks']['invalid_objects']=[o.Name for o in d.Objects if any(s in o.State for s in('Invalid','Error'))]
report['checks']['parts']={n:{'valid':d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume}for n in PHYSICAL}
assert not report['checks']['invalid_objects'];assert all(q['valid']and q['solids']==(26 if n=='GBallast'else 32 if n=='GCoins'else 1)for n,q in report['checks']['parts'].items())
for n in ('Pendulum','ShellAssembly'):d.getObject(n).ViewObject.Visibility=True
for o in d.Objects:
 if o.ViewObject:
  if o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in PHYSICAL
  if hasattr(o.ViewObject,'OverrideMaterial'):o.ViewObject.OverrideMaterial=False
for n,col in [('GTrimCassette',(0.25,.5,1.)),('GTrimCover',(1.,.65,.03)),('GBallast',(.72,.72,.72))]:
 vo=d.getObject(n).ViewObject;mat=vo.ShapeAppearance[0];mat.DiffuseColor=col;vo.ShapeAppearance=[mat]
for n in ('GSideExtR','GSideExtL'):d.getObject(n).Label='Keyed output '+n[-1]+' with integral pinch head, no loose clip'
d.GTrimCassette.Label='Large adjustable fixed balance cassette,26x20Rp';d.GTrimCover.Label='Large two-finger positive coin cover';d.GBallast.Label='26 fixed20Rp balance coins'
ss={n:shape(n)for n in PHYSICAL};mom,mass,rows=moments(ss);f,a=mom['fix'],mom['mov']
def lean(t):
 t=math.radians(t);xx=f.x+a.x*math.cos(t)-a.z*math.sin(t);zz=f.z+a.x*math.sin(t)+a.z*math.cos(t);return math.degrees(math.atan2(xx,math.hypot(f.y+a.y,zz)))
values=[lean(-90+i*.01)for i in range(18001)]
report['mass_balance']={'moments':{k:[q.x,q.y,q.z]for k,q in mom.items()},'mass_kg':mass,'parts':rows,'lean_extrema_deg':[min(values),max(values)],'absolute_max_mismatch_deg':abs(min(values)+max(values)),'physical_adjustment':'Three2mm index stations, nominal middle; swap a few fixed20Rp for10Rp for1g fine trim. Actual printed masses and wiring require bench calibration.','shell_model':'Actual saved shell COM;202.12g right internal-ring half and165.66g left, existing V2 slicer estimates.'}
assert report['mass_balance']['absolute_max_mismatch_deg']<.25
reset_camera(d,PHYSICAL);G.updateGui();candidate=O/'Ball_v7.FCStd';d.saveAs(str(candidate));G.activeDocument().activeView().saveImage(str(O/'v7_simple_assembly.png'),1800,1400,'White')
report.update(phase='candidate_saved',candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),printed_count=len(PRINTED),stl_count=len(PRINTED)-2,removed=removed);save_report()
# Export every terminal part in the established audited orientation, including
# unchanged targets so the resulting kit is complete and independently usable.
kit=O/'print_checks';kit.mkdir();manifest=[]
for n in PRINTED:
 if n in('ShellRightJ','ShellLeftJ'):continue
 s=d.getObject(n).Shape.copy();rot=A.Rotation();ori='Z-up';notes=''
 if n=='PendulumFrame':rot=A.Rotation(V(0,1,0),-90);ori='X-up';notes='Supports required at transverse winders/track. Both ends of the frame T rail and external surfaces remain exposed before assembly.'
 elif n=='GTrimCassette':rot=A.Rotation(V(1,0,0),-90);ori='closed coin floor down,-Y up';notes='Coin bore opens upward. Track channel is through-open at both X ends; remove transverse channel supports through either7.6x3.6mm end before loading coins. Exterior index leaf remains accessible.'
 elif n=='GTrimCover':rot=A.Rotation(V(1,0,0),90);ori='front disk face down,+Y up';notes='Disk starts on the bed; two broad exterior hooks grow upward. Any support below hook barbs is exposed from outside with cover loose.'
 elif n=='BatteryCase':rot=A.Rotation(V(1,0,0),90);ori='+Y-up'
 elif n=='GMainFork':rot=A.Rotation(V(0,1,0),-90);ori='+X-up'
 elif n.startswith('GSwitchKeeper'):rot=A.Rotation(V(1,0,0),-90);ori='-Y-up'
 elif n=='MainGear':rot=A.Rotation(V(0,1,0),90).multiply(A.Rotation(V(1,0,0),-pp.main_tilt));ori='outer gear face down'
 elif n in('WSGearPrint','GArmPlateR')or n.startswith('GCoinRetainer'):rot=A.Rotation(V(1,0,0),90);ori='+Y-up'
 elif n.startswith(('GSideExt','GArmPinion','Cap')):rot=A.Rotation(V(0,1,0),90);ori='outer face/tip down,-X up';notes='Integral output-head split1.6mm is open from the bed-facing tip. Both tips start on the bed; no mid-air cone.'
 elif n in('GArmR','GArmL'):rot=A.Rotation(V(0,1,0),90);ori='broad outer arm face down, keyed socket opens upward'
 elif n.startswith(('GArmGear','GArmSpacer','GPoleAdapter','GArm'))and not n.startswith('GArmLid'):rot=A.Rotation(V(0,1,0),-90);ori='+X-up'
 elif n.startswith('GArmLid'):rot=A.Rotation(V(1,0,0),180);ori='-Z-up'
 if n.endswith('L')and n.startswith(('GSideExt','GArmPinion','GArmGear','GArmSpacer','GPoleAdapter','GArm','Cap'))and not n.startswith('GArmLid'):rot=rot.multiply(A.Rotation(V(0,1,0),180))
 s.Placement=A.Placement(V(),rot).multiply(s.Placement);s.translate(V(0,0,-s.BoundBox.ZMin));mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False);mesh.translate(0.,0.,-mesh.BoundBox.ZMin);path=kit/(n+'.stl');mesh.write(str(path));manifest.append({'name':n,'file':path.name,'orientation':ori,'support_notes':notes,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(kit/'manifest.json').write_text(json.dumps(manifest,indent=2));report.update(phase='exported',print_manifest=manifest);save_report();print('Private simplifiedV7 candidate exported; audits pending',flush=True)
