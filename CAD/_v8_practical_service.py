"""Diagnostic exact saved-native static/release/entry gates for practical V8."""
import os,sys,json,ast,math,hashlib,itertools
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();src=R/'revision_practical_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);m=d.Motion
ct={}
for node in ast.parse((R/'_v8_practical.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(node.value))
physical=ct['PRINTED']|ct['HARDWARE']
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
ss={n:world(n)for n in physical};r={'ready':False,'candidate_sha256':sha(src),'generator_sha256':sha(b.__file__),'probe_sha256':sha(__file__),'batches':{},'material':{},'unresolved':[]}
def write():(O/'practical_service.json').write_text(json.dumps(r,indent=2))
def failure(k,e,t):r.update(exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=failure;write()
def batch(name,sh,pairs,capture=False,allow=None):
 rr=check_pairs(sh,pairs,workers=2);rows=[];hits=[]
 for(a,bb),v in zip(pairs,rr):
  q={'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds};rows.append(q);bad=v.volume<.001 if capture else v.volume>.02
  if bad:
   why=allow((a,bb),v,sh)if allow else None
   if why:q['intentional']=why
   else:hits.append(q)
 r['batches'][name]={'passed':not hits,'pair_count':len(pairs),'rows':rows,'hits':hits}
 if hits:r['unresolved'].append({'batch':name,'hit_count':len(hits)})
 write();print('PRACTICAL_BATCH',name,len(pairs),'hits',len(hits),flush=True)
def output_preload(pair,v,sh):
 if set(pair)in({'GArmR','GSideExtR'},{'GArmL','GSideExtL'})and v.volume<=2.:return'Unchanged original keyed output taper preload.'

bg=b;frame=ss['PendulumFrame'];report=r;r.update(release_states={},protocols={})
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

r['ready']=not r['unresolved']and all(q['passed']for q in r['batches'].values())and all(q['valid']and q['solids']==1 and abs(q['volume_delta'])<.02 for states in r['release_states'].values()for q in states);write();print('PRACTICAL_SERVICE_READY',r['ready'],flush=True)
