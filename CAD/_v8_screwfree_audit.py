"""Audit an exact screwfree checkpoint without forcing another geometry build."""
import ast,hashlib,itertools,json,os,sys,time
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
import ballgen8_functional
import ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
from v8_view import reset_camera
contract={}
for node in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for target in node.targets:
   if isinstance(target,ast.Name)and target.id in {'PRINTED','HARDWARE'}:contract[target.id]=ast.literal_eval(node.value)
PRINTED,HARDWARE=contract['PRINTED'],contract['HARDWARE'];PHYSICAL=PRINTED|HARDWARE
SHELL={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'}
src=R/'screwfree_v8/stepdown_revised_candidate/Ball_v8.FCStd';meta=json.loads(src.with_name('screwfree_checkpoint_report.json').read_text())
assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['candidate_sha256']
assert hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest()==meta['generator_sha256']
assert hashlib.sha256((R/'tools/parallel_collision.py').read_bytes()).hexdigest()=='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
d=App.openDocument(str(src));p=d.Params;m=d.Motion
report={'ready':False,'input_sha256':meta['candidate_sha256'],'generator_sha256':meta['generator_sha256'],'builder_sha256':meta['builder_sha256'],
 'audit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'helper_sha256':meta['helper_sha256'],'unresolved':[],'batches':[]}
def save_report():
 (O/'screwfree_audit.json').write_text(json.dumps(report,indent=2))
def world(o):
 sh=o.Shape.copy();sh.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(sh.Placement);return sh
def shaft(owner,raw):
 sh=d.getObject(raw).Shape.copy();sh.Placement=d.getObject(owner).getGlobalPlacement().multiply(sh.Placement);return sh
def snap():
 assert all(d.getObject(n)for n in PHYSICAL)
 return {n:world(d.getObject(n))for n in PHYSICAL}
def com(sh):
 return sum((s.CenterOfMass*s.Volume for s in sh.Solids),App.Vector())/sum(s.Volume for s in sh.Solids)
def batch(label,shapes,pairs,allow=None):
 rr=check_pairs(shapes,pairs,workers=3);hits=[]
 for pair,r in zip(pairs,rr):
  if r.volume>.05:
   why=None
   if allow:why=allow(pair,r,shapes)
   hit={'pair':pair,'volume':r.volume,'bounds':r.bounds,'accepted':bool(why),'classification':why or'unintended interference'};hits.append(hit)
   if not why:report['unresolved'].append({'batch':label,**hit})
 row={'name':label,'pairs':len(pairs),'hits':hits,'results':[{'pair':list(pair),'volume_mm3':result.volume,'bounds':result.bounds}for pair,result in zip(pairs,rr)]};report['batches'].append(row);save_report();print('BATCH',label,'pairs',len(pairs),'hits',json.dumps(hits),flush=True);return rr
assert all(abs(float(getattr(m,key)))<1e-9 for key in ('arm_angle_r','arm_angle_l','swing','shell_angle','chassis_angle'))
neutral=snap()
report['topology']={n:{'valid':sh.isValid(),'solids':len(sh.Solids),'volume':sh.Volume}for n,sh in neutral.items()}
for n,x in report['topology'].items():
 if not x['valid']or(n in PRINTED and x['solids']!=1):report['unresolved'].append({'topology':n,**x})
report['stock_shafts']={n:float(d.getObject(n).Height)for n in ('SideMotorRShaft','SideMotorLShaft','MainMotorShaft','WSMotorShaft')}
assert all(abs(x-23.5)<1e-7 for x in report['stock_shafts'].values())
assert abs(float(p.bearing_width)-7.5)<1e-7
assert tuple(int(getattr(p,x))for x in ('arm_gear_teeth','arm_pinion_teeth','ring_teeth','pinion_teeth','ws_sun_teeth','ws_gear_teeth'))==(105,15,60,20,51,15)
assert len(neutral['GCoins'].Solids)==32
assert all(type(o.Proxy).__module__=='ballgen8_screwfree'for o in d.Objects if hasattr(o,'Kind')and o.Kind)
assert not any(d.getObject(n)for n in ('GMainGrub','GWSGrub','GWSFixedRetainer','GArmPinionScrewR','GArmPinionScrewL','GCapPilots','GCableCuts'))
# Added retention features must survive in the actual single connected frame.
structural={'frame':neutral['PendulumFrame'],**{n:world(d.getObject(n))for n in ('GMainForkReceiver','GSidePinionForkR','GSidePinionForkL','GCapMounts','GPCBBridges')}}
structural['fixed_ws_journal_and_clip_head']=bg.stub(bg.P(p))
pp=[(n,'frame')for n in structural if n!='frame'];rr=check_pairs(structural,pp,workers=3);report['structural_coverage']=[]
for pair,r in zip(pp,rr):
 missing=max(0,structural[pair[0]].Volume-r.volume);report['structural_coverage'].append({'feature':pair[0],'missing':missing})
 if missing>.01:report['unresolved'].append({'missing_frame_retainer':pair[0],'missing':missing})

# Winder roots retain positive overlap with the real holder stock; all exposed
# peg/head material above each floor must survive native cuts and final trims.
report['winder_structure']=[]
for name,shape in zip(('R','L','Main'),bg.sf_winder_parts(bg.P(p))):
    x,y0,y1,floor=bg.sf_winder_specs(bg.P(p))[name]
    holder=d.HolderCylL.Shape if name=='L'else d.HolderCylR.Shape
    root=shape.common(holder)
    heads=shape.common(bg.box(x-6,x+6,y0-6,y1+6,floor-.09,floor+8.1))
    rows=check_pairs({'frame':neutral['PendulumFrame'],'root':root,'heads':heads},[('root','frame'),('heads','frame')],workers=2)
    missing=heads.Volume-rows[1].volume
    report['winder_structure'].append({'name':name,'constructed_valid':shape.isValid(),'constructed_solids':len(shape.Solids),'nominal_holder_overlap_mm3':root.Volume,'retained_holder_overlap_mm3':rows[0].volume,'exposed_peg_head_missing_mm3':missing,'exposed_peg_head_volume_mm3':heads.Volume})
    if not shape.isValid()or len(shape.Solids)!=1 or rows[0].volume<=.01 or missing>.01:report['unresolved'].append({'winder_structure':name,'retained_root':rows[0].volume,'missing_head':missing})

# Direct classification independently guards the exact OCC false-cut witness.
peer=json.loads((R/'screwfree_v8/peer_v8_diagnostics/v8_bare_cut_peer.json').read_text())
report['known_false_cut_witnesses']=[]
for item in peer['strict_points']:
 q=App.Vector(*item['point']);aggregate=neutral['PendulumFrame'].isInside(q,1e-7,False);any_solid=any(ss.isInside(q,1e-7,False)for ss in neutral['PendulumFrame'].Solids)
 report['known_false_cut_witnesses'].append({'point':item['point'],'inside_final_frame':aggregate,'inside_any_frame_solid':any_solid})
 if aggregate or any_solid:report['unresolved'].append({'known_false_cut_witness_survives':item['point']})

# Exact immutable printedV2 shell comparison.
v2=App.openDocument(str(R/'Ball_ringgear_v2.FCStd'));report['v2_shell']={}
for n in ('ShellRightJ','ShellLeftJ'):
 a,b=neutral[n],v2.getObject(n).Shape;differences=[a.cut(b).Volume,b.cut(a).Volume];diff=sum(differences);report['v2_shell'][n]={'symmetric_difference':diff,'cut_volumes':differences}
 if any(not __import__('math').isfinite(x)or x<-.000001 for x in differences)or diff>.01:report['unresolved'].append({'changed_shell':n,'difference':diff,'cut_volumes':differences})
report['v2_bearings']={}
for n in('PoleBearingR','PoleBearingL'):
 a,b=neutral[n],v2.getObject(n).Shape;differences=[a.cut(b).Volume,b.cut(a).Volume]
 report['v2_bearings'][n]={'symmetric_difference':sum(differences),'cut_volumes':differences,'axial_width':a.BoundBox.XLength}
 if abs(a.BoundBox.XLength-7.5)>.000001 or any(not __import__('math').isfinite(x)or x<-.000001 for x in differences)or sum(differences)>.01:report['unresolved'].append({'changed_current_v2_bearing':n,'difference':differences})
App.closeDocument(v2.Name);App.setActiveDocument(d.Name)
# Stored detailed sweep must contain real retained parts. Independent simple
# cutters additionally correct a reproduced OCC cut inconsistency; actual-frame
# dense and halfstep tests below, not envelope containment alone, gate readiness.
sh={'envelope':d.GArmSweep.Shape.copy()};pairs=[]
for angle in (-90,0,90):
 for n in ('BatteryCase','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper','WSMotor','WSGearPrint'):
  key=n+'@'+str(angle);sh[key]=bg.ry(neutral[n].copy(),angle);pairs.append((key,'envelope'))
rr=check_pairs(sh,pairs,workers=3);report['sweep_coverage']=[]
for pair,r in zip(pairs,rr):
 missing=max(0,sh[pair[0]].Volume-r.volume);report['sweep_coverage'].append({'part_pose':pair[0],'missing':missing})
 if missing>.05:report['unresolved'].append({'uncovered_sweep':pair[0],'missing':missing})
tools=bg.sf_simple_swing_tools(bg.P(p));angles=bg.sf_simple_swing_angles(bg.P(p),tools)
radius=max(__import__('math').hypot(max(abs(sh.BoundBox.XMin),abs(sh.BoundBox.XMax)),max(abs(sh.BoundBox.ZMin),abs(sh.BoundBox.ZMax)))for name,sh in tools)
step=max(b-a for a,b in zip(angles,angles[1:]));bound=2*radius*__import__('math').sin(__import__('math').radians(step)/4)
report['primitive_continuous_clearance']={'tool_names':[name for name,sh in tools],'tool_radius_upper_bound_mm':radius,'angle_start_deg':angles[0],'angle_end_deg':angles[-1],'intervals':len(angles)-1,'max_interval_deg':step,'nearest_pose_displacement_bound_mm':bound,'xz_padding_mm':.8,'axial_y_padding_mm':.7,'construction':'separate conservative convex XZ profiles extruded over each tool Y band;12independent cuts, no3D union','assertion':'2R*sin(step/4)<0.8; actual frame checked at61dense+10independent halfsteps'}
if not bound<.8:report['unresolved'].append({'primitive_angular_gap_exceeds_padding':bound})
save_report()
# Static pair audit: only the original bounded keyed taper preload is intentional.
def static_allow(pair,r,sh):
 if frozenset(pair)in {frozenset(('GSideExtR','GArmR')),frozenset(('GSideExtL','GArmL'))}and r.volume<=2:return'Original keyed taper preload'
batch('static',neutral,list(itertools.combinations(sorted(PHYSICAL),2)),static_allow)
report['motion']=[]
for side,angle in [('R',30),('L',-30)]:
 setattr(m,'arm_angle_'+side.lower(),angle);start=time.monotonic();d.recompute();elapsed=time.monotonic()-start
 expected=App.Placement(App.Vector(),App.Rotation(App.Vector(1,0,0),angle))
 for prefix in ('GArmGear','GSideExt','GArm','GArmRetainer','GOutputSpacer'):
  if not d.getObject(prefix+side).Placement.isSame(expected,1e-7):report['unresolved'].append({'disconnected':prefix+side})
 report['motion'].append({'control':'arm_angle_'+side.lower(),'value':angle,'seconds':elapsed})
 setattr(m,'arm_angle_'+side.lower(),0);d.recompute()
m.chassis_angle=10;d.recompute();report['carrier']=[]
for n in PHYSICAL-{'MainGear','MainMotor'}:
 expected=com(neutral[n]);expected=expected if n in SHELL else App.Rotation(App.Vector(1,0,0),10).multVec(expected)
 error=(com(world(d.getObject(n)))-expected).Length;report['carrier'].append({'part':n,'error':error})
 if error>1e-5:report['unresolved'].append({'carrier':n,'error':error})
m.chassis_angle=0;d.recompute()
# Actual gear/stockmetal alignment, fractional mainmesh and both side meshes.
for angle in (0,.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,12,30):
 m.shell_angle=angle;d.recompute();sh={'MainGear':world(d.MainGear),'MainMotor':world(d.MainMotor),'ShellRightJ':world(d.ShellRightJ)}
 keepers=sorted(n for n in PHYSICAL if n.startswith('GWinderKeeper'));sh.update({n:world(d.getObject(n))for n in keepers})
 wires={name+'_wire':wire for name,wire,entry in bg.sf_wire_envelopes(bg.P(p))};sh.update(wires)
 batch('actual_main_'+str(angle),sh,[('MainGear','MainMotor'),('MainGear','ShellRightJ')]+[(n,'ShellRightJ')for n in keepers+list(wires)])
m.shell_angle=0;d.recompute()
for side in ('R','L'):
 for angle in (-90,-45,1,7.5,15,30,45,90):
  setattr(m,'arm_angle_'+side.lower(),angle);d.recompute();moving=['GArmGear'+side,'GSideExt'+side,'GArm'+side,'GArmRetainer'+side,'GOutputSpacer'+side,'GArmPinion'+side]
  fixed=['PendulumFrame','Cap'+side,'GArmLid'+side,'SideMotor'+side,'ShellRightJ','ShellLeftJ']
  sh={n:world(d.getObject(n))for n in moving+fixed};pairs=[(a,b)for a in moving for b in fixed]+[('GArmGear'+side,'GArmPinion'+side)]
  batch('actual_arm_'+side+'_'+str(angle),sh,pairs)
 setattr(m,'arm_angle_'+side.lower(),0);d.recompute()
# True switches must actually trigger on retained plastic, with no body/head hit.
report['endstop_trigger']=[]
for angle in(-90,-87,-84,84,87,90):
    case=bg.ry(neutral['BatteryCase'].copy(),angle)
    shapes={'case':case};pairs=[]
    for side,name in[(1,'GSwitchA'),(-1,'GSwitchB')]:
        pp=bg.P(p);a,h,xb0,xb1,wb=bg.switch_dims(pp)
        plunger=bg._placed(Part.makeCylinder(float(p.switch_plunger_diameter)/2,float(p.switch_plunger_height),App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),bg.stop_matrix(pp,side))
        shapes[name+'_plunger']=plunger;shapes[name+'_body']=neutral[name].cut(plunger)
        pairs.extend([('case',name+'_plunger'),('case',name+'_body')])
    rows=check_pairs(shapes,pairs,workers=3)
    values={pair[1]:row.volume for pair,row in zip(pairs,rows)}
    report['endstop_trigger'].append({'angle':angle,'results':[{'pair':list(pair),'volume_mm3':row.volume,'bounds':row.bounds}for pair,row in zip(pairs,rows)]})
    for side,name in[(1,'GSwitchA'),(-1,'GSwitchB')]:
        contact=values[name+'_plunger'];body=values[name+'_body'];required=angle==side*90
        if body>.001 or(required and not .001<contact<=3.5)or(not required and contact>.001):
            report['unresolved'].append({'invalid_true_endstop_trigger':name,'angle':angle,'plunger':contact,'body':body,'required':required})

# Dense actualWS motion, including internal metal/gear interface not just fixed obstacles.
ws={'WSMotor','BatteryCase','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'};fixed=PHYSICAL-ws
wire_shapes={name+'_wire':wire for name,wire,entry in bg.sf_wire_envelopes(bg.P(p))}
report['wire_clearance']={'configured_diameter':float(p.stepper_wire_diameter),'required_corridor':float(p.stepper_wire_diameter)+float(p.raceway_clearance),'validated_corridor_width':max(2.,float(p.stepper_wire_diameter))+float(p.raceway_clearance),'specs':bg.sf_winder_specs(bg.P(p))}
for name,wire,entry in bg.sf_wire_envelopes(bg.P(p)):
 blockers=PHYSICAL-{'ShellRightJ','ShellLeftJ'}-{n for n in PHYSICAL if n.startswith('GWinderKeeper')}
 shapes={'entry':entry,**{n:neutral[n]for n in blockers}};batch('top_wire_entry_'+name,shapes,[('entry',n)for n in blockers])
report['ws_restraint']=[]
for angle in list(range(-90,91,3))+[-88.5,-73.5,-58.5,-28.5,-1.5,1.5,28.5,58.5,73.5,88.5]:
 m.swing=angle;start=time.monotonic();d.recompute();elapsed=time.monotonic()-start;sh=snap();sh.update(wire_shapes)
 movers=ws
 pairs=[(a,b)for a in movers for b in list(fixed)+list(wire_shapes)]
 if angle%15==0:pairs.append(('WSGearPrint','WSMotor'))
 def endstop_allow(pair,r,sh):
  sw='GSwitchA'if angle==90 else('GSwitchB'if angle==-90 else None)
  if sw and set(pair)=={'BatteryCase',sw}:
   pp=bg.P(p);a,h,xb0,xb1,wb=bg.switch_dims(pp);pl=bg._placed(Part.makeCylinder(float(p.switch_plunger_diameter)/2,float(p.switch_plunger_height),App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),bg.stop_matrix(pp,1 if sw=='GSwitchA'else-1))
   residual=sh['BatteryCase'].common(sh[sw]).cut(pl).Volume
   if residual<.001 and r.volume<=3.5:return'Configured endstop plunger depression, bounded to real plunger'
 batch('ws_'+str(angle),sh,pairs,endstop_allow)
 if angle%15==0:
  # Six localaxis directions restrained within1mm; fixed frame is the axialbackstop.
  shapes={n:sh[n]for n in ('PendulumFrame','BatteryCase','GWSMotorKeeper')};pp=[];keys=[]
  for axis in range(3):
   for sign in (-1,1):
    key=str(axis)+':'+str(sign);delta=[0,0,0];delta[axis]=sign
    ss=sh['WSMotor'].copy();ss.translate(App.Rotation(App.Vector(0,1,0),-angle).multVec(App.Vector(*delta)));shapes[key]=ss;keys.append(key);pp.extend((key,n)for n in ('PendulumFrame','BatteryCase','GWSMotorKeeper'))
  rr=check_pairs(shapes,pp,workers=3)
  for j,key in enumerate(keys):
   vol=sum(x.volume for x in rr[j*3:j*3+3]);report['ws_restraint'].append({'angle':angle,'axis':key,'overlap':vol})
   if vol<.001:report['unresolved'].append({'unrestrained_ws_motor':angle,'direction':key})
 report['motion'].append({'control':'swing','value':angle,'seconds':elapsed})
m.swing=0;d.recompute()
# Assemblypaths: open shell, fixedsun alreadyonstub, pinion+motor seated together.
neutral=snap()
for distance in (0,1,2,4,8,16,24,40,60):
 sh={n:neutral[n].copy()for n in ('WSMotor','WSGearPrint')}
 for ss in sh.values():ss.translate(App.Vector(0,0,-distance))
 fixed={'PendulumFrame','BatteryCase','GArmPlateR','GCoinRetainerR','GCoinRetainerL'};sh.update({n:neutral[n]for n in fixed})
 batch('ws_motor_insertion_'+str(distance),sh,[(a,b)for a in ('WSMotor','WSGearPrint')for b in fixed])
for side in ('R','L'):
 for distance in (0,1,4,12,24,48,64,80):
  sh={n:neutral[n].copy()for n in ('SideMotor'+side,'GArmPinion'+side)}
  for ss in sh.values():ss.translate(App.Vector(0,0,distance))
  sh['PendulumFrame']=neutral['PendulumFrame'];batch('side_motor_insertion_'+side+'_'+str(distance),sh,[(a,'PendulumFrame')for a in sh if a!='PendulumFrame'])
for distance in (0,4,12,24,40):
 delta=App.Rotation(App.Vector(1,0,0),float(p.main_tilt)).multVec(App.Vector(0,-distance,0));sh={n:neutral[n].copy()for n in ('MainMotor','MainGear')}
 for ss in sh.values():ss.translate(delta)
 sh.update({n:neutral[n]for n in ('PendulumFrame','SideMotorR','SideMotorL')})
 def main_snap(pair,r,sh):
  if set(pair)=={'MainMotor','PendulumFrame'}:
   hooks=bg.rx(bg.main_latch_hooks(bg.P(p)),float(p.main_tilt));extra=sh['MainMotor'].common(sh['PendulumFrame']).cut(hooks).Volume
   if extra<.001 and r.volume<=15:return'Bounded elastic mainlatch deflection during insertion; no fixedwall collision'
 batch('main_motor_insertion_'+str(distance),sh,[(a,b)for a in ('MainMotor','MainGear')for b in ('PendulumFrame','SideMotorR','SideMotorL')],main_snap)
# The main fork is inserted only after both side motors/lids and main module.
report['main_key_capture']=[]
for distance in (-.5,.5,1):
 ss=neutral['GMainPinionFork'].copy();ss.translate(App.Vector(0,distance,0));rr=check_pairs({'key':ss,'frame':neutral['PendulumFrame']},[('key','frame')],workers=1)
 report['main_key_capture'].append({'displacement_y':distance,'common':rr[0].volume})
 if rr[0].volume<.001:report['unresolved'].append({'main_key_unretained_y':distance})
for distance in (0,.3,1,2,4,8,16,32,64):
 ss=bg.sf_main_fork(bg.P(p),.9);ss.translate(App.Vector(0,distance,0));blockers=PHYSICAL-{'ShellRightJ','ShellLeftJ','GMainPinionFork','GSwitchKeeperA'}  # Remove accessible switch keeper A before main-key service.
 sh={'key':ss,**{n:neutral[n]for n in blockers}};batch('main_key_after_switch_keeper_A_'+str(distance),sh,[('key',n)for n in blockers])
# Each lid's straight upward motion is blocked, released leaves permit withdrawal.
report['side_mount_restraint']=[]
for side,sign in [('R',1),('L',-1)]:
 for distance in (0,.3,.5,1,2,5,10,20,40,70):
  ss=bg.sf_lid_released(bg.P(p),sign,1.3);ss.translate(App.Vector(0,0,distance));blockers={'PendulumFrame','SideMotor'+side,'GArmPinion'+side}
  sh={'lid':ss,**{n:neutral[n]for n in blockers}};batch('lid_release_'+side+'_'+str(distance),sh,[('lid',n)for n in blockers])
 for part in ('GArmLid'+side,'SideMotor'+side):
  blockers={'PendulumFrame',('SideMotor'+side if part.startswith('GArmLid')else'GArmLid'+side)}
  for axis in range(3):
   for sign0 in (-1,1):
    ss=neutral[part].copy();delta=[0,0,0];delta[axis]=sign0*.5;ss.translate(App.Vector(*delta));rr=check_pairs({'part':ss,**{n:neutral[n]for n in blockers}},[('part',n)for n in blockers],workers=2)
    report['side_mount_restraint'].append({'part':part,'axis':axis,'sign':sign0,'displacement_mm':.5,'common_mm3':sum(x.volume for x in rr)})
    if sum(x.volume for x in rr)<.001:report['unresolved'].append({'unrestrained_side_mount':part,'axis':axis,'sign':sign0})
# All four stators have physical torque reactions; gear/shaft contact is excluded.
report['stator_torque']=[]
for motor,axis,center,blockers in [('SideMotorR',App.Vector(1,0,0),App.Vector(0,float(p.arm_axis_y),float(p.arm_axis_z)),['PendulumFrame','GArmLidR']),('SideMotorL',App.Vector(1,0,0),App.Vector(0,float(p.arm_axis_y),float(p.arm_axis_z)),['PendulumFrame','GArmLidL']),('MainMotor',App.Vector(1,0,0),App.Rotation(App.Vector(1,0,0),float(p.main_tilt)).multVec(App.Vector(0,-float(p.main_motor_radius),0)),['PendulumFrame']),('WSMotor',App.Vector(0,1,0),App.Vector(0,0,-float(p.ws_depth)),['BatteryCase','GWSMotorKeeper','PendulumFrame'])]:
 for angle in (-1,1):
  ss=neutral[motor].copy();ss.rotate(center,axis,angle);rr=check_pairs({'stator':ss,**{n:neutral[n]for n in blockers}},[('stator',n)for n in blockers],workers=2);volume=sum(x.volume for x in rr);report['stator_torque'].append({'motor':motor,'angle':angle,'common':volume})
  if volume<.001:report['unresolved'].append({'unrestrained_stator_torque':motor,'angle':angle})
report['main_mount_restraint']=[]
for axis in range(3):
 for sign0 in (-1,1):
  ss=neutral['MainMotor'].copy();delta=[0,0,0];delta[axis]=sign0*.5;ss.translate(App.Vector(*delta));rr=check_pairs({'motor':ss,'frame':neutral['PendulumFrame']},[('motor','frame')],workers=1)
  report['main_mount_restraint'].append({'axis':axis,'sign':sign0,'displacement_mm':.5,'common_mm3':rr[0].volume})
  if rr[0].volume<.001:report['unresolved'].append({'unrestrained_main_motor':'axis'+str(axis),'sign':sign0})
# Fixed sun can actually pass its retained shaft and the cradle's trimmed fork.
for distance in (0,.5,1,2,4,8,16,32):
 ss=neutral['GArmPlateR'].copy();ss.translate(App.Vector(0,distance,0));sh={'sun':ss,**{n:neutral[n]for n in ('PendulumFrame','BatteryCase')}};batch('sun_axial_insertion_'+str(distance),sh,[('sun',n)for n in sh if n!='sun'])
for side,sign in [('R',1),('L',-1)]:
 for distance in (0,1,4,12,24):
  sh={n:neutral[n].copy()for n in ('Cap'+side,'GArmGear'+side)}
  for ss in sh.values():ss.translate(App.Vector(sign*distance,0,0))
  blockers=['PendulumFrame','SideMotor'+side,'GArmPinion'+side];sh.update({n:neutral[n]for n in blockers});batch('cap_ring_insertion_'+side+'_'+str(distance),sh,[(a,b)for a in ('Cap'+side,'GArmGear'+side)for b in blockers])

# Installed keys positively obstruct axial escape; releasedkeys have physical radial removal.
report['positive_capture']=[]
for side,sign in [('R',1),('L',-1)]:
 for a,b,delta in [('GArm'+side,'GArmRetainer'+side,App.Vector(sign*.8,0,0)),('Cap'+side,'GCapKey'+side+'0',App.Vector(sign*.8,0,0))]:
  sh=neutral[a].copy();sh.translate(delta);rr=check_pairs({'moving':sh,'key':neutral[b]},[('moving','key')],workers=1);vol=rr[0].volume;report['positive_capture'].append({'part':a,'key':b,'axial_escape_overlap':vol})
  if vol<.001:report['unresolved'].append({'no_axial_capture':a})
 for distance in (0,1,2,4,8):
  ss=bg.arm_retainer(bg.P(p),sign,.3);ss.translate(App.Vector(0,0,distance));batch('arm_key_release_'+side+'_'+str(distance),{'key':ss,'extension':neutral['GSideExt'+side]},[('key','extension')])
  for i,a in enumerate(bg.CAP_MOUNT_ANGLES):
   ss=bg.sf_cap_key(bg.P(p),sign,i,.2);delta=App.Rotation(App.Vector(1,0,0),a).multVec(App.Vector(0,0,distance));ss.translate(delta)
   batch('cap_key_release_'+side+str(i)+'_'+str(distance),{'key':ss,'frame':neutral['PendulumFrame'],'cap':neutral['Cap'+side]},[('key','frame'),('key','cap')])
for distance in (0,.5,1,2,3,5,8,16):
 ss=bg.sf_ws_motor_keeper(bg.P(p),.8);ss.translate(App.Vector(0,0,-distance));batch('ws_keeper_release_'+str(distance),{'keeper':ss,'case':neutral['BatteryCase'],'motor':neutral['WSMotor'],'frame':neutral['PendulumFrame']},[('keeper',n)for n in ('case','motor','frame')])
# Gear waists and fixedsun clip provide positive axial shoulders.
for part,fork,axis in [('MainGear','GMainPinionFork','main'),('GArmPinionR','GSidePinionForkR','x'),('GArmPinionL','GSidePinionForkL','x'),('WSGearPrint','BatteryCase','y'),('GArmPlateR','GWSRetainerClip','y')]:
 for sign in (-1,1):
  if part=='GArmPlateR'and sign<0:continue
  ss=neutral[part].copy();delta=App.Vector(sign,0,0)if axis=='x'else App.Vector(0,sign,0)
  if axis=='main':delta=App.Vector(sign,0,0)
  ss.translate(delta);rr=check_pairs({'gear':ss,'fork':world(d.getObject(fork))},[('gear','fork')],workers=1)
  volume=rr[0].volume;report['positive_capture'].append({'part':part,'fork':fork,'sign':sign,'overlap':volume})
  if volume<.001:report['unresolved'].append({'no_axial_gear_capture':part,'sign':sign})
for distance in (0,1,2,4,8):
 ss=bg.sf_ws_retainer(bg.P(p),.3);ss.translate(App.Vector(0,0,distance));batch('sun_key_release_'+str(distance),{'clip':ss,'frame':neutral['PendulumFrame'],'sun':neutral['GArmPlateR']},[('clip','frame'),('clip','sun')])
for side,sign in [('R',1),('L',-1)]:
 ss=bg.sf_coin_released(bg.P(p),sign,0)
 difference=ss.cut(neutral['GCoinRetainer'+side]).Volume+neutral['GCoinRetainer'+side].cut(ss).Volume
 if difference>.001:report['unresolved'].append({'coin_release_model_changed_nominal':side,'difference':difference})
 for distance in (0,1,3,6,10):
  ss=bg.sf_coin_released(bg.P(p),sign,.8);ss.translate(App.Vector(0,-distance,0))
  if len(ss.Solids)!=1:report['unresolved'].append({'disconnected_released_coin_cover':side})
  shapes={'cover':ss,**{n:neutral[n]for n in ('PendulumFrame','BatteryCase','GCoins','WSMotor')}}
  batch('coin_cover_release_'+side+'_'+str(distance),shapes,[('cover',n)for n in shapes if n!='cover'])
# Once10mm clear of the cup, relax fingers and leave downwards through the open lower side.
for side,sign in [('R',1),('L',-1)]:
 for distance in (0,2,4,8,16,32,60):
  ss=bg.coin_retainer(bg.P(p),sign).copy();ss.translate(App.Vector(0,-10,-distance));shapes={'cover':ss,**{n:neutral[n]for n in ('PendulumFrame','BatteryCase','GCoins','WSMotor')}}
  batch('coin_cover_lower_exit_'+side+'_'+str(distance),shapes,[('cover',n)for n in shapes if n!='cover'])

# Recheck actualremaining stepdownrails and stops after the effective new sweep.
sh={'frame':neutral['PendulumFrame']};pairs=[]
for axis,vec in [('u',App.Vector(1,0,0)),('v',App.Vector(0,1,0)),('n',App.Vector(0,0,1))]:
 for sign in (-1,1):
  key=axis+str(sign);ss=neutral['GBoard_stepdown'].copy();ss.translate(bg.rot(float(p.stepdown_tilt)).Rotation.multVec(vec*sign*.8));sh[key]=ss;pairs.append((key,'frame'))
rr=check_pairs(sh,pairs,workers=3);report['stepdown_restraint']=[]
for pair,r in zip(pairs,rr):
 report['stepdown_restraint'].append({'direction':pair[0],'overlap':r.volume})
 if r.volume<.001:report['unresolved'].append({'unrestrained_stepdown':pair[0]})

# Winder C flanges leave the entire annular top-entry open when removed.
for name in ('R','L','Main'):
 for index in (0,1):
  key='GWinderKeeper'+name+str(index)
  ss=neutral[key].copy();ss.translate(App.Vector(0,0,.8));rr=check_pairs({'key':ss,'frame':neutral['PendulumFrame']},[('key','frame')],workers=1)
  report['positive_capture'].append({'part':key,'axial_escape_overlap':rr[0].volume})
  if rr[0].volume<.001:report['unresolved'].append({'unretained_winder_keeper':key})
  for lift in (0,.3,.5,1,2,4,6,10):
   ss=bg.sf_winder_service(bg.P(p),name,index,lift)
   blockers=PHYSICAL-{'ShellRightJ','ShellLeftJ',key}
   if name=='Main'and index==1:blockers=blockers-{'GWinderKeeperR0'}  # Side flange off before main flange.
   shapes={'key':ss,**{n:neutral[n]for n in blockers}}
   label=('main_winder_after_right_flange_'if name=='Main'and index==1 else'winder_keeper_overhead_'+name+str(index)+'_')+str(lift)
   batch(label,shapes,[('key',n)for n in blockers])

sys.path.insert(0,str(R))
from _v8_screwfree_mount_audit import run as run_mount_audit
run_mount_audit(d,bg,PHYSICAL,neutral,report,batch,check_pairs)
report['mount_audit_sha256']=hashlib.sha256((R/'_v8_screwfree_mount_audit.py').read_bytes()).hexdigest()
save_report()

# All retainedprintedparts remain colored and move through real proxies after reopen.
for name in ('arm_angle_r','arm_angle_l','swing','shell_angle','chassis_angle'):setattr(m,name,0)
d.recompute();reset_camera(d,PHYSICAL);target=O/'Ball_v8_screwfree_audited.FCStd';d.saveAs(str(target));App.closeDocument(d.Name);d=App.openDocument(str(target));Gui.updateGui();time.sleep(2);Gui.updateGui()
report['colors']={n:{'visible':d.getObject(n).ViewObject.Visibility,'diffuse':list(d.getObject(n).ViewObject.ShapeAppearance[0].DiffuseColor[:3])}for n in PHYSICAL}
for n,c in report['colors'].items():
 if not c['visible']:report['unresolved'].append({'hiddenphysical':n})
assert all(type(o.Proxy).__module__=='ballgen8_screwfree'for o in d.Objects if hasattr(o,'Kind')and o.Kind)
report['ready']=not report['unresolved'];report['artifact_sha256']=hashlib.sha256(target.read_bytes()).hexdigest();save_report()
Gui.activeDocument().activeView().redraw();Gui.updateGui();Gui.activeDocument().activeView().saveImage(str(O/'screwfree_reopened.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();Gui.activeDocument().activeView().redraw();Gui.activeDocument().activeView().saveImage(str(O/'screwfree_internal.png'),1600,1200,'White')
print('SCREWFREE_AUDIT_READY',report['ready'],'unresolved',len(report['unresolved']),flush=True)
if not report['ready']:raise SystemExit(1)
