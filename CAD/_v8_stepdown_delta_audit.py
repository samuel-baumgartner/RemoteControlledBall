"""Read-only exact-candidate delta certificate and loss-of-restraint checks.
The prior FCStd is inspected as an archive, never opened with a newer proxy.
Old clearance observations are linked as old measurements, not relabelled.
"""
import os,sys,json,hashlib,math,ast,re,tempfile,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
import v8_existing_mount_release_candidate as release
V=App.Vector
GEN='b9ae1599ee096a8d11cabf921bbdf21ebb5de74d182483f538ed388782e5a453'
OLDGEN='bc042baaa6d7acc2ec31e956ea6e5f32ba4359c632bbde0d14fee22fa2f24033'
OLDHASH='d5b5b6dc0bdd3b51e34b472148edf17a8ca64df94bf7f5e676377501a43d8227'
CHECKER='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
oldpath=R/'backups/v8_before_stepdown_relief_20261101/Ball_v8_d5b5_candidate.FCStd'
newpath=R/'screwfree_v8/stepdown_revised_candidate/Ball_v8.FCStd'
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
assert sha(oldpath)==OLDHASH and sha(bg.__file__)==GEN and sha(R/'tools/parallel_collision.py')==CHECKER
oldsource=(oldpath.parent/'ballgen8_screwfree.py').read_bytes();newsource=Path(bg.__file__).read_bytes();assert hashlib.sha256(oldsource).hexdigest()==OLDGEN and newsource.startswith(oldsource)
contract={}
for node in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):contract[t.id]=set(ast.literal_eval(node.value))
physical=contract['PRINTED']|contract['HARDWARE'];assert len(physical)==57
report={'ready':False,'status':'running','old_model_sha256':OLDHASH,'input_sha256':sha(newpath),'generator_sha256':GEN,'old_generator_sha256':OLDGEN,'helper_sha256':CHECKER,'audit_sha256':sha(__file__),'unresolved':[],'batches':[],'geometry':{},'restraint':{},'source_change':'Exact old source prefix retained; appended only exposed CNC outer-top corner cut and FinalFrame builder rebinding.'}
def save():(O/'v8_stepdown_delta_audit.json').write_text(json.dumps(report,indent=2))
def issue(x):report['unresolved'].append(x);save()
def batch(name,shapes,pairs,mode='clear',tol=.001):
 rows=check_pairs(shapes,pairs,workers=3);assert len(rows)==len(pairs)
 raw=[{'pair':list(pair),'volume_mm3':x.volume,'bounds':x.bounds}for pair,x in zip(pairs,rows)]
 assert all(math.isfinite(x['volume_mm3'])and x['volume_mm3']>=-1e-6 for x in raw)
 report['batches'].append({'name':name,'mode':mode,'pairs':len(pairs),'results':raw});save();print('DELTA_BATCH',name,len(pairs),flush=True)
 if mode=='clear':
  for x in raw:
   if x['volume_mm3']>tol:issue({'batch':name,**x})
 return rows
number=re.compile(rb'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+)(?:[Ee][-+]?\d+)?')
def normalized(data):
 def f(m):
  s=format(float(m[0]),'.12f').rstrip('0').rstrip('.');return ('0'if s in('','-0')else s).encode()
 return number.sub(f,data)
def archive(path):
 z=zipfile.ZipFile(path);root=ET.fromstring(z.read('Document.xml'));objs={o.get('name'):o for o in root.find('ObjectData')};types={o.get('name'):o.get('type')for o in root.find('Objects')};return z,objs,types
def prop(obj,n):return obj.find("./Properties/Property[@name='"+n+"']")
def value(obj,n):
 q=prop(obj,n);return None if q is None else normalized(ET.tostring(q))
oldzip,oldxml,oldtypes=archive(oldpath);newzip,newxml,newtypes=archive(newpath)
assert set(oldxml)==set(newxml)
metadata={'types_equal':oldtypes==newtypes,'placements_equal':True,'expressions_equal':True,'groups_equal':True,'params_equal':True,'differences':[]}
for n in oldxml:
 for field,gate in [('Placement','placements_equal'),('ExpressionEngine','expressions_equal'),('Group','groups_equal')]:
  if value(oldxml[n],field)!=value(newxml[n],field):metadata[gate]=False;metadata['differences'].append([n,field])
for n in('Params','Motion'):
 a={x.get('name'):normalized(ET.tostring(x))for x in oldxml[n].find('Properties')if x.tag=='Property'and x.get('name')not in('Label','Label2','Visibility')}
 b={x.get('name'):normalized(ET.tostring(x))for x in newxml[n].find('Properties')if x.tag=='Property'and x.get('name')not in('Label','Label2','Visibility')}
 if a!=b:metadata['params_equal']=False;metadata['differences'].append([n,'parameter properties'])
report['metadata']=metadata;save();assert all(metadata[x]for x in('types_equal','placements_equal','expressions_equal','groups_equal','params_equal')),str(metadata)
d=App.openDocument(str(newpath));p=bg.P(d.Params)
assert all(abs(float(getattr(d.Motion,n)))<1e-9 for n in('swing','arm_angle_r','arm_angle_l','chassis_angle','shell_angle'))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
ss={n:world(d.getObject(n))for n in physical};frame=ss['PendulumFrame'];report['topology']={n:{'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume}for n,s in ss.items()}
assert all(s.isValid()and s.Volume>0 and(n not in contract['PRINTED']or len(s.Solids)==1)for n,s in ss.items())
with tempfile.TemporaryDirectory(prefix='v8-delta-')as td:
 oldsh={};fallback={};pairs=[]
 for n in sorted(physical):
  of=prop(oldxml[n],'Shape').find('Part').get('file');nf=prop(newxml[n],'Shape').find('Part').get('file');a=oldzip.read(of);b=newzip.read(nf);path=Path(td)/(n+'.brep');path.write_bytes(a);s=Part.Shape();s.importBrep(str(path));o=d.getObject(n);s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;oldsh[n]=s
  row={'old_brep_sha256':hashlib.sha256(a).hexdigest(),'new_brep_sha256':hashlib.sha256(b).hexdigest(),'raw_equal':a==b,'normalized12_equal':normalized(a)==normalized(b),'old_volume':s.Volume,'new_volume':ss[n].Volume}
  report['geometry'][n]=row
  if n!='PendulumFrame'and not row['normalized12_equal']:
   fallback[n+'_old']=s;fallback[n+'_new']=ss[n];pairs.append((n+'_old',n+'_new'))
 if pairs:
  rows=batch('nonFrame_symmetric_difference_fallback',fallback,pairs,'measure')
  for (a,b),x in zip(pairs,rows):
   n=a[:-4];delta=oldsh[n].Volume+ss[n].Volume-2*x.volume;report['geometry'][n]['symmetric_difference_mm3']=delta
   if abs(delta)>.001:issue({'nonFrame_changed':n,'symmetric_difference_mm3':delta})
 oldframe=oldsh['PendulumFrame'];common=batch('actual_Frame_subset_certificate',{'old':oldframe,'new':frame},[('old','new')],'measure')[0].volume
 added=frame.Volume-common;removed=oldframe.Volume-common
 report['frame_subset']={'old_volume':oldframe.Volume,'new_volume':frame.Volume,'common_mm3':common,'new_material_mm3':added,'removed_material_mm3':removed,'tolerance_mm3':.001,'expected_removed_mm3':14.99558}
 if abs(added)>.001 or abs(removed-14.99558)>.001:issue({'invalid_frame_subset':report['frame_subset']})
 # The changed frame still has exactly the targeted openly accessible cut.
 cutter=bg.sf_stepdown_release_clearance(p);rr=batch('Frame_removed_material_inside_exact_open_cutter',{'old':oldframe,'cutter':cutter},[('old','cutter')],'measure')[0].volume
 report['frame_subset']['old_material_in_declared_cutter_mm3']=rr
 if abs(rr-removed)>.001:issue({'removed_region_mismatch':rr-removed})
 save()
# Rerun actual hardware restraints on the new saved Frame, retaining all raw pairs.
def capture(label,cases):
 shapes=dict(ss);pairs=[];groups=[]
 for i,(name,moved,blockers,info)in enumerate(cases):
  key=label+str(i);shapes[key]=moved;start=len(pairs);pairs.extend((key,n)for n in blockers);groups.append((name,start,len(pairs),info))
 rows=batch(label,shapes,pairs,'positive');result=[]
 for name,a,b,info in groups:
  total=sum(x.volume for x in rows[a:b]);result.append({'part':name,**info,'total_common_mm3':total})
  if total<.001:issue({'unrestrained':label,'part':name,**info,'total_common_mm3':total})
 report['restraint'][label]=result;save()
cases=[]
for name in('GBoard_cnc','GBoard_steck','Battery','GXT60','GSwitchA','GSwitchB','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):
 rot=bg.rot(bg.board(p,'cnc'if name=='GBoard_cnc'else'steck')['th']).Rotation if name.startswith('GBoard_')else App.Rotation();blockers=['PendulumFrame']
 if name=='GXT60':blockers.append('GXT60Gate')
 elif name=='GXT60Gate':blockers.append('GXT60')
 elif name.startswith('GSwitchKeeper'):blockers.append('GSwitch'+name[-1])
 elif name.startswith('GSwitch'):blockers.append('GSwitchKeeper'+name[-1])
 for axis in range(3):
  for sign in(-1,1):
   delta=[0,0,0];delta[axis]=sign*.8;s=ss[name].copy();s.translate(rot.multVec(V(*delta)));cases.append((name,s,blockers,{'axis':axis,'sign':sign,'distance':.8}))
capture('fixed54',cases)
cases=[]
for side in('R','L'):
 for name in('GArmLid'+side,'SideMotor'+side):
  blockers=['PendulumFrame','SideMotor'+side if name.startswith('GArmLid')else'GArmLid'+side]
  for axis in range(3):
   for sign in(-1,1):
    delta=[0,0,0];delta[axis]=sign*.5;s=ss[name].copy();s.translate(V(*delta));cases.append((name,s,blockers,{'axis':axis,'sign':sign,'distance':.5}))
capture('side24',cases)
cases=[]
for axis in range(3):
 for sign in(-1,1):
  delta=[0,0,0];delta[axis]=sign*.5;s=ss['MainMotor'].copy();s.translate(V(*delta));cases.append(('MainMotor',s,['PendulumFrame'],{'axis':axis,'sign':sign,'distance':.5}))
capture('main6',cases)
cases=[]
for name,axis,center,blockers in [('SideMotorR',V(1,0,0),V(0,p.arm_axis_y,p.arm_axis_z),['PendulumFrame','GArmLidR']),('SideMotorL',V(1,0,0),V(0,p.arm_axis_y,p.arm_axis_z),['PendulumFrame','GArmLidL']),('MainMotor',V(1,0,0),App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0)),['PendulumFrame']),('WSMotor',V(0,1,0),V(0,0,-p.ws_depth),['BatteryCase','GWSMotorKeeper','PendulumFrame'])]:
 for angle in(-1,1):
  s=ss[name].copy();s.rotate(center,axis,angle);cases.append((name,s,blockers,{'rotation_deg':angle,'axis_world':list(axis),'center_world':list(center)}))
capture('stator_torque8',cases)
# Rigidly transform exact saved WS bodies, no dynamic model recompute.
for angle in range(-90,91,15):
 sh={'PendulumFrame':frame,'BatteryCase':bg.ry(ss['BatteryCase'].copy(),angle),'GWSMotorKeeper':bg.ry(ss['GWSMotorKeeper'].copy(),angle)};pairs=[];groups=[]
 for axis in range(3):
  for sign in(-1,1):
   key=str(axis)+':'+str(sign);delta=[0,0,0];delta[axis]=sign;s=bg.ry(ss['WSMotor'].copy(),angle);s.translate(App.Rotation(V(0,1,0),-angle).multVec(V(*delta)));sh[key]=s;start=len(pairs);pairs.extend((key,n)for n in('PendulumFrame','BatteryCase','GWSMotorKeeper'));groups.append((key,start,len(pairs)))
 rows=batch('WS_stator_orbit_'+str(angle),sh,pairs,'positive')
 for key,a,b in groups:
  total=sum(x.volume for x in rows[a:b]);report['restraint'].setdefault('WS_orbit',[]).append({'angle':angle,'direction':key,'distance':1.,'total_common_mm3':total})
  if total<.001:issue({'unrestrained_WS':angle,'direction':key})
# Real rooted retention builders must remain covered by the actual new Frame.
features={n:world(d.getObject(n))for n in('GMainForkReceiver','GSidePinionForkR','GSidePinionForkL','GCapMounts','GPCBBridges')};features['fixed_ws_journal_and_clip_head']=bg.stub(p)
rows=batch('structural_full_coverage',{'frame':frame,**features},[(n,'frame')for n in features],'measure');report['structural_coverage']=[]
for n,row in zip(features,rows):
 missing=features[n].Volume-row.volume;report['structural_coverage'].append({'feature':n,'volume':features[n].Volume,'covered':row.volume,'missing':missing})
 if abs(missing)>.01:issue({'structural_coverage':n,'missing':missing})
report['winder_structure']=[]
for name,shape in zip(('R','L','Main'),bg.sf_winder_parts(p)):
 x,y0,y1,floor=bg.sf_winder_specs(p)[name];holder=d.HolderCylL.Shape if name=='L'else d.HolderCylR.Shape;root=shape.common(holder);heads=shape.common(bg.box(x-6,x+6,y0-6,y1+6,floor-.09,floor+8.1));rows=batch('winder_roots_'+name,{'frame':frame,'root':root,'heads':heads},[('root','frame'),('heads','frame')],'measure');missing=heads.Volume-rows[1].volume;report['winder_structure'].append({'name':name,'retained_root_mm3':rows[0].volume,'missing_head_mm3':missing})
 if rows[0].volume<=.01 or abs(missing)>.01:issue({'winder_root':name,'missing':missing,'root':rows[0].volume})
# Both board retained rails and actual stock entry on the new saved frame.
cases=[]
for axis in range(3):
 for sign in(-1,1):
  delta=[0,0,0];delta[axis]=sign*.8;s=ss['GBoard_stepdown'].copy();s.translate(bg.rot(bg.board(p,'stepdown')['th']).Rotation.multVec(V(*delta)));cases.append(('GBoard_stepdown',s,['PendulumFrame'],{'axis':axis,'sign':sign,'distance':.8}))
capture('stepdown6',cases)
report['stepdown_release']=[]
for delta in(0,.3,.6,.9,1.2):
 released=frame.copy()if not delta else release.stepdown(bg,p,frame.copy(),delta);row={'release_mm':delta,'valid':released.isValid(),'solids':len(released.Solids),'volume_delta':released.Volume-frame.Volume};report['stepdown_release'].append(row)
 if not row['valid']or row['solids']!=1 or abs(row['volume_delta'])>.02:issue({'stepdown_release_invalid':row})
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GArmRetainerR','GArmRetainerL','GOutputSpacerR','GOutputSpacerL'}
sh=dict(ss);sh['released_frame']=released;pairs=[]
for dist in(0,.2,.5,1,2,4,8,16,32,48,64,80,100):
 key='stepdown'+str(dist);s=ss['GBoard_stepdown'].copy();s.translate(V(-dist,0,0));sh[key]=s
 for n in physical-external-{'GBoard_cnc','GBoard_stepdown','PendulumFrame'}:pairs.append((key,n))
 pairs.append((key,'released_frame'))
batch('actual_stock_stepdown_entry_after_CNC',sh,pairs)
# Keep old measured operating rows intact, with exact explicit bridge conditions.
prior=R/'screwfree_v8/audit_completed_095939/v8_finished_exact_audit.json';oldreport=json.loads(prior.read_text());assert oldreport['ready']and oldreport['input_sha256']==OLDHASH and oldreport['generator_sha256']==OLDGEN and oldreport['helper_sha256']==CHECKER
report['prior_clearance_evidence']={'path':str(prior.relative_to(R)),'sha256':sha(prior),'old_measurements_not_repeated':True,'old_active_batches':len(oldreport['batches']),'old_active_raw_pairs':sum(x['pairs']for x in oldreport['batches']),'source_prefix_equal':True,'conditions':'All56nonFrame geometry and all placements/groups/expressions/Params/Motion invariant; dynamic source prefix unchanged. NewFrame is material subset of old. Therefore intersections of any unchanged transformed body with newFrame cannot increase. Positive captures remeasured separately; old raw numbers remain old observations.'}
stockprior=R/'screwfree_v8/stock_paths_readonly_102131/v8_existing_mounts_readonly.json';stock=json.loads(stockprior.read_text());assert stock['ready']and stock['input_sha256']==OLDHASH
report['prior_ESP_Battery_stock_paths']={'sha256':sha(stockprior),'path':str(stockprior.relative_to(R)),'old_measurements_not_repeated':True,'proof':'ESP uses undeformed Frame: subset certificate preserves its old clear path. Battery release ROI is disjoint from new removal cutter, so identical leaf deformation with material-removal-only stationary frame preserves old stock/tool clearances.'}
# Explicitly certify removal tool is disjoint from actual Battery release ROI.
B=bg.bay_geom(p);root=B['zo0']+p.battery_tongue_length;ym=(B['y0']+B['y1'])/2;tw=p.battery_tongue_width/2;roi=bg.box(B['xb']-p.battery_snap-.2,B['xo']+.1,ym-tw-.001,ym+tw+.001,B['zo0']-.1,root)
batch('Battery_release_ROI_unchanged',{'cutter':bg.sf_stepdown_release_clearance(p),'ROI':roi},[('cutter','ROI')])
report['input_unchanged']=sha(newpath)==report['input_sha256']and sha(bg.__file__)==GEN
report['gates']={'metadata_and_motion_laws_invariant':all(metadata[k]for k in('types_equal','placements_equal','expressions_equal','groups_equal','params_equal')),'all56nonFrame_geometry_proven':all(x['normalized12_equal']or abs(x.get('symmetric_difference_mm3',1))<=.001 for n,x in report['geometry'].items()if n!='PendulumFrame'),'frame_subset':abs(report['frame_subset']['new_material_mm3'])<=.001 and abs(report['frame_subset']['removed_material_mm3']-14.99558)<=.001,'all_batches_complete':all(len(x['results'])==x['pairs']for x in report['batches']),'all_captures_and_paths_pass':not report['unresolved'],'54fixed_capture_cases':len(report['restraint']['fixed54'])==54,'24side_cases':len(report['restraint']['side24'])==24,'6main_cases':len(report['restraint']['main6'])==6,'8torque_cases':len(report['restraint']['stator_torque8'])==8,'78WSorbit_cases':len(report['restraint']['WS_orbit'])==78,'input_unchanged':report['input_unchanged']}
report['ready']=all(report['gates'].values());report['status']='passed'if report['ready']else'failed';save();print('V8_DELTA_READY',report['ready'],report['unresolved'],flush=True)
if not report['ready']:raise RuntimeError('V9delta gates failed')
