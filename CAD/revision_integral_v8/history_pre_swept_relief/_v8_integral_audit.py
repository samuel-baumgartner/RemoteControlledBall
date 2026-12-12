"""Affected-part and constructive assembly gates for integral V8 retention."""
import os,sys,json,ast,math,hashlib,itertools
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_layout
import ballgen8_integral as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path[:0]=[str(R/'tools'),str(R)]
from parallel_collision import check_pairs
V=A.Vector;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();src=R/'revision_integral_v8/candidate/Ball_v8.FCStd';meta=json.loads(src.with_name('integral_build.json').read_text())
assert sha(src)==meta['candidate_sha256']and sha(b.__file__)==meta['generator_sha256']
ct={}
for node in ast.parse((R/'_v8_integral.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(node.value))
physical=ct['PRINTED']|ct['HARDWARE'];d=A.openDocument(str(src));p=b.P(d.Params);m=d.Motion
r={'ready':False,'candidate_sha256':sha(src),'generator_sha256':sha(b.__file__),'audit_sha256':sha(__file__),'checker_sha256':sha(R/'tools/parallel_collision.py'),'batches':{},'release_states':{},'unresolved':[]}
def write():(O/'integral_audit.json').write_text(json.dumps(r,indent=2))
def failure(k,e,t):r.update(exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=failure
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
ss={n:world(n)for n in physical};frame=ss['PendulumFrame'];case=ss['BatteryCase']
r['topology']={n:{'valid':q.isValid(),'solids':len(q.Solids),'volume':q.Volume}for n,q in ss.items()};write()
assert all(q['valid']and(q['solids']==1 if n in ct['PRINTED']else True)for n,q in r['topology'].items())
assert not any(d.getObject(n)for n in('GMainPinionFork','GWSMotorKeeper','GXT60Gate','GBallast','GBalancePod','GTrimCoins'))
assert len(ss['GCoins'].Solids)==32
r['retention_contract']={'main_pinion':'User-tested unchanged stock D press fit. No separate thrust key and no CAD-only axial capture claim.','WS_motor':'Integral lower saddle supports the motor; two top-access roof tongues catch its rear upper edge. Bare motor enters rearward-open cradle axially from-Y into prelocated pinion while tongues are lifted3.2mm.','XT60':'Two integral top-rooted side jaws retain the actual mated connector lower shoulder and open-Y track; release outward1.8mm before withdrawing whole pair or unplugging female.'}
def batch(name,sh,pairs,capture=False,allow=None):
 rr=check_pairs(sh,pairs,workers=2);rows=[];hits=[]
 for(a,bb),v in zip(pairs,rr):
  q={'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds};rows.append(q);bad=v.volume<.001 if capture else v.volume>.02
  if bad:
   why=allow((a,bb),v,sh)if allow else None
   if why:q['intentional']=why
   else:hits.append(q)
 r['batches'][name]={'passed':not hits,'pair_count':len(pairs),'rows':rows,'hits':hits}
 if hits:r['unresolved'].append({'batch':name,'hits':hits})
 write();print('INTEGRAL_BATCH',name,len(pairs),'hits',len(hits),flush=True)
def output_preload(pair,v,sh):
 if set(pair)in({'GArmR','GSideExtR'},{'GArmL','GSideExtL'})and v.volume<=2.:return'Unchanged original keyed output taper preload, retained native geometry certified.'
batch('all_current_physical_static',ss,list(itertools.combinations(sorted(physical),2)),allow=output_preload)
# Retained geometry is certified against the actual input by the normal builder.
# Also check its unchanged world bounds/COM before reusing old print/motion proofs.
prior=A.openDocument(str(R/'Ball_v8.FCStd'));A.setActiveDocument(d.Name);r['retained_bounds_com_certificate']={}
for n in physical-{'PendulumFrame','BatteryCase','Battery'}:
 a=ss[n];o=prior.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement
 ba,bb=a.BoundBox,q.BoundBox;err=max(abs(getattr(ba,k)-getattr(bb,k))for k in('XMin','XMax','YMin','YMax','ZMin','ZMax'))
 ca=sum((v.CenterOfMass*v.Volume for v in a.Solids),V())/a.Volume;cb=sum((v.CenterOfMass*v.Volume for v in q.Solids),V())/q.Volume;ce=(ca-cb).Length
 r['retained_bounds_com_certificate'][n]={'same_solid_count':len(a.Solids)==len(q.Solids),'bounds_error_mm':err,'COM_error_mm':ce,'builder_geometry_equivalent':meta['retained_geometry_equivalent'][n]}
 assert len(a.Solids)==len(q.Solids)and err<=1e-7 and ce<=1e-7 and meta['retained_geometry_equivalent'][n],(n,err,ce)
A.closeDocument(prior.Name);A.setActiveDocument(d.Name);write()
# Material-preserving release of the complete actual printed leaves. Their
# embedded fixed roots are reinserted unchanged; no blocker is erased.
ws_nom=b.integral_ws_top_latches(p);xt_nom=b.integral_xt60_latches(p)
r['actual_leaf_material']={'WS_nominal':ws_nom.Volume,'WS_retained':ws_nom.common(case).Volume,'XT_nominal':xt_nom.Volume,'XT_retained':xt_nom.common(frame).Volume};write()
assert abs(ws_nom.Volume-r['actual_leaf_material']['WS_retained'])<.001
assert abs(xt_nom.Volume-r['actual_leaf_material']['XT_retained'])<.001
fixed_case=case.cut(ws_nom);fixed_frame=frame.cut(xt_nom)
def released_case(amount):return fixed_case.fuse(b.integral_ws_top_latches(p,amount))
def released_frame(amount):return fixed_frame.fuse(b.integral_xt60_latches(p,amount))
for label,amounts,fn,base in [('WS',[0.,.8,1.6,2.4,3.2],released_case,case),('XT',[0.,.45,.9,1.35,1.8],released_frame,frame)]:
 rows=[]
 for amount in amounts:
  q=fn(amount);rows.append({'release_mm':amount,'valid':q.isValid(),'solids':len(q.Solids),'volume_delta_mm3':q.Volume-base.Volume})
 r['release_states'][label]=rows
 assert all(x['valid']and x['solids']==1 and abs(x['volume_delta_mm3'])<.02 for x in rows),rows
write()
# Top pads are approached from above while the module is off its journal;
# XT jaws are reached from the open exterior. Tools stop just outside material.
sh=dict(ss);pairs=[]
for sg in(-1,1):
 key='WS_top_access'+str(sg);sh[key]=Part.makeCylinder(.65,28,V(sg*16.,19.,-7.35),V(0,0,1));pairs.extend((key,n)for n in('BatteryCase','WSMotor','WSGearPrint','GCoinRetainerR','GCoinRetainerL','GCoins'))
 key='XT_jaw_access'+str(sg);start=V(20*sg,-20.9,-76.5);sh[key]=Part.makeCylinder(.65,12.,start,V(-sg,0,0));pairs.extend((key,n)for n in physical if n not in('ShellRightJ','ShellLeftJ'))
batch('exposed_release_tool_approaches',sh,pairs)
# Bench-fit WS pinion first; then bare stock motor enters axially from rear.
sh=dict(ss);sh['releasedCase']=released_case(3.2);pairs=[]
for dist in(0.,.1,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.,85.):
 key='WSmotorBench'+str(dist);q=ss['WSMotor'].copy();q.translate(V(0,-dist,0));sh[key]=q;pairs.extend((key,n)for n in('releasedCase','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL'))
batch('actual_WS_motor_rear_bench_entry_top_released',sh,pairs)
sh=dict(ss);pairs=[]
for dist in(0.,.1,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.):
 key='WS_pinionFirst'+str(dist);q=ss['WSGearPrint'].copy();q.translate(V(0,0,-dist));sh[key]=q;pairs.extend((key,n)for n in('BatteryCase','GCoins','GCoinRetainerR','GCoinRetainerL'))
batch('actual_WS_pinion_first_into_empty_fork',sh,pairs)
# Seat complete preloaded module on the fixed journal before the fixed sun.
ws={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL'}
later={'ShellRightJ','ShellLeftJ','GArmPlateR','GWSRetainerClip','GBoard_cnc','GBoard_steck','GBoard_stepdown'}
blockers=physical-ws-later;sh={n:ss[n]for n in blockers};pairs=[]
for dist in(0.,.1,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.,85.):
 for n in ws:
  key=n+'Module'+str(dist);q=ss[n].copy();q.translate(V(0,dist,0));sh[key]=q;pairs.extend((key,bb)for bb in blockers)
batch('loaded_WS_module_onto_journal_before_sun',sh,pairs)
sh=dict(ss);pairs=[]
for dist in(0.,.1,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.):
 key='fixedSunEntry'+str(dist);q=ss['GArmPlateR'].copy();q.translate(V(0,dist,0));sh[key]=q;pairs.extend((key,n)for n in physical-{'GArmPlateR','GWSRetainerClip','ShellRightJ','ShellLeftJ'})
batch('fixed_sun_entry_after_loaded_module',sh,pairs)
# Positive stator capture in all axes and both signs of real shaft torque.
sh=dict(ss);pairs=[]
for ax in range(3):
 for sg in(-1,1):
  q=ss['WSMotor'].copy();delta=[0.,0.,0.];delta[ax]=sg*1.;q.translate(V(*delta));key=f'WS_capture{ax}:{sg}';sh[key]=q;pairs.append((key,'BatteryCase'))
for deg in(-1.,1.):
 q=ss['WSMotor'].copy();q.rotate(V(0,0,-b.ws_geom(p)['d']),V(0,1,0),deg);key='WS_torque'+str(deg);sh[key]=q;pairs.append((key,'BatteryCase'))
for ax in range(3):
 for sg in(-1,1):
  q=ss['GXT60'].copy();delta=[0.,0.,0.];delta[ax]=sg*1.;q.translate(V(*delta));key=f'XT_capture{ax}:{sg}';sh[key]=q;pairs.append((key,'PendulumFrame'))
batch('WS_six_axis_torque_and_XT_six_axis_capture',sh,pairs,True)
# Whole stock pair enters/exits its open track with actual integral jaws spread.
sh=dict(ss);sh['releasedFrame']=released_frame(1.8);pairs=[]
for dist in(0.,.1,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.):
 key='XT_pair'+str(dist);q=ss['GXT60'].copy();q.translate(V(0,-dist,0));sh[key]=q;pairs.extend((key,n)for n in physical-{'GXT60','PendulumFrame','ShellRightJ','ShellLeftJ','GBoard_cnc','GBoard_steck','GBoard_stepdown'});pairs.append((key,'releasedFrame'))
batch('whole_mated_XT60_open_track_service',sh,pairs)
sh=dict(ss);sh['releasedFrame']=released_frame(1.8);pairs=[];g=b.xt60_geom(p);female=ss['GXT60'].common(b.box(-100,100,-100,100,-100,g['zf']))
for dist in(0.,.1,.2,.5,1.,2.,4.,8.,16.,24.,40.):
 key='femaleUnplug'+str(dist);q=female.copy();q.translate(V(0,0,-dist));sh[key]=q;pairs.append((key,'releasedFrame'))
batch('female_unplug_after_integral_jaw_release',sh,pairs)
# New geometry is posed analytically, after checking actual document transforms
# at the endpoints and midpoints. This avoids rebuilding unchanged side gears.
def rotate_y(q,angle):
 s=q.copy();s.rotate(V(),V(0,1,0),-angle);return s
g=b.ws_geom(p)
# The retained WS D-shaft and pinion spin relative to the carrier by51:15.
# Full-round shaft and pinion envelopes include EVERY such internal phase,
# while new rigid cradle/coins/covers follow the actual carrier placement.
clearance_envelopes={
 'WSMotor':ss['WSMotor'].fuse(Part.makeCylinder(2.5,p.ws_shaft_length,V(0,g['yf'],-g['d']),V(0,1,0))),
 'WSGearPrint':Part.makeCylinder(p.ws_module*(p.ws_gear_teeth/2+1)+.05,p.ws_gear_width+p.ws_hub_length,V(0,g['gy0'],-g['d']),V(0,1,0))}
r['motion_envelope_contract']={'WSMotor':'Actual complete stator/connector plus uncut full-round stock shaft envelope; contains every D-flat self rotation.', 'WSGearPrint':'Full outer pinion/hub cylinder at0.05mm radial margin contains all self rotation phases; original tooth/sun relation is unchanged and covered by inherited exact native geometry/motion proofs.'}
r['actual_document_WS_pose_equivalence']=[]
for angle in(-90.,-45.,0.,45.,90.):
 m.swing=angle;d.recompute()
 for n in ws:
  expected=rotate_y(clearance_envelopes.get(n,ss[n]),angle);actual=world(n)
  if n in clearance_envelopes:
   missing=actual.cut(expected,1e-8).Volume
   r['actual_document_WS_pose_equivalence'].append({'angle':angle,'part':n,'method':'Conservative occupancy envelope over every internal51:15 self phase','actual_minus_envelope_mm3':missing,'actual_volume_mm3':actual.Volume,'envelope_volume_mm3':expected.Volume,'OCC_fuzzy_tolerance_mm':1e-8})
   assert math.isfinite(missing)and-1e-6<=missing<=1e-5 and expected.Volume>=actual.Volume-1e-5,(n,angle,missing)
  else:
   delta=(sum((q.CenterOfMass*q.Volume for q in expected.Solids),V())/expected.Volume-sum((q.CenterOfMass*q.Volume for q in actual.Solids),V())/actual.Volume).Length;bd=max(abs(getattr(expected.BoundBox,k)-getattr(actual.BoundBox,k))for k in('XMin','XMax','YMin','YMax','ZMin','ZMax'))
   r['actual_document_WS_pose_equivalence'].append({'angle':angle,'part':n,'COM_error_mm':delta,'bounds_error_mm':bd});assert delta<1e-7 and bd<1e-7,(n,angle,delta,bd)
m.swing=0.;d.recompute();write()
sh={n:ss[n]for n in physical-ws};pairs=[]
angles=[-90+1.5*i for i in range(121)]
for angle in angles:
 key='BatteryCase@'+str(angle);sh[key]=rotate_y(case,angle);pairs.extend((key,n)for n in physical-ws)
 for n in ws-{'BatteryCase'}:
  key=n+'@'+str(angle);sh[key]=rotate_y(clearance_envelopes.get(n,ss[n]),angle);pairs.extend((key,bb)for bb in('PendulumFrame','Battery'))
def endstop(pair,v,sh):
 key,sw=pair
 if key in('BatteryCase@90.0','BatteryCase@-90.0')and sw==('GSwitchA'if key=='BatteryCase@90.0'else'GSwitchB'):
  _,_,_,xb1,_=b.switch_dims(p);pl=b._placed(Part.makeCylinder(p.switch_plunger_diameter/2,p.switch_plunger_height,V(xb1-.01,0,0),V(1,0,0)),b.stop_matrix(p,1 if sw=='GSwitchA'else-1));res=sh[key].common(sh[sw]).cut(pl).Volume
  if-1e-6<=res<=.001 and v.volume<=3.5:return'Only the actual endpoint switch plunger is depressed; all switch-body contact remains forbidden.'
batch('full_WS_range_and_halfsteps_changed_interfaces',sh,pairs,allow=endstop)
# New fixed frame versus unchanged drive rotors: place the exact retained
# shapes mathematically. Actual main/side transforms are checked separately
# by the parent motion UI and unchanged prior motion evidence.
sh={'PendulumFrame':frame};pairs=[];mainc=A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0))
for deg in[.5*i for i in range(37)]:
 q=ss['MainGear'].copy();q.rotate(mainc,V(1,0,0),deg);key='MainPhase'+str(deg);sh[key]=q;pairs.append((key,'PendulumFrame'))
for side in('R','L'):
 for deg in[.5*i for i in range(49)]:
  for n,center in [('GArmPinion'+side,V(0,p.arm_axis_y,p.arm_axis_z)),('GArmGear'+side,V())]:
   q=ss[n].copy();q.rotate(center,V(1,0,0),deg);key=n+'Phase'+str(deg);sh[key]=q;pairs.append((key,'PendulumFrame'))
batch('changed_frame_vs_main_and_side_tooth_phases',sh,pairs)
r['ready']=not r['unresolved']and all(q['passed']for q in r['batches'].values());write();print('INTEGRAL_AUDIT_READY',r['ready'],flush=True)
