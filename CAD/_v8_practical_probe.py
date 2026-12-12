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
def write():(O/'practical_probe.json').write_text(json.dumps(r,indent=2))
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
batch('all_actual_physical_static',ss,list(itertools.combinations(sorted(physical),2)),allow=output_preload)
# Material-conserving rooted leaf releases measured on the saved printed parts.
leafsets={'sun':('GArmPlateR',b.practical_sun_leaves,0.,.8),'R':('CapR',lambda p,r:b.practical_cap_leaves(p,1,r),0.,1.1),'L':('CapL',lambda p,r:b.practical_cap_leaves(p,-1,r),0.,1.1)}
released={};sh=dict(ss);pairs=[]
for key,(part,fn,_,stroke)in leafsets.items():
 nominal=fn(p,0.);fixed=ss[part].cut(nominal);mat={'nominal_leaf_mm3':nominal.Volume,'actual_saved_leaf_mm3':nominal.common(ss[part]).Volume,'states':[]}
 for amount in(0.,stroke/4,stroke/2,stroke*3/4,stroke):
  leaf=fn(p,amount);q=fixed.fuse(leaf);state={'amount_mm':amount,'valid':q.isValid(),'solids':len(q.Solids),'leaf_volume_change_mm3':leaf.Volume-nominal.Volume,'whole_volume_change_mm3':q.Volume-ss[part].Volume};mat['states'].append(state);name=key+'Release'+str(amount);sh[name]=q
  blockers={'PendulumFrame','BatteryCase'}if key=='sun'else{'PendulumFrame'}
  pairs.extend((name,n)for n in blockers)
 released[key]=q;r['material'][key]=mat
batch('rooted_release_steps_against_real_counterparts',sh,pairs)
# Entry sun with two fingers spread; all existing hardware stays except shells.
sh=dict(ss);pairs=[]
for dist in(0.,.1,.2,.5,1.,2.,3.,4.,5.,6.,8.,10.,12.,16.,24.,32.,40.,60.):
 q=released['sun'].copy();q.translate(V(0,dist,0));key='SunEntry'+str(dist);sh[key]=q;pairs.extend((key,n)for n in physical-{'GArmPlateR','ShellRightJ','ShellLeftJ'})
batch('full_sun_axial_entry_actual_released_fingers',sh,pairs)
sh=dict(ss);pairs=[]
for sg in(-1,1):
 q=ss['GArmPlateR'].copy();q.translate(V(0,sg*1.,0));key='SunAxialCapture'+str(sg);sh[key]=q;pairs.append((key,'PendulumFrame'))
for deg in(-3.,3.):
 q=ss['GArmPlateR'].copy();q.rotate(V(),V(0,1,0),deg);key='SunTorqueCapture'+str(deg);sh[key]=q;pairs.append((key,'PendulumFrame'))
batch('sun_positive_axial_and_D_torque_capture',sh,pairs,True)
# As in the established V8 protocol, preload each rotating ring into its cap
# and insert that pair before the main module, boards, shells and pole output
# hardware. The cap is an axial bearing surface for the ring, so withdrawing
# it alone through an installed ring would be a false assembly requirement.
sh=dict(ss);pairs=[]
later={'ShellRightJ','ShellLeftJ','MainMotor','MainGear','GBoard_cnc','GBoard_steck','GBoard_stepdown'}|{n for n in physical if n.startswith(('GSideExt','GArmR','GArmL','GPoleAdapter','PoleBearing','GOutputSpacer'))and n not in{'GArmLidR','GArmLidL'}}
for side,sg in(('R',1),('L',-1)):
 moving={'Cap'+side,'GArmGear'+side};blockers=physical-moving-later
 for dist in(0.,.1,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.):
  for n in moving:
   q=(released[side]if n.startswith('Cap')else ss[n]).copy();q.translate(V(sg*dist,0,0));key=n+'PreloadedUnitEntry'+str(dist);sh[key]=q;pairs.extend((key,k)for k in blockers)
batch('both_cap_and_ring_preloaded_units_full_released_axial_entry',sh,pairs)

sh=dict(ss);pairs=[]
for side,sg in(('R',1),('L',-1)):
 for sign in(-1,1):
  q=ss['Cap'+side].copy();q.translate(V(sign*sg*1.,0,0));key='Cap'+side+'Capture'+str(sign);sh[key]=q;pairs.append((key,'PendulumFrame'))
batch('both_cap_positive_axial_capture',sh,pairs,True)
# With the fork removed, a complete press-fitted WS motor/pinion pair can
# enter from the open rear while the original top tongues are lifted3.2mm.
nom=b.integral_ws_top_latches(p);releasedCase=ss['BatteryCase'].cut(nom).fuse(b.integral_ws_top_latches(p,3.2));r['WS_roof_release']={'valid':releasedCase.isValid(),'solids':len(releasedCase.Solids),'volume_delta_mm3':releasedCase.Volume-ss['BatteryCase'].Volume};sh=dict(ss);sh['releasedCase']=releasedCase;pairs=[]
for dist in(0.,.1,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.,85.):
 for n in('WSMotor','WSGearPrint'):
  q=ss[n].copy();q.translate(V(0,-dist,0));key=n+'BenchPressfitPair'+str(dist);sh[key]=q;pairs.extend((key,k)for k in('releasedCase','GCoins','GCoinRetainerR','GCoinRetainerL'))
batch('WS_pressfitted_motor_pinion_pair_rear_bench_entry',sh,pairs)
sh=dict(ss);pairs=[]
for ax in range(3):
 for sg in(-1,1):
  q=ss['WSMotor'].copy();dv=[0.,0.,0.];dv[ax]=sg*1.;q.translate(V(*dv));key='WSmotorCapture'+str(ax)+str(sg);sh[key]=q;pairs.append((key,'BatteryCase'))
for deg in(-1.,1.):
 q=ss['WSMotor'].copy();q.rotate(V(0,0,-b.ws_geom(p)['d']),V(0,1,0),deg);key='WSmotorTorque'+str(deg);sh[key]=q;pairs.append((key,'BatteryCase'))
batch('WS_motor_actual_six_axis_and_stator_torque_capture',sh,pairs,True)
ws={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL'};later={'ShellRightJ','ShellLeftJ','GArmPlateR','GBoard_cnc','GBoard_steck','GBoard_stepdown'};blockers=physical-ws-later;sh={n:ss[n]for n in blockers};pairs=[]
for dist in(0.,.1,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.,85.):
 for n in ws:
  q=ss[n].copy();q.translate(V(0,dist,0));key=n+'LoadedJournalEntry'+str(dist);sh[key]=q;pairs.extend((key,k)for k in blockers)
batch('loaded_WS_module_onto_journal_before_sun',sh,pairs)
# Direct exterior pick access reaches the actual broad pads; only the
# contacted free leaf is omitted from the blocker, never its fixed root.
sh=dict(ss);pairs=[];targets=[];he=b.holder_end(p)
for side,sg in(('R',1),('L',-1)):
 nominal=b.practical_cap_leaves(p,sg);fixed=ss['Cap'+side].cut(nominal);sh['fixedCap'+side]=fixed;sh['capLeaves'+side]=nominal
 for i,angle in enumerate(b.CAP_MOUNT_ANGLES):
  rot=A.Rotation(V(1,0,0),angle);point=rot.multVec(V(he-18.4,54.5,0));point.x*=sg;direction=rot.multVec(V(0,1,0));key='CapPadPick'+side+str(i);sh[key]=Part.makeCylinder(.65,40.,point,direction);pairs.extend((key,n)for n in physical-{'Cap'+side,'ShellRightJ','ShellLeftJ'});pairs.append((key,'fixedCap'+side));targets.append((key,'capLeaves'+side))
nominal=b.practical_sun_leaves(p);sh['fixedSun']=ss['GArmPlateR'].cut(nominal);sh['sunLeaves']=nominal
for sg in(-1,1):
 key='SunPadPick'+str(sg);sh[key]=Part.makeCylinder(.65,35.,V(sg*6.5,b.ws_geom(p)['gy1']+7.7,0),V(sg,0,0));pairs.extend((key,n)for n in physical-{'GArmPlateR','ShellRightJ','ShellLeftJ'});pairs.append((key,'fixedSun'));targets.append((key,'sunLeaves'))
batch('actual_1p3mm_pick_corridors_to_four_cap_and_two_sun_release_pads',sh,pairs);batch('actual_release_pick_contacts_real_leaf_material',sh,targets,True)
# Original continuous oval cap and full working body must survive all frame cuts.
sh={'frame':ss['PendulumFrame']};pairs=[];r['winders']=[]
for name,q in zip(('R','L','Main'),b.simple_winder_parts(p)):
 x,y0,y1,floor=b.sf_winder_specs(p)[name];work=b.practical_winder_working(p,name,q)
 key='FullSmoothSpool'+name;sh[key]=work;pairs.append((key,'frame'));r['winders'].append({'name':name,'desired_working_volume_mm3':work.Volume})
rr=check_pairs(sh,pairs,workers=2)
for row,v in zip(r['winders'],rr):row['missing_working_material_mm3']=row['desired_working_volume_mm3']-v.volume
r['ready']=r['WS_roof_release']['valid']and r['WS_roof_release']['solids']==1 and abs(r['WS_roof_release']['volume_delta_mm3'])<.02 and not r['unresolved']and all(q['passed']for q in r['batches'].values())and all(abs(q['missing_working_material_mm3'])<.01 for q in r['winders'])and all(abs(q['actual_saved_leaf_mm3']-q['nominal_leaf_mm3'])<.001 and all(z['valid']and z['solids']==1 and abs(z['leaf_volume_change_mm3'])<.001 and abs(z['whole_volume_change_mm3'])<.02 for z in q['states'])for q in r['material'].values());write();print('PRACTICAL_PROBE_READY',r['ready'],flush=True)
