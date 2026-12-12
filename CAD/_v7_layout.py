"""Private existing-mass V7 layout. No canonical native is modified."""
import os,sys,json,hashlib,math
from pathlib import Path
import FreeCAD as A,FreeCADGui as G,Part,MeshPart
import ballgen7_simple
import ballgen7_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from v7_view import reset_camera
PRINTED=['PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL','GCoinRetainer0','GCoinRetainer1','GMainFork','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate','GWSRetainerClip']
HARDWARE=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins']
PHYSICAL=set(PRINTED)|set(HARDWARE)
V=A.Vector
report={'ready':False,'stage':'building','generator_sha256':b._GENERATOR_REVISION,'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'input_sha256':hashlib.sha256((R/'Ball_v7.FCStd').read_bytes()).hexdigest()}
def write():(O/'layout_build.json').write_text(json.dumps(report,indent=2))
def failure(t,e,tb):report.update(stage='failed',exception=str(e));write();sys.__excepthook__(t,e,tb)
sys.excepthook=failure
d=A.openDocument(str(R/'Ball_v7.FCStd'));p=d.Params;m=d.Motion;pp=b.P(p)
for n in ('swing','arm_angle_l','arm_angle_r','chassis_angle','shell_angle'):setattr(m,n,0.)
for obj in d.Objects:
 if hasattr(obj,'Shapes')and any(o.Name=='GMainLatchSupport'for o in obj.Shapes):obj.Shapes=[o for o in obj.Shapes if o.Name!='GMainLatchSupport']
for n in ('GBallast','GTrimCassette','GTrimCover','GMainLatchSupport'):d.removeObject(n)
for name in list(p.PropertiesList):
 if name.startswith('trim_'):p.removeProperty(name)
if 'battery_x' not in p.PropertiesList:p.addProperty('App::PropertyDistance','battery_x','Existing mass layout')
p.battery_x=float(os.environ.get('V7_BATTERY_X','-11'))
p.main_motor_front_x=30.-10.447931598903462
p.main_latch_x=10.0 # ordinary tongues retain2mm clearance from fixed centralCNC rib
p.latch_slit=1.6 # open through gaps accept1.3mm support cleanup tool
p.steck_x=-39.
p.setExpression('main_winder_x','main_motor_front_x - 46 mm')
d.MainMotor.setExpression('.Placement','placement(vector(0 mm;0 mm;0 mm);rotation(vector(1;0;0);Params.main_tilt)) * placement(vector(0 mm;-Params.main_motor_radius;0 mm);rotation(vector(1;0;0);90 deg)) * placement(vector(0 mm;Params.main_motor_radius;0 mm);rotation(vector(1;0;0);0 deg))')
expr=d.MainGear.ExpressionEngine[0][1]
assert '* Params.ring_teeth / Params.pinion_teeth)'in expr
expr=expr.replace('* Params.ring_teeth / Params.pinion_teeth)','* Params.ring_teeth / Params.pinion_teeth + 90 deg)')
d.MainGear.setExpression('.Placement',expr)
d.MainSlot.setExpression('Height','2 * (21.15 mm + Params.motor_clearance)')
d.Battery.setExpression('.Placement','placement(vector(Params.battery_x - Params.battery_width / 2; Params.battery_y0; Params.battery_z0); rotation(vector(0; 0; 1); 0))')
if not d.getObject('GWSRetainerClip'):
 clip=b.make(d,'GWSRetainerClip','WSRetainerClip',p,'WS sun release key with finger loop');d.Pendulum.addObject(clip);clip.ViewObject.ShapeColor=(1.,.55,.12)
for obj in d.Objects:
 if hasattr(obj,'Kind'):obj.Proxy=b.Gen.__new__(b.Gen)
for n in ('PendulumFrameRaw','SmallMountFrameUnion'):d.getObject(n).Proxy=b.FrameUnion.__new__(b.FrameUnion)
d.PendulumFrame.Proxy=b.ConnectedFrame.__new__(b.ConnectedFrame)
for obj in d.Objects:
 if hasattr(obj,'Kind')or obj.Name in ('PendulumFrameRaw','SmallMountFrameUnion','PendulumFrame'):obj.touch()
print('LAYOUT_REBUILD_START',flush=True);d.recompute();print('LAYOUT_REBUILD_DONE',flush=True)
report['errors']=[(o.Name,str(o.State))for o in d.Objects if any(x in o.State for x in ('Invalid','Error'))]
report['topology']={n:{'valid':d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume}for n in PHYSICAL}
report['raw_frame_solids']=[{'volume':q.Volume,'com':list(q.CenterOfMass),'bounds':[q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax]}for q in d.PendulumFrame.Source.Shape.Solids]
write()
if report['errors']:d.saveAs(str(O/'failed_diagnostic.FCStd'))
assert not report['errors'],report['errors']
assert all(q['valid']and q['solids']==(32 if n=='GCoins'else 1)for n,q in report['topology'].items()),report['topology']
for obj in d.Objects:
 if obj.ViewObject and obj.TypeId!='App::Part':obj.ViewObject.Visibility=obj.Name in PHYSICAL
for n in ('Pendulum','ShellAssembly'):d.getObject(n).ViewObject.Visibility=True
reset_camera(d,PHYSICAL);G.updateGui()
path=O/'Ball_v7.FCStd';d.saveAs(str(path));report.update(stage='candidate_saved',candidate_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def shape(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
sh={n:shape(n)for n in PHYSICAL}
# Full-ball nominal mass model, including asymmetrical existing printed shell.
def center(s):return sum((q.CenterOfMass*q.Volume for q in s.Solids),V())/sum(q.Volume for q in s.Solids)
hw={'SideMotorR':.280,'SideMotorL':.280,'MainMotor':.280,'WSMotor':.280,'GBoard_cnc':.040,'GBoard_steck':.013,'GBoard_stepdown':.015,'Battery':.080,'PoleBearingR':.012,'PoleBearingL':.012,'GSwitchA':.001,'GSwitchB':.001,'GXT60':.015,'GCoins':.096}
sliced=json.loads((R.parent/'sim/sliced_masses.json').read_text());hw.update(ShellRightJ=sliced['shell_right']/1000,ShellLeftJ=sliced['shell_left']/1000)
MOVING={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'}
def measure_moments(shapes):
 mom={'fixed':V(),'moving':V()};mass={'fixed':0.,'moving':0.};rows=[]
 for n in sorted(PHYSICAL):
  rho=.553 if n=='PendulumFrame'else .92 if n=='BatteryCase'else .734 if n.startswith('Cap')else .85
  kg=hw.get(n,rho*shapes[n].Volume/1e6);c=center(shapes[n]);g='moving'if n in MOVING else'fixed';mom[g]+=c*kg;mass[g]+=kg;rows.append({'part':n,'kg':kg,'com':list(c),'body':g})
 for g,n,kg in [('fixed','PendulumFrame',.035),('moving','WSMotor',.005)]:mom[g]+=center(shapes[n])*kg;mass[g]+=kg
 return mom,mass,rows
mom,mass,rows=measure_moments(sh)
report['balance_iterations']=[]
for iteration in range(3):
 fx=mom['fixed'].x
 report['balance_iterations'].append({'battery_x_mm':pp.battery_x,'fixed_moment_x_kg_mm':fx});write()
 if abs(fx)<.003:break
 # Effective pack+printedbay+wireCOM derivative, measured in the retained
 # ±1mm packing trial. Exact currentBOM is remeasured after each correction.
 shift=-fx/.089
 assert abs(shift)<2.,('Balance correction exceeds validated packing interval',shift)
 p.battery_x=pp.battery_x+shift
 print('BALANCE_REBUILD',iteration,'battery_x',pp.battery_x,flush=True)
 for obj in d.Objects:
  if hasattr(obj,'Kind')or obj.Name in ('PendulumFrameRaw','SmallMountFrameUnion','PendulumFrame'):obj.touch()
 d.recompute()
 assert not any(any(x in o.State for x in('Invalid','Error'))for o in d.Objects)
 sh={n:shape(n)for n in PHYSICAL};mom,mass,rows=measure_moments(sh)
assert abs(mom['fixed'].x)<.005,('Nominal balance did not converge',mom['fixed'].x)
report['topology']={n:{'valid':d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume}for n in PHYSICAL}
assert all(q['valid']and q['solids']==(32 if n=='GCoins'else 1)for n,q in report['topology'].items())
d.saveAs(str(O/'Ball_v7.FCStd'));report['candidate_sha256']=hashlib.sha256((O/'Ball_v7.FCStd').read_bytes()).hexdigest()
f,a=mom['fixed'],mom['moving']
def lean(deg):
 t=math.radians(deg);x=f.x+a.x*math.cos(t)-a.z*math.sin(t);z=f.z+a.x*math.sin(t)+a.z*math.cos(t);return math.degrees(math.atan2(x,math.hypot(f.y+a.y,z)))
vals=[lean(-90+i*.025)for i in range(7201)]
report['mass_balance']={'moments':{k:list(v)for k,v in mom.items()},'mass_kg':mass,'parts':rows,'lean_extrema_deg':[min(vals),max(vals)],'absolute_max_mismatch_deg':abs(min(vals)+max(vals))};write()
# Check the actual saved frame retains the complete working main bobbin,
# not merely its construction feature before the native motor/hatch cuts.
g=b.winder_records(pp)['Main'];x=g['x'];ym=sum(g['ys'])/2
working=b.winder(pp,'y',V(x,ym,0),g['ys'][1]-g['ys'][0],g['z0'],g['z1'])
platform=b.box(x-3.35,x+2.95,-67.,-51.,40.5,43.5)
frame=sh['PendulumFrame'];missing=working.cut(frame).Volume
holder=d.MainHolderBox.Shape.copy();back=pp.main_motor_front_x-pp.motor_length;root=b.box(back-2.85,back-.45,-61.,-55.5,20.,43.5)
report['working_main_winder']={'desired_volume_mm3':working.Volume,'missing_saved_frame_volume_mm3':missing,'slot_overlap_mm3':working.common(d.MainSlot.Shape).Volume,'root_holder_overlap_mm3':root.common(holder).Volume,'root_saved_frame_overlap_mm3':root.common(frame).Volume,'root_volume_mm3':root.Volume,'center_world_mm':[x,ym],'platform_esp_leaf_z_gap_mm':40.5-39.05}
write();assert missing<.001,report['working_main_winder'];assert report['working_main_winder']['slot_overlap_mm3']<.001
hooks=b.main_latch_hooks(pp)
report['structural_sections_mm']={'main_thrust_key_axial':2.8,'main_wall_tongues':2.5,'main_tongue_width':10.,'main_tongue_open_slit':1.6,'cnc_rib_width':6.,'cnc_rib_thickness':2.8,'battery_rear_corner_wall':2.4,'battery_rear_corner_width_each':11.,'ws_front_root_band_thickness':6.,'main_winder_root_section':[2.4,5.5],'main_winder_platform_thickness':3.}
report['actual_main_hook_material']=[{'desired_mm3':q.Volume,'retained_mm3':b.rx(q,pp.main_tilt).common(frame).Volume}for q in hooks.Solids];write()
from parallel_collision import check_pairs
import itertools
pairs=list(itertools.combinations(sorted(PHYSICAL),2));r=check_pairs(sh,pairs,workers=3)
report['static']=[{'a':a,'b':bb,'volume':v.volume}for(a,bb),v in zip(pairs,r)]
report['hits']=[q for q in report['static']if q['volume']>.03]
report['centers']={n:list(sum((s.CenterOfMass*s.Volume for s in sh[n].Solids),V())/sum(s.Volume for s in sh[n].Solids))for n in PHYSICAL}
report['layout']={'main_motor_front_x':p.main_motor_front_x.Value,'battery_x':p.battery_x.Value,'steck_x':p.steck_x.Value}
write();G.activeDocument().activeView().saveImage(str(O/'layout.png'),1600,1200,'White')
print('LAYOUT_HITS',report['hits'],flush=True)

kit=O/'print_checks';kit.mkdir();manifest=[]
for n in PRINTED:
 if n in('ShellRightJ','ShellLeftJ'):continue
 s=d.getObject(n).Shape.copy();rot=A.Rotation();ori='Z-up';notes=''
 if n=='PendulumFrame':rot=A.Rotation(V(0,1,0),-90);ori='X-up';notes='X-up: exposed winding lips, motor-hook support, CNC underside rib and PCB roots need removable supports before hardware. Battery mouth opens−Z; no fixed ballast rail.'
 elif n=='GTrimCassette':rot=A.Rotation(V(1,0,0),-90);ori='closed coin floor down,-Y up';notes='Coin bore opens upward. Track channel is through-open at both X ends; remove transverse channel supports through either7.6x3.6mm end before loading coins. Exterior index leaf remains accessible.'
 elif n=='GTrimCover':rot=A.Rotation(V(1,0,0),90);ori='front disk face down,+Y up';notes='Disk starts on the bed; two broad exterior hooks grow upward. Any support below hook barbs is exposed from outside with cover loose.'
 elif n=='BatteryCase':rot=A.Rotation(V(1,0,0),90);ori='+Y-up'
 elif n=='GWSRetainerClip':rot=A.Rotation(V(1,0,0),90);ori='+Y-up';notes='Broad face down; open profile, two long exposed arms, fixed finger loop. Spread each tip0.3mm before lifting key+Z.'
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
(kit/'manifest.json').write_text(json.dumps(manifest,indent=2));report.update(stage='exported',print_manifest=manifest);write();print('Private simplifiedV7 candidate exported; audits pending',flush=True)
