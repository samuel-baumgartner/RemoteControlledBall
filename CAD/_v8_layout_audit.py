"""Exact saved V8 layout mechanical, insertion, retention and motion audit."""
import os,sys,json,ast,hashlib,math,itertools,re
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_simple
import ballgen8_layout as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path[:0]=[str(R/'tools'),str(R)]
from parallel_collision import check_pairs
V=A.Vector;SRC=R/'revision_layout_v8/candidate/Ball_v8.FCStd';meta=json.loads(SRC.with_name('layout_build.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SRC)==meta['candidate_sha256']and sha(bg.__file__)==meta['generator_sha256']
assert sha(R/'tools/parallel_collision.py')=='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
ct={}
for x in ast.parse((R/'_v8_layout.py').read_text()).body:
 if isinstance(x,ast.Assign):
  for t in x.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(x.value))
physical=ct['PRINTED']|ct['HARDWARE'];d=A.openDocument(str(SRC));p=bg.P(d.Params);m=d.Motion
report={'ready':False,'candidate_sha256':sha(SRC),'generator_sha256':sha(bg.__file__),'audit_sha256':sha(__file__),'batches':{},'unresolved':[],'release_states':{},'protocols':{}}
def write():(O/'layout_audit.json').write_text(json.dumps(report,indent=2))
def failure(k,e,t):report.update(exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=failure

def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
ss={n:shape(d.getObject(n))for n in physical};frame=ss['PendulumFrame']
def norm(s):
 def num(m):
  v=round(float(m.group()),10);return format(0. if v==0 else v,'.10f')
 return sha_bytes(re.sub(r'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?',num,s.exportBrepToString()).encode())
def sha_bytes(q):return hashlib.sha256(q).hexdigest()
base=A.openDocument(str(R/'Ball_v8.FCStd'));old={n:shape(base.getObject(n))for n in physical};A.setActiveDocument(d.Name)
report['geometry_changed']=[n for n in sorted(physical)if norm(old[n])!=norm(ss[n])]
report['exact_native_delta']={}
for n in sorted(physical):
 identical=norm(old[n])==norm(ss[n])
 if identical:ab=ba=0.;method='Exact normalized nativeBREP identity certificate'
 elif n=='PendulumFrame':ab=ba=None;method='Explicitly rebuiltFrame; no limitedmaterialdelta claim. Actual currentgeometry gated directly by physical/service/motion batches.'
 else:
  ab=ss[n].cut(old[n]).Volume;ba=old[n].cut(ss[n]).Volume;assert math.isfinite(ab)and math.isfinite(ba)and ab>=-.000001 and ba>=-.000001,(n,ab,ba);method='Both directional nativecuts'
 report['exact_native_delta'][n]={'candidate_minus_published_mm3':ab,'published_minus_candidate_mm3':ba,'certificate':method,'placement_same':str(d.getObject(n).getGlobalPlacement())==str(base.getObject(n).getGlobalPlacement()),'expressions_same':d.getObject(n).ExpressionEngine==base.getObject(n).ExpressionEngine}
 write()
report['topology']={n:{'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume}for n,s in ss.items()}
assert all(x['valid']and(x['solids']==1 if n in ct['PRINTED']else True)for n,x in report['topology'].items())
assert len(ss['GCoins'].Solids)==32 and not any(d.getObject(n)for n in('GTrimCoins','GBalancePod','GBalanceCover'))
assert all(type(o.Proxy).__module__=='ballgen8_layout'for o in d.Objects if hasattr(o,'Kind')and o.Kind)
report['stock_shafts']={n:float(d.getObject(n).Height)for n in('MainMotorShaft','WSMotorShaft','SideMotorRShaft','SideMotorLShaft')};assert all(abs(q-23.5)<1e-8 for q in report['stock_shafts'].values())

def batch(label,sh,pairs,mode='clear',allow=None):
 rows=check_pairs(sh,pairs,workers=3);raw=[];hits=[]
 for(a,b),r in zip(pairs,rows):
  entry={'a':a,'b':b,'volume':r.volume,'bounds':r.bounds};raw.append(entry)
  bad=r.volume<.001 if mode=='capture'else r.volume>.03
  if bad:
   why=allow((a,b),r,sh)if allow else None
   if why:entry['intentional']=why
   else:hits.append(entry);report['unresolved'].append({'batch':label,**entry})
 report['batches'][label]={'passed':not hits,'pairs':len(pairs),'hits':hits,'rows':raw};write();print('BATCH',label,len(pairs),'HITS',len(hits),flush=True)

def static_allow(pair,r,sh):
 if set(pair)in({'GArmR','GSideExtR'},{'GArmL','GSideExtL'})and r.volume<=2.:return'Unchanged keyed taper preload, integral output head'
batch('all_physical_static',ss,list(itertools.combinations(sorted(physical),2)),allow=static_allow)
# Every named working windercore/lip must actually survive nativecuts.
# Generated material and actual holder-stock root are separate measured gates.
sh={'frame':frame};pairs=[];capture=[];nominal={}
for name,q in zip(('R','L','Main'),bg.simple_winder_parts(p)):
 x,y0,y1,floor=bg.sf_winder_specs(p)[name];work=q.common(bg.box(x-6,x+6,y0-6,y1+6,floor-.09,floor+8.1));root=q.common(d.getObject('HolderCylL'if name=='L'else'HolderCylR').Shape);sh['work'+name]=work;sh['root'+name]=root;nominal[name]={'working_volume_mm3':work.Volume,'holder_root_volume_mm3':root.Volume};pairs.append(('work'+name,'frame'));capture.append(('root'+name,'frame'))
rr=check_pairs(sh,pairs+capture,workers=3);report['winder_material_coverage']=[]
for i,name in enumerate(('R','L','Main')):
 missing=nominal[name]['working_volume_mm3']-rr[i].volume;row={'name':name,**nominal[name],'missing_working_material_mm3':missing,'actual_holder_root_overlap_mm3':rr[i+3].volume};report['winder_material_coverage'].append(row)
 if missing>.01 or rr[i+3].volume<.01:report['unresolved'].append({'winder_lost_working_material_or_root':row})
write()
# Actual document swing, rebuilt stock shaft pinion and carriers, -90..+90.
ws={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'}
sh={n:ss[n]for n in physical-ws};pairs=[]
wire_names=set()
for name,(x,y0,y1,floor)in bg.sf_winder_specs(p).items():
 inner=3.25;outer=inner+2.+p.raceway_clearance;key='woundWire'+name;sh[key]=bg.sf_stadium(x,y0,y1,outer,floor+.2,floor+2.5).cut(bg.sf_stadium(x,y0,y1,inner,floor+.1,floor+2.6));wire_names.add(key)
for a in range(-90,91,3):
 m.swing=a;d.recompute()
 assert not[(o.Name,str(o.State))for o in d.Objects if any(q in o.State for q in('Invalid','Error'))]
 for n in ws:
  key=n+'@'+str(a);sh[key]=shape(d.getObject(n));pairs.extend((key,b)for b in(physical-ws)|wire_names)
m.swing=0.;d.recompute()
def ws_endstop_allow(pair,r,sh):
 a,sw=pair
 if a in('BatteryCase@90','BatteryCase@-90')and sw==('GSwitchA'if a.endswith('@90')else'GSwitchB'):
  _,_,_,xb1,_=bg.switch_dims(p);pl=bg._placed(Part.makeCylinder(p.switch_plunger_diameter/2,p.switch_plunger_height,V(xb1-.01,0,0),V(1,0,0)),bg.stop_matrix(p,1 if sw=='GSwitchA'else-1));residual=sh[a].common(sh[sw]).cut(pl).Volume
  if -.000001<=residual<.001 and r.volume<=3.5:return'Configured endstop depression, bounded to actual physical plunger; no switch body contact'
batch('actual_WS_61poses_all_fixed',sh,pairs,allow=ws_endstop_allow)
# Main gear with real Dshaft and ring at fractional tooth clocks; long hub also
# checked against the actual fixed frame/fork/boards at every sampled clock.
sh={n:ss[n]for n in physical-{'MainGear','MainMotor'}};pairs=[]
for a in(0.,.5,1.,1.5,2.,2.5,3.,3.5,4.,4.5,5.,5.5,6.,12.,30.):
 m.shell_angle=a;d.recompute();gear='gear@'+str(a);motor='motor@'+str(a);sh[gear]=shape(d.MainGear);sh[motor]=shape(d.MainMotor);pairs.append((gear,motor))
 for n in physical-{'MainGear','MainMotor'}:
  if n in('ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'):
   partner=n+'@'+str(a);sh[partner]=shape(d.getObject(n))
  else:partner=n
  pairs.append((gear,partner))
m.shell_angle=0.;d.recompute();batch('actual_main_extended_hub_15clocks',sh,pairs)
sh=dict(ss);pairs=[]
for side in('R','L'):
 moving={'GArmGear'+side,'GSideExt'+side,'GArm'+side,'GOutputSpacer'+side,'GArmPinion'+side,'SideMotor'+side}
 for a in sorted(set([-90.,-60.,-45.,-30.,-15.,-1.,.5,1.,2.,4.,7.5]+[float(q)for q in range(0,361,15)])):
  setattr(m,'arm_angle_'+side.lower(),a);d.recompute()
  for n in moving:
   key=n+'@'+str(a);sh[key]=shape(d.getObject(n));pairs.extend((key,b)for b in physical-moving)
  pairs.extend((na+'@'+str(a),nb+'@'+str(a))for na,nb in itertools.combinations(sorted(moving),2))
 setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
def side_allow(pair,r,sh):
 bases={n.split('@')[0]for n in pair}
 if bases in({'GArmR','GSideExtR'},{'GArmL','GSideExtL'})and r.volume<=2:return'Unchanged keyed output taper preload at actual paired pose'
batch('actual_side_drives_full_turn_and_fractional_72poses',sh,pairs,allow=side_allow)
# Side motors/pinions and lids precede main module; main must be removed first
# for lid service. Installed main cannot be silently omitted in the protocol.
for side,sg in [('R',1),('L',-1)]:
 assembly_late={'CapR','CapL','GArmGearR','GArmGearL','GSideExtR','GSideExtL','GArmR','GArmL','GPoleAdapterR','GPoleAdapterL','PoleBearingR','PoleBearingL','GOutputSpacerR','GOutputSpacerL'}
 sh={n:ss[n]for n in physical-assembly_late-{'ShellRightJ','ShellLeftJ','MainMotor','MainGear','GMainPinionFork','GBoard_cnc','GBoard_steck','GBoard_stepdown','GArmLid'+side,'SideMotor'+side,'GArmPinion'+side}};pairs=[]
 for z in(0.,.2,.5,1.,2.,4.,8.,12.,20.,30.,40.,60.,85.):
  for n in('SideMotor'+side,'GArmPinion'+side):
   key=n+'@'+str(z);q=ss[n].copy();q.translate(V(0,0,z));sh[key]=q;pairs.extend((key,b)for b in physical if b in sh and '@'not in b)
 batch('side_motor_pinion_top_install_'+side,sh,pairs)
 sh={n:ss[n]for n in physical-{'ShellRightJ','ShellLeftJ','MainMotor','MainGear','GMainPinionFork','GBoard_cnc','GBoard_steck','GBoard_stepdown','GArmLid'+side}};pairs=[];states=[]
 for release in(0.,.325,.65,.975,1.3):
  q=bg.sf_lid_released(p,sg,release);states.append({'release':release,'valid':q.isValid(),'solids':len(q.Solids),'volume_delta':q.Volume-ss['GArmLid'+side].Volume})
 for z in(0.,.2,.5,1.,2.,4.,8.,12.,20.,30.,40.,60.,85.):
  key='lid@'+str(z);q=bg.sf_lid_released(p,sg,1.3);q.translate(V(0,0,z));sh[key]=q;pairs.extend((key,b)for b in physical if b in sh)
 report['release_states']['lid'+side]=states;batch('lid_actual_release_main_out_'+side,sh,pairs)
 report['protocols']['lid'+side]={'pre_remove':['MainMotor','MainGear','GMainPinionFork','GBoard_cnc','GBoard_steck','GBoard_stepdown','ShellRightJ','ShellLeftJ'],'release':1.3,'withdrawal':[0,0,85.],'reason':'Side lids precede centered main module; reverse for service.'}
# Six-axis installed motor/lid captures and stator twist reactions.
sh=dict(ss);pairs=[]
for side in('R','L'):
 for n in('SideMotor'+side,'GArmLid'+side):
  blockers=('PendulumFrame','GArmLid'+side)if n.startswith('SideMotor')else('PendulumFrame','SideMotor'+side)
  for ax in range(3):
   for sg in(-1,1):
    key=f'{n}capture{ax}:{sg}';q=ss[n].copy();v=[0.,0.,0.];v[ax]=sg*.5;q.translate(V(*v));sh[key]=q
    # Union both real blockers so each direction needs at least one contact.
    keyb=f'captureblock:{n}';sh[keyb]=Part.makeCompound([ss[b]for b in blockers]);pairs.append((key,keyb))
for ax in range(3):
 for sg in(-1,1):
  key=f'MainMotorcapture{ax}:{sg}';q=ss['MainMotor'].copy();v=[0.,0.,0.];v[ax]=sg*.5;q.translate(V(*v));sh[key]=q;pairs.append((key,'PendulumFrame'))
for n,axis,c,blockers in [('MainMotor',V(1,0,0),A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0)),['PendulumFrame'])]+[(f'SideMotor{s}',V(1,0,0),V(0,p.arm_axis_y,p.arm_axis_z),['PendulumFrame','GArmLid'+s])for s in('R','L')]:
 for a in(-1.,1.):
  key=n+'twist'+str(a);q=ss[n].copy();q.rotate(c,axis,a);sh[key]=q;keyb=n+'reaction';sh[keyb]=Part.makeCompound([ss[b]for b in blockers]);pairs.append((key,keyb))
batch('actual_stator_and_lid_positive_captures',sh,pairs,'capture')
# Both actual main-latch leaves spread at their existing material root.
# Select real Frame material in raw motor coordinates, never erase a hook.
raw=frame.copy();raw.rotate(V(),V(1,0,0),-p.main_tilt)
mr,c,w,zi,zo,yo,yedge=bg.main_geom(p);root=yedge+p.latch_length
regions=[];leaves=[];background=raw.copy();xa=p.main_latch_x-p.latch_tongue_width/2;xb=p.main_latch_x+p.latch_tongue_width/2
for sg in(-1,1):
 za,zb=sorted((sg*(zi-p.latch_hook_depth-.15),sg*(zi+p.latch_tongue_thickness+.15)))
 roi=bg.box(xa-.01,xb+.01,yedge-2.,root,za,zb);regions.append(roi);leaves.append(raw.common(roi));background=background.cut(roi)
report['main_latch_real_material']={'raw_root_Y_mm':root,'raw_x_bounds':[xa,xb],'selected_leaf_volumes_mm3':[q.Volume for q in leaves]}
states=[]
for amount in(0.,.425,.85,1.275,1.7):
 released=background.copy()
 for sg,leaf in zip((-1,1),leaves):
  mat=A.Matrix();k=-sg*amount/(root-(yedge+2.));mat.A32=k;mat.A34=-k*root;released=released.fuse(leaf.transformGeometry(mat))
 released.rotate(V(),V(1,0,0),p.main_tilt);states.append({'amount':amount,'valid':released.isValid(),'solids':len(released.Solids),'volume_delta':released.Volume-frame.Volume})
report['release_states']['MainMotorLeaves']=states
blockers=physical-{'ShellRightJ','ShellLeftJ','MainMotor','MainGear','GMainPinionFork','GBoard_cnc','GBoard_steck','GBoard_stepdown'};sh={n:ss[n]for n in blockers};sh['PendulumFrame']=released
from _v8_layout_wire_geometry import make_leads
leads,lead_rows=make_leads(bg,p);sh.update(leads);blockers=blockers|set(leads);report['main_entry_with_prelaid_battery_leads']=lead_rows;pairs=[]
for dist in(0.,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.,85.):
 delta=A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-dist,0))
 for n in('MainMotor','MainGear'):
  key=n+'@'+str(dist);q=ss[n].copy();q.translate(delta);sh[key]=q;pairs.extend((key,b)for b in blockers)
batch('main_module_install_actual_both_latch_leaves_spread',sh,pairs)
report['protocols']['MainMotor']={'pre_remove':['ShellRightJ','ShellLeftJ','GMainPinionFork','GBoard_cnc','GBoard_steck','GBoard_stepdown'],'side_motors_and_lids':'remaininstalled','raw_minusY_entry_mm':85.,'actual_lower_latch_tip_spread_mm':1.7,'upper_catch_actual_material':'Removed by native side-hatch/recess, no upper release claimed','root_rawY_mm':root}
# Released wide thrust fork follows direct +Y entry and captures hub.
states=[]
for amount in(0.,.225,.45,.675,.9):
 q=bg.sf_main_fork(p,amount);states.append({'amount':amount,'valid':q.isValid(),'solids':len(q.Solids),'volume_delta':q.Volume-ss['GMainPinionFork'].Volume})
report['release_states']['MainFork']=states
blockers=physical-{'ShellRightJ','ShellLeftJ','GMainPinionFork','GSwitchKeeperA','GBoard_cnc','GBoard_steck','GBoard_stepdown'};sh={n:ss[n]for n in blockers};pairs=[]
for dist in(0.,.2,.5,1.,2.,4.,8.,16.,32.,64.):
 key='fork@'+str(dist);q=bg.sf_main_fork(p,.9);q.translate(V(0,dist,0));sh[key]=q;pairs.extend((key,b)for b in blockers)
batch('main_fork_released_install',sh,pairs)
sh={'fork':ss['GMainPinionFork'],'frame':frame};pairs=[]
for dx in(-1.,1.):
 key='gearEscape'+str(dx);q=ss['MainGear'].copy();q.translate(V(dx,0,0));sh[key]=q;pairs.append((key,'fork'))
for dy in(-.5,.5,1.):
 key='forkEscape'+str(dy);q=ss['GMainPinionFork'].copy();q.translate(V(0,dy,0));sh[key]=q;pairs.append((key,'frame'))
batch('long_hub_and_fork_positive_capture',sh,pairs,'capture')
# Battery real integral wall release, with its new X station included in ROI.
B=bg.bay_geom(p);root=B['zo0']+p.battery_tongue_length;ym=(B['y0']+B['y1'])/2;tw=p.battery_tongue_width/2
region=bg.box(p.battery_x+B['xb']-p.battery_snap-.2,p.battery_x+B['xo']+.1,ym-tw-.001,ym+tw+.001,B['zo0']-.1,root)
background=frame.cut(region);leaf=frame.common(region);states=[]
for amount in(0.,.3,.6,.9,1.2):
 mat=A.Matrix();k=-amount/p.battery_tongue_length;mat.A13=k;mat.A14=-k*root;released=background.fuse(leaf.transformGeometry(mat));states.append({'amount':amount,'valid':released.isValid(),'solids':len(released.Solids),'volume_delta':released.Volume-frame.Volume})
report['release_states']['Battery']=states
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GOutputSpacerR','GOutputSpacerL'}
blockers=physical-external-{'Battery','PendulumFrame'};sh={n:ss[n]for n in blockers};sh['releasedFrame']=released;pairs=[]
for dist in(0.,.2,.5,1.,2.,4.,8.,16.,32.,48.,64.,80.,100.):
 key='battery@'+str(dist);q=ss['Battery'].copy();q.translate(V(0,0,-dist));sh[key]=q;pairs.extend((key,b)for b in blockers|{'releasedFrame'})
batch('shifted_battery_actual_leaf_release_and_full_exit',sh,pairs)
# Actual pick hits original tongue material; remaining rigid frame stays clear.
sh={n:ss[n]for n in physical-external-{'PendulumFrame'}};sh['background']=background;sh['leaf']=leaf;pairs=[]
for shift in(0.,.3,.6,.9,1.2):
 end=V(p.battery_x+B['xb']-.4+shift,ym,B['z0']-1.);start=V(p.battery_x+5.+shift,ym,B['zo0']-20);axis=end-start;key='pick'+str(shift);sh[key]=Part.makeCylinder(.65,axis.Length,start,axis.normalize());pairs.extend((key,b)for b in physical-external-{'PendulumFrame'});pairs.append((key,'background'))
batch('shifted_battery_bottom_pick_access',sh,pairs);batch('shifted_battery_pick_target',sh,[('pick0.0','leaf')],'capture')
# ESP top-finger deformation and removal is a separate exact-hash gate.
# A rigid hinge falsely collides with its deliberate snap fingers.
report['required_external_gate']='esp_release_probe.json: actual rooted top-finger release and board path on this identical candidate SHA'
# Every changed fixed stock body must still have real six-axis contacts.
sh={'frame':frame};pairs=[]
for n in('Battery','GBoard_steck'):
 rotation=bg.rot(bg.board(p,'steck')['th']).Rotation if n.startswith('GBoard')else A.Rotation()
 for ax in range(3):
  for sg in(-1,1):
   key=n+'capture'+str(ax)+str(sg);q=ss[n].copy();v=[0.,0.,0.];v[ax]=sg*.8;q.translate(rotation.multVec(V(*v)));sh[key]=q;pairs.append((key,'frame'))
batch('shifted_battery_and_board_six_axis_captures',sh,pairs,'capture')
# Preserve fixed XT60/gate's actual seating and prior checked release path.
sh={n:ss[n]for n in physical-external-{'GXT60','GXT60Gate'}};pairs=[]
for dist in(0.,.5,1.,2.,4.,8.,16.,32.,60.):
 key='xt@'+str(dist);q=ss['GXT60'].copy();q.translate(V(0,-dist,0));sh[key]=q;pairs.extend((key,b)for b in physical-external-{'GXT60','GXT60Gate'})
batch('XT60_existing_fixed_track_entry',sh,pairs)
sh={n:ss[n]for n in physical-external-{'GXT60Gate'}};pairs=[]
for i,(slide,lower)in enumerate([(x,0.)for x in(0.,.3,.5,1.,2.,4.,6.,8.,10.)]+[(10.,x)for x in(2.,4.,8.,16.,24.,40.)]):
 raw=bg.sf_xt60_gate_raw(bg.xt60_geom(p),p,.3);raw.translate(V(0,-slide,-lower));key='gate@'+str(i);sh[key]=bg._xt60_centered(p,raw);pairs.extend((key,b)for b in physical-external-{'GXT60Gate'})
batch('XT60_existing_gate_actual_release_exit',sh,pairs)
# Already-connected cable enters from the open straight centre before shells.
sh=dict(ss);entry=[];capture=[]
for name,(x,y0,y1,floor)in bg.sf_winder_specs(p).items():
 sign=-1 if name=='L'else 1;key='portal'+name;sh[key]=Part.makeCylinder(1.,115.-floor-.2,V(x+sign*4.25,(y0+y1)/2,floor+.2),V(0,0,1));entry.extend((key,n)for n in physical-{'ShellRightJ','ShellLeftJ'})
 inner=3.25;outer=inner+2.+p.raceway_clearance;q=bg.sf_stadium(x,y0,y1,outer,floor+.2,floor+2.5).cut(bg.sf_stadium(x,y0,y1,inner,floor+.1,floor+2.6));q.translate(V(0,0,5));key='lifted'+name;sh[key]=q;capture.append((key,'PendulumFrame'))
batch('connected_2mm_cable_open_top_entry',sh,entry);batch('winder_rigid_loop_lift_capture',sh,capture,'capture')
report['ready']=not report['unresolved']and all(x['valid']and x['solids']==1 and abs(x['volume_delta'])<.02 for rows in report['release_states'].values()for x in rows);write();print('V8_LAYOUT_AUDIT_READY',report['ready'],'issues',len(report['unresolved']),flush=True)
