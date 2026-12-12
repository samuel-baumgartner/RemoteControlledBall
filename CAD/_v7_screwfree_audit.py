"""Exact screwfree V7 checkpoint audit, using the frozen corrected checker."""
import os,sys,json,hashlib,itertools,re,math,ast,time
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
import ballgen7_functional
import ballgen7_screwfree as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
from v7_view import reset_camera
CHECKER='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
assert hashlib.sha256((ROOT/'tools/parallel_collision.py').read_bytes()).hexdigest()==CHECKER
contract={}
for node in ast.parse((ROOT/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for target in node.targets:
   if isinstance(target,ast.Name) and target.id in ('PRINTED','HARDWARE'):contract[target.id]=set(ast.literal_eval(node.value))
printed=contract['PRINTED'];hardware=contract['HARDWARE'];physical=printed|hardware
SRC=ROOT/'validation_v7_screwfree/checkpoint_v5/Ball_v7.FCStd';meta=json.loads(SRC.with_name('v7_screwfree_build.json').read_text())
assert hashlib.sha256(SRC.read_bytes()).hexdigest()==meta['provenance']['candidate_sha256']
assert bg._GENERATOR_REVISION==meta['provenance']['generator_sha256']
r={'ready':False,'status':'running','checker_sha256':CHECKER,'generator_sha256':bg._GENERATOR_REVISION,'input_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'audit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'checks':{},'intentional_contacts':[],'unexpected_hits':[],'limitations':['Printed strength/flex/fit, motor torque and wired operation require physical tests.']}
def record():(OUT/'v7_screwfree_audit.json').write_text(json.dumps(r,indent=2))
def failure(kind,value,tb):r.update(ready=False,status='incomplete',exception=str(value));record();sys.__excepthook__(kind,value,tb)
sys.excepthook=failure

def shape(obj):
 s=obj.Shape.copy();s.Placement=obj.getGlobalPlacement().multiply(obj.Placement.inverse()).multiply(s.Placement);return s

def canonical(name):return next((n for n in sorted(physical,key=len,reverse=True) if name.endswith(n)),name)

def batch(label,shapes,pairs,mode='clear'):
 values=check_pairs(shapes,pairs,workers=4);assert len(values)==len(pairs);hits=[]
 for (a,b),v in zip(pairs,values):
  if not math.isfinite(v.volume) or v.volume < -1e-6:raise RuntimeError('Invalid signed common '+label+':'+a+':'+b+':'+str(v.volume))
  if v.volume<=.05:continue
  row={'sample':label,'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}
  if mode=='capture':continue
  rule=None
  if frozenset((canonical(a),canonical(b)))==frozenset(('GArmPlateR','PendulumFrame')):rule=(2.8,3.8,'Existing fixed-sun positive split snap')
  if ('swing-90' in a or 'swing90' in a) and canonical(a)=='BatteryCase' and canonical(b) in ('GSwitchA','GSwitchB'):rule=(3.,3.7,'Endstop plunger compression')
  if rule and rule[0]<v.volume<rule[1]:r['intentional_contacts'].append(dict(classification=rule[2],minimum=rule[0],maximum=rule[1],**row))
  else:hits.append(row)
 r['unexpected_hits']+=hits;r['checks'][label]={'pairs':len(pairs),'complete':True,'unexpected_hits':hits,'pair_volumes':[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)]};record();return values

def norm_hash(s):
 text=s.exportBrepToString()
 def number(m):
  value=round(float(m.group()),12)
  return format(0. if value==0 else value,'.12f')
 return hashlib.sha256(re.sub(r'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?',number,text).encode()).hexdigest()

def center(s):return sum((q.CenterOfMass*q.Volume for q in s.Solids),App.Vector())/sum(q.Volume for q in s.Solids)
Gui.getMainWindow().show();d=App.openDocument(str(SRC));p=d.getObject('Params');m=d.getObject('Motion')
assert all(d.getObject(n) for n in physical)
for o in d.Objects:
 if o.TypeId=='App::Part':o.ViewObject.Visibility=True
for o in d.Objects:
 if o.ViewObject and o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in physical
before={n:norm_hash(d.getObject(n).Shape) for n in physical}
view=reset_camera(d,physical);candidate=OUT/'Ball_v7.FCStd';d.saveAs(str(candidate));App.closeDocument(d.Name);d=App.openDocument(str(candidate));p=d.getObject('Params');m=d.getObject('Motion')
view=reset_camera(d,physical);d.saveAs(str(candidate));Gui.updateGui();view.saveImage(str(OUT/'v7_screwfree_assembly.png'),1800,1400,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();view.saveImage(str(OUT/'v7_screwfree_interior.png'),1800,1400,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
r['candidate_sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest();r['checks']['camera']=view.getCamera();r['checks']['presentation_geometry_unchanged']={n:norm_hash(d.getObject(n).Shape)==h for n,h in before.items()}
r['checks']['parts']={n:{'valid':d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume} for n in physical}
r['checks']['stock_shafts']={n:float(d.getObject(n).Height) for n in ('SideMotorRShaft','SideMotorLShaft','MainMotorShaft','WSMotorShaft')}
r['checks']['ratios']={n:float(getattr(p,n)) for n in ('arm_gear_teeth','arm_pinion_teeth','ring_teeth','pinion_teeth','ws_sun_teeth','ws_gear_teeth')}
assert all(abs(x-23.5)<1e-8 for x in r['checks']['stock_shafts'].values())
assert abs(float(p.bearing_width)-7.5)<1e-8
assert tuple(int(getattr(p,n)) for n in r['checks']['ratios'])==(75,15,60,20,51,15)
assert len(d.getObject('GCoins').Shape.Solids)==32
assert not any(d.getObject(n) for n in ('GMainGrub','GWSGrub','GArmGrubR','GArmGrubL','GCapScrews','GArmRetainerR','GArmRetainerL'))
record();sh={n:shape(d.getObject(n)) for n in physical}
# Immutable V2 shell and current bearing interface, exact normalized BREP first.
v2=App.openDocument(str(ROOT/'Ball_ringgear_v2.FCStd'));r['checks']['v2_shell']={}
for n in ('ShellRightJ','ShellLeftJ'):
 a,b=sh[n],v2.getObject(n).Shape
 equal=norm_hash(a)==norm_hash(b);r['checks']['v2_shell'][n]={'normalized_brep_equal':equal}
 if not equal:
  values=check_pairs({'a':a,'b':b},[('a','b')],workers=1);r['checks']['v2_shell'][n]['difference']=a.Volume+b.Volume-2*values[0].volume
App.closeDocument(v2.Name);App.setActiveDocument(d.Name);record()
# Direct PCB load path is independent of switch heads. Measure every post.
trimmed=sorted(d.getObject('PendulumTrimmed').Shape.Solids,key=lambda q:q.Volume,reverse=True)
struct={'base':trimmed[0],'pcb':trimmed[1]};pairs=[]
for i,post in enumerate(bg.sf_pcb_bridges(bg.P(p)).Solids):
 key='pcbbridge'+str(i);struct[key]=post;pairs.extend(((key,'base'),(key,'pcb')))
for i,land in enumerate(bg.cap_frame_mounts(bg.P(p)).Solids):
 key='capland'+str(i);struct[key]=land;pairs.append((key,'base'))
struct['pcb_bypass']=bg.sf_pcb_left_bypass(bg.P(p));pairs.extend((('pcb_bypass','base'),('pcb_bypass','pcb')))
for i,receiver in enumerate(bg.sf_main_anchors(bg.P(p)).Solids):
 key='mainreceiver'+str(i);struct[key]=receiver;pairs.append((key,'base'))
values=check_pairs(struct,pairs,workers=3)
r['checks']['structural_roots']=[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)]
r['checks']['pcb_post_section_mm']=[2.6,2.6]
r['checks']['pcb_bridge_sweep_gap_mm']={'front':19.-18.6,'top':49.-46.598222182617306}
record()
batch('static',sh,list(itertools.combinations(sorted(physical),2)))
# Actual saved controls drive gears, extensions, keepers, arm and stock shaft.
r['checks']['actual_motion']=[]
for side in ('R','L'):
 setattr(m,'arm_angle_'+side.lower(),15.);start=time.monotonic();d.recompute();dt=time.monotonic()-start
 expected=App.Rotation(App.Vector(1,0,0),15.).multVec(App.Vector(0,1,0))
 for stem in ('GArmGear','GSideExt','GArm','GArmKeeper','GArmSpacer'):
  o=d.getObject(stem+side);error=(o.Placement.Rotation.multVec(App.Vector(0,1,0))-expected).Length;r['checks']['actual_motion'].append({'part':o.Name,'error':error,'control_seconds':dt})
 setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
# Dense input phases include former screw collision phases even after screws removed.
for label,angles,dense in [('output',[-90.,-45.,-15.,15.,45.,90.],False),('input',sorted(set(list(range(0,361,15))+[70,75,77,80,85,160,165,167,170,175,250,255,257,260,265,340,345,347,350,355])),True)]:
 shapes=dict(sh);pairs=[]
 for side in ('R','L'):
  moving={stem+side for stem in ('GArmGear','GSideExt','GArm','GArmKeeper','GArmSpacer','GArmPinion','SideMotor')}
  for angle in angles:
   setattr(m,'arm_angle_'+side.lower(),-angle/5 if dense else angle);d.recompute();tag=label+side+str(angle)
   for n in moving:shapes[tag+n]=shape(d.getObject(n))
   targets={'GArmPinion'+side} if dense else moving
   for n in targets:
    for other in physical-{n}:
     if other in targets and other<n:continue
     pairs.append((tag+n,tag+other if other in moving else other))
  setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
 batch('side_'+label,shapes,pairs)
# WS includes every moving/moving steel interface plus moving/fixed clearance.
ws_moving={'BatteryCase','GCoins','WSMotor','WSGearPrint','GCoinRetainer0','GCoinRetainer1'}
shapes=dict(sh);pairs=[]
for angle in range(-90,91,3):
 m.swing=angle;d.recompute();tag='swing'+str(angle)
 for n in ws_moving:shapes[tag+n]=shape(d.getObject(n))
 for n in ws_moving:
  for other in physical-ws_moving:pairs.append((tag+n,other))
 for a,b in itertools.combinations(sorted(ws_moving),2):pairs.append((tag+a,tag+b))
m.swing=0.;d.recompute();batch('weight_shift_dense',shapes,pairs)
# Fractional main mesh with shell/carrier differential, actual terminal steel.
shapes={};pairs=[]
for shell,carrier in ((1.,0.),(2.,0.),(3.,0.),(4.,2.),(1.,2.),(0.,10.)):
 m.shell_angle=shell;m.chassis_angle=carrier;d.recompute();tag='main'+str(shell)+'-'+str(carrier)
 for n in ('MainGear','MainMotor','ShellRightJ','PendulumFrame','GMainFork'):shapes[tag+n]=shape(d.getObject(n))
 pairs.extend(((tag+'MainGear',tag+'MainMotor'),(tag+'MainGear',tag+'ShellRightJ'),(tag+'MainGear',tag+'PendulumFrame'),(tag+'MainGear',tag+'GMainFork')))
m.shell_angle=0.;m.chassis_angle=0.;d.recompute();batch('main_fractional',shapes,pairs)
# Check all physical carrier memberships by measured COM, no double WS rotation.
r['checks']['carrier_motion']=[];m.chassis_angle=10.;d.recompute()
SHELL={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'}
for n in physical-{'MainGear','MainMotor'}:
 expected=center(sh[n]);expected=expected if n in SHELL else App.Rotation(App.Vector(1,0,0),10.).multVec(expected)
 r['checks']['carrier_motion'].append({'part':n,'error':(center(shape(d.getObject(n)))-expected).Length})
m.chassis_angle=0.;d.recompute()
# Store no additional mutable model: subsequent evidence uses exact neutral BREP.
sh={n:shape(d.getObject(n)) for n in physical};shapes=dict(sh);pairs=[]
for side in ('R','L'):
 for lift in (0.,1.,2.,3.,5.,10.,15.,20.,30.,35.,45.,47.,50.,53.,55.,60.,80.):
  for stem in ('SideMotor','GArmLid'):
   key='entry'+stem+side+str(lift);s=bg.sf_lid_released(bg.P(p),1 if side=='R' else -1,1.3) if stem=='GArmLid' else sh[stem+side].copy();s.translate(App.Vector(0,0,lift));shapes[key]=s;pairs.append((key,'PendulumFrame'))
   if stem=='GArmLid':
    for other in ('GArmPinion','SideMotor'):pairs.append((key,other+side))
main_rigid=sh['PendulumFrame'].cut(bg.rx(bg.main_latch_hooks(bg.P(p)),float(p.main_tilt)));shapes['main_rigid']=main_rigid
v=App.Rotation(App.Vector(1,0,0),float(p.main_tilt)).multVec(App.Vector(0,-1,0))
for distance in (0.,.5,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
 key='main-entry'+str(distance);s=Part.makeCompound([sh[n] for n in ('MainMotor','MainGear')]);s.translate(v*distance);shapes[key]=s
 for other in ('main_rigid','SideMotorR','SideMotorL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL'):pairs.append((key,other))
shapes['ws_rigid']=sh['BatteryCase'].cut(bg.case_snap(bg.P(p)))
for distance in (0.,.5,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
 key='ws-motor-entry'+str(distance);s=Part.makeCompound([sh[n] for n in ('WSMotor','WSGearPrint')]);s.translate(App.Vector(0,0,-distance));shapes[key]=s;pairs.append((key,'ws_rigid'))
for side,sign in (('R',1),('L',-1)):
 for dist in (2.,5.,10.,20.,30.):
  for stem,others in [('PoleBearing',('GSideExt','GArmGear','Cap')),('GArm',('GSideExt',))]:
   key='insert'+stem+side+str(dist);s=sh[stem+side].copy();s.translate(App.Vector(sign*dist,0,0));shapes[key]=s
   for other in others:pairs.append((key,other+side))
# Complete cradle enters from+Y; fixed sun off until seated.
for distance in (0.,.5,1.,2.,5.,10.,20.,40.,60.):
 for n in ws_moving:
  key='ws-entry'+str(distance)+n;s=sh[n].copy();s.translate(App.Vector(0,distance,0));shapes[key]=s;pairs.append((key,'PendulumFrame'))
g=bg.ws_geom(bg.P(p));sun=sh['GArmPlateR'].cut(bg.d_section_cyl(float(p.ws_key_radius),g['gy1']-1.75,g['gy1']-.85,.15))
for distance in (0.,.5,1.,2.,5.,10.,20.):
 key='sun-entry'+str(distance);s=sun.copy();s.translate(App.Vector(0,distance,0));shapes[key]=s
 for other in ws_moving|{'PendulumFrame'}:pairs.append((key,other))
# Side pinions slideaxially after baremotors seat; mainkey comeslast.
for side,sign in (('R',1),('L',-1)):
 for distance in (0.,.5,1.,2.,3.,5.,8.,12.,20.,35.,47.,50.,53.,60.,80.):
  key='side-pinion-entry'+side+str(distance);s=sh['GArmPinion'+side].copy();s.translate(App.Vector(sign*distance,0,0));shapes[key]=s;pairs.append((key,'PendulumFrame'))
for distance in (0.,.3,.5,1.,2.,3.,5.,10.,20.,35.,50.,70.):
 key='main-key-entry'+str(distance);s=bg.sf_main_fork(bg.P(p),.9);s.translate(App.Vector(0,distance,0));shapes[key]=s
 for other in physical-ws_moving-{'ShellRightJ','ShellLeftJ','GMainFork','GArmPlateR'}:pairs.append((key,other))
batch('assembly_insertion',shapes,pairs)
r['checks']['snap_deflections']={'main_lips_mm':float(p.latch_hook_depth),'ws_hooks_mm':bg.arm_snap_hook_depth(bg.P(p)),'side_lid_leaf':{'length_mm':12.,'thickness_mm':.8,'tip_deflection_mm':1.3,'cantilever_surface_strain_estimate':1.5*.8*1.3/(12**2)},'main_key_leaf':{'length_mm':17.,'thickness_mm':1.4,'tip_deflection_mm':.9*(17/14)**2,'cantilever_surface_strain_estimate':1.5*1.4*(.9*(17/14)**2)/(17**2)},'scope':'Motorhooks excluded onlyfornamedmotorinsertion; lids/mainkey use connecteddeflectedleafgeometry. Physical flexible fit/fatigue remains untested.'}
# Positive axial capture at24rotor phases per interface, not merely neutral.
shapes=dict(sh);pairs=[];P=bg.P(p);ag=bg.arm_gear_geom(P)
shapes['MainFork']=bg.sf_main_fork(P);shapes['WSFork']=bg.sf_ws_fork(P);shapes['SideForkR']=bg.side_lid_fork(P,1);shapes['SideForkL']=bg.side_lid_fork(P,-1)
mainc=App.Rotation(App.Vector(1,0,0),float(p.main_tilt)).multVec(App.Vector(0,-float(p.main_motor_radius),0))
for kind,pinion,fork,c,axis,slips in [('main','MainGear','MainFork',mainc,App.Vector(1,0,0),(-1.,1.)),('ws','WSGearPrint','WSFork',App.Vector(0,0,-g['d']),App.Vector(0,1,0),(-1.,1.)),('sideR','GArmPinionR','SideForkR',App.Vector(0,ag['y'],ag['z']),App.Vector(1,0,0),(-1.,.5)),('sideL','GArmPinionL','SideForkL',App.Vector(0,ag['y'],ag['z']),App.Vector(-1,0,0),(-1.,.5))]:
 for angle in range(0,360,15):
  for slip in slips:
   key=kind+'capture'+str(angle)+'-'+str(slip);s=sh[pinion].copy();s.rotate(c,axis,angle);s.translate(axis*slip);shapes[key]=s;pairs.append((key,fork))
values=batch('fork_capture',shapes,pairs,'capture');r['checks']['fork_capture']['volumes']=[v.volume for v in values]
# Each actualside-lidbarb independentlycaptures; no decorative/absentleaf.
lidshapes={'frame':sh['PendulumFrame']};lidpairs=[]
for side,sign in (('R',1),('L',-1)):
 leaves=bg.sf_lid_leaves(P)
 if sign<0:leaves=bg.sf_lid_left_positive(P,leaves)
 for i,leaf in enumerate(leaves.Solids):
  key='lidleaf'+side+str(i);s=leaf.copy();s.translate(App.Vector(0,0,.5));lidshapes[key]=s;lidpairs.append((key,'frame'))
lidvalues=check_pairs(lidshapes,lidpairs,workers=3);r['checks']['individual_lid_captures']=[v.volume for v in lidvalues];r['checks']['individual_lid_capture_pairs']=[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(lidpairs,lidvalues)]
# Each individual cap catch must engage, rather than a decorative aggregate.
shapes=dict(sh);pairs=[]
for distance in (-.5,.5,1.):
 key='main-key-capture'+str(distance);s=sh['GMainFork'].copy();s.translate(App.Vector(0,distance,0));shapes[key]=s;pairs.append((key,'PendulumFrame'))
for side,sign in (('R',1),('L',-1)):
 for i,clip in enumerate(bg.cap_clip(P,sign).Solids):
  key='capcatch'+side+str(i);s=clip.copy();s.translate(App.Vector(sign*.5,0,0));shapes[key]=s;pairs.append((key,'PendulumFrame'))
 for dist in (.3,.5,1.):
  key='arm-capture'+side+str(dist);s=sh['GArm'+side].copy();s.translate(App.Vector(sign*dist,0,0));shapes[key]=s;pairs.append((key,'GArmKeeper'+side))
  key='ext-capture'+side+str(dist);s=sh['GSideExt'+side].copy();s.translate(App.Vector(sign*dist,0,0));shapes[key]=s;pairs.append((key,'PoleBearing'+side))
for i in range(2):
 for dist in (.3,.5,1.):
  key='coin-cover-capture'+str(i)+'-'+str(dist);s=sh['GCoinRetainer'+str(i)].copy();s.translate(App.Vector(0,-dist,0));shapes[key]=s;pairs.append((key,'BatteryCase'))
for dist in (-.3,.3):
 key='coin-floor'+str(dist);s=sh['GCoins'].copy();s.translate(App.Vector(0,dist,0));shapes[key]=s
 if dist<0:
  for i in range(2):pairs.append((key,'GCoinRetainer'+str(i)))
 else:pairs.append((key,'BatteryCase'))
values=batch('positive_capture',shapes,pairs,'capture');r['checks']['positive_capture']['volumes']=[v.volume for v in values];r['checks']['positive_capture']['labels']=pairs
# Open+Z cable corridors include every surrounding fixed physical item.
shapes=dict(sh);pairs=[];corridors=[]
for name,x in bg.winder_records(P).items():
 xc=x['x'];ya,yb=x['ys'];wire=x['wire'];radius=float(p.winder_radius)+wire/2+.5;z=x['z1']-4.5
 points=[(xc-radius,ya),(xc+radius,ya),(xc-radius,yb),(xc+radius,yb),(xc-radius,(ya+yb)/2),(xc+radius,(ya+yb)/2),(xc,ya-radius),(xc,yb+radius)]
 for i,(xx,yy) in enumerate(points):
  key='wire-entry'+name+str(i);shapes[key]=Part.makeCylinder(wire/2+.3,80.,App.Vector(xx,yy,z));corridors.append({'name':key,'wire':wire,'corridor':wire+.6})
  for other in physical-{'ShellRightJ','ShellLeftJ','GWinderKeeperR','GWinderKeeperL','GWinderKeeperMain'}:pairs.append((key,other))
batch('wire_top_entry',shapes,pairs);r['checks']['wire_top_entry']['corridors']=corridors
# Endpoint switch contact must be limited to its actual moving plunger.
shapes={};pairs=[]
for side,sign in (('A',1),('B',-1)):
 m.swing=sign*90.;d.recompute();a,hh,xb0,xb1,wb=bg.switch_dims(P);plunger=bg._placed(Part.makeCylinder(float(p.switch_plunger_diameter)/2,float(p.switch_plunger_height),App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),bg.stop_matrix(P,sign))
 shapes[side+'cradle']=shape(d.getObject('BatteryCase'));shapes[side+'plunger']=plunger;shapes[side+'body']=sh['GSwitch'+side].cut(plunger);pairs.extend(((side+'cradle',side+'plunger'),(side+'cradle',side+'body')))
m.swing=0.;d.recompute();values=check_pairs(shapes,pairs,workers=4);r['checks']['endstop_isolation']=[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)]
r['checks']['invalid_objects']=[o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
r['checks']['proxy_states']={o.Name:{'module':type(o.Proxy).__module__,'revision_matches':o.Proxy.dumps().get('revision')==bg._GENERATOR_REVISION} for o in d.Objects if hasattr(o,'Kind')}
r['checks']['input_file_unchanged']=hashlib.sha256(SRC.read_bytes()).hexdigest()==r['input_sha256']
r['checks']['neutral_controls']={n:float(getattr(m,n)) for n in bg.Gen.MOTION_FIELDS}
r['ready']=(not r['unexpected_hits'] and not r['checks']['invalid_objects'] and all(r['checks']['presentation_geometry_unchanged'].values()) and all(v['valid'] and v['volume']>0 and (n not in printed or v['solids']==1) for n,v in r['checks']['parts'].items()) and all(v['volume']>10. for v in r['checks']['structural_roots']) and all(v['error']<1e-6 for name in ('actual_motion','carrier_motion') for v in r['checks'][name]) and len(r['checks']['individual_lid_captures'])==4 and all(v>.05 for v in r['checks']['individual_lid_captures']) and all(v>.05 for name in ('fork_capture','positive_capture') for v in r['checks'][name]['volumes']) and all(v['volume']<.01 if v['b'].endswith('body') else 3.<v['volume']<3.7 for v in r['checks']['endstop_isolation']) and all(v['normalized_brep_equal'] or abs(v.get('difference',1))<.01 for v in r['checks']['v2_shell'].values()) and all(v['module']=='ballgen7_screwfree' and v['revision_matches'] for v in r['checks']['proxy_states'].values()))
N=len(physical)
expected_batches={'static':N*(N-1)//2,'side_output':12*(7*(N-1)-21),'side_input':82*(N-1),'weight_shift_dense':61*(6*(N-6)+15),'main_fractional':24,'assembly_insertion':825+12*(N-45),'fork_capture':192,'positive_capture':28,'wire_top_entry':24*(N-5)}
r['gates']={
 'required_batches_complete':all(r['checks'].get(k,{}).get('complete') is True and r['checks'][k].get('pairs')==n and len(r['checks'][k].get('pair_volumes',[]))==n for k,n in expected_batches.items()),
 'no_unexpected_collisions':not r['unexpected_hits'],
 'all_physical_valid':len(r['checks']['parts'])==len(physical) and all(v['valid'] and v['volume']>0 and (n not in printed or v['solids']==1) for n,v in r['checks']['parts'].items()),
 'saved_geometry_unchanged':all(r['checks']['presentation_geometry_unchanged'].values()),
 'all12_roots_positive':len(r['checks']['structural_roots'])==12 and all(v['volume']>10. for v in r['checks']['structural_roots']),
 'actual_motion_coupled':all(v['error']<1e-6 for name in ('actual_motion','carrier_motion') for v in r['checks'][name]),
 'four_lid_leaves_capture':len(r['checks']['individual_lid_captures'])==4 and all(v>.05 for v in r['checks']['individual_lid_captures']),
 'all_forks_and_keepers_capture':all(v>.05 for name in ('fork_capture','positive_capture') for v in r['checks'][name]['volumes']),
 'two_plungers_only_actuate':len(r['checks']['endstop_isolation'])==4 and all(v['volume']<.01 if v['b'].endswith('body') else 3.<v['volume']<3.7 for v in r['checks']['endstop_isolation']),
 'v2_shells_preserved':all(v['normalized_brep_equal'] or abs(v.get('difference',1))<.01 for v in r['checks']['v2_shell'].values()),
 'no_invalid_objects':not r['checks']['invalid_objects'],
 'all_saved_proxies_current_source':all(v['module']=='ballgen7_screwfree' and v['revision_matches'] for v in r['checks']['proxy_states'].values()),
 'input_file_unchanged':r['checks']['input_file_unchanged'],
 'neutral_restored':all(abs(v)<1e-10 for v in r['checks']['neutral_controls'].values())}
r['unresolved']=[k for k,v in r['gates'].items() if not v]
r['ready']=bool(r['ready'] and not r['unresolved'])
r['status']='passed' if r['ready'] else 'failed';record();print('FINAL SCREWFREE V7',r['ready'],'unexpected',len(r['unexpected_hits']),'unresolved',r['unresolved'],flush=True)
