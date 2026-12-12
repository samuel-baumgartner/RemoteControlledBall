"""Corrected-checker collision-only replay on the exact final V7 candidate."""
import os,sys,json,hashlib,itertools,re,zipfile,math
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
import ballgen7_functional as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
from v7_view import reset_camera
CHECKER='45ee0ace6d5c2ce55dd30e97ec2bb0603ac7390f9f22f461970195d8d0c941ff'
assert hashlib.sha256((ROOT/'tools/parallel_collision.py').read_bytes()).hexdigest()==CHECKER
physical=set(json.loads((ROOT/'_v7_source_report.json').read_text())['checks']['parts'])
printed={'PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}|{'GCoinRetainer'+str(i) for i in range(6)}
r={'ready':False,'status':'running','checker_sha256':CHECKER,'generator_sha256':bg._GENERATOR_REVISION,'input_sha256':hashlib.sha256((ROOT/'_v7_final_collision_input.FCStd').read_bytes()).hexdigest(),'checks':{},'intentional_contacts':[],'unexpected_hits':[]}
def record(): (OUT/'v7_corrected_replay.json').write_text(json.dumps(r,indent=2))
def failure(kind,value,tb):r.update(ready=False,status='incomplete',exception=str(value));record();sys.__excepthook__(kind,value,tb)
sys.excepthook=failure
bounds={frozenset(('GArmGrub'+s,'GArmPinion'+s)):(9.,11.,'M3x5 thread') for s in ('R','L')}
bounds.update({frozenset(('GArmRetainer'+s,'GSideExt'+s)):(19.,21.,'M3x10 thread') for s in ('R','L')})
bounds.update({frozenset(('GCapScrews','PendulumFrame')):(75.,81.,'Six M3 cap threads'),frozenset(('GMainGrub','MainGear')):(12.,13.,'M3x6 thread'),frozenset(('GWSGrub','WSGearPrint')):(7.5,8.7,'M3x4 thread'),frozenset(('GArmPlateR','PendulumFrame')):(2.8,3.8,'Fixed-sun positive split snap')})
def canonical(name):return next((n for n in sorted(physical,key=len,reverse=True) if name.endswith(n)),name)
def batch(label,shapes,pairs,mode='clear'):
 results=check_pairs(shapes,pairs,workers=4);assert len(results)==len(pairs)
 hits=[]
 for (a,b),v in zip(pairs,results):
  if v.volume<=.05:continue
  row={'sample':label,'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}
  if mode=='capture':continue
  rule=bounds.get(frozenset((canonical(a),canonical(b))))
  if ('swing-90' in a or 'swing90' in a) and canonical(a)=='BatteryCase' and canonical(b) in ('GSwitchA','GSwitchB'):rule=(3.,3.7,'Endstop plunger compression')
  if rule and rule[0]<v.volume<rule[1]:r['intentional_contacts'].append(dict(classification=rule[2],minimum=rule[0],maximum=rule[1],**row))
  else:hits.append(row)
 r['unexpected_hits']+=hits;r['checks'][label]={'pairs':len(pairs),'complete':True,'unexpected_hits':hits};record();return results

def shape(obj):s=obj.Shape.copy();s.Placement=obj.getGlobalPlacement();return s

d=App.openDocument(str(ROOT/'_v7_final_collision_input.FCStd'));p=d.getObject('Params');m=d.getObject('Motion')
assert abs(p.stepdown_d.Value-68.5)<1e-9
for o in d.Objects:
 if o.TypeId=='App::Part':o.ViewObject.Visibility=True
for o in d.Objects:
 if o.ViewObject and o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in physical
view=reset_camera(d,physical);candidate=OUT/'Ball_v7.FCStd';d.saveAs(str(candidate));App.closeDocument(d.Name);d=App.openDocument(str(candidate));p=d.getObject('Params');m=d.getObject('Motion')
view=reset_camera(d,physical);d.saveAs(str(candidate));Gui.updateGui();view.saveImage(str(OUT/'v7_assembly.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();view.saveImage(str(OUT/'v7_interior.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
r['candidate_sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest();r['checks']['camera']=view.getCamera();r['checks']['parts']={n:{'valid':d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume} for n in physical};record()
sh={n:shape(d.getObject(n)) for n in physical}
batch('static',sh,list(itertools.combinations(sorted(physical),2)))
# Both full output samples and dense input rotations use actual saved expressions.
side_steel=[]
for label,angles,dense in [('output',[-45.,-15.,15.,45.],False),('input',sorted(set(list(range(0,361,15))+[70,75,77,80,85,160,165,167,170,175,250,255,257,260,265,340,345,347,350,355])),True)]:
 shapes=dict(sh);pairs=[];contact_pairs=[];gaps={}
 for side in ('R','L'):
  moving={stem+side for stem in ('GArmGear','GSideExt','GArm','GArmRetainer','GArmSpacer','GArmPinion','GArmGrub','SideMotor')}
  for angle in angles:
   output=-angle*float(p.arm_pinion_teeth)/float(p.arm_gear_teeth) if dense else angle
   setattr(m,'arm_angle_'+side.lower(),output);d.recompute();tag=label+side+str(angle)
   for n in moving:shapes[tag+n]=shape(d.getObject(n))
   targets={'GArmPinion'+side,'GArmGrub'+side} if dense else moving
   for n in targets:
    for other in physical-{n}:
     if other in targets and other<n:continue
     pairs.append((tag+n,tag+other if other in moving else other))
   motor=d.getObject('SideMotor'+side);shaft=d.getObject('SideMotor'+side+'ShaftD');steel=shaft.Shape.copy();steel.Placement=motor.getGlobalPlacement().multiply(shaft.Placement)
   key=tag+'steel';shapes[key]=steel;pair=(key,tag+'GArmGrub'+side);pairs.append(pair);contact_pairs.append(pair);gaps[pair]=steel.distToShape(shapes[pair[1]])[0]
  setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
 results=batch('side_'+label,shapes,pairs)
 for pair,value in zip(pairs,results):
  if pair in gaps:side_steel.append({'pose':pair[0],'gap':gaps[pair],'volume':value.volume})
r['checks']['side_steel']=side_steel;record()
# Dense WS replay includes internal moving/moving pairs missed by older scripts.
ws_moving={'BatteryCase','GCoins','WSMotor','WSGearPrint','GWSGrub'}|{'GCoinRetainer'+str(i) for i in range(6)}
shapes=dict(sh);pairs=[];ws_contacts=[];gaps={}
for angle in range(-90,91,3):
 m.swing=angle;d.recompute();tag='swing'+str(angle)
 for n in ws_moving:shapes[tag+n]=shape(d.getObject(n))
 for n in ws_moving:
  for other in physical-ws_moving:pairs.append((tag+n,other))
 for a,b in itertools.combinations(sorted(ws_moving),2):pairs.append((tag+a,tag+b))
 motor=d.getObject('WSMotor');shaft=d.getObject('WSMotorShaftD');steel=shaft.Shape.copy();steel.Placement=motor.getGlobalPlacement().multiply(shaft.Placement);key=tag+'steel';shapes[key]=steel;pair=(key,tag+'GWSGrub');pairs.append(pair);gaps[pair]=steel.distToShape(shapes[pair[1]])[0]
m.swing=0.;d.recompute();results=batch('weight_shift_dense',shapes,pairs)
r['checks']['ws_steel']=[{'pose':a,'gap':gaps[(a,b)],'volume':v.volume} for (a,b),v in zip(pairs,results) if (a,b) in gaps];record()
# Fractional main mesh and actual steel contacts, including carrier rotation.
shapes={};pairs=[];gaps={}
for shell,carrier in ((1.,0.),(2.,0.),(3.,0.),(4.,2.),(1.,2.)):
 m.shell_angle=shell;m.chassis_angle=carrier;d.recompute();tag='main'+str(shell)+'-'+str(carrier)
 for n in ('MainGear','MainMotor','GMainGrub','ShellRightJ'):shapes[tag+n]=shape(d.getObject(n))
 pairs.extend(((tag+'MainGear',tag+'MainMotor'),(tag+'MainGear',tag+'ShellRightJ')))
 motor=d.getObject('MainMotor');shaft=d.getObject('MainMotorShaftD');s=shaft.Shape.copy();s.Placement=motor.getGlobalPlacement().multiply(shaft.Placement);shapes[tag+'steel']=s;pair=(tag+'steel',tag+'GMainGrub');pairs.append(pair);gaps[pair]=s.distToShape(shapes[pair[1]])[0]
m.shell_angle=0.;m.chassis_angle=0.;d.recompute();results=batch('main_fractional',shapes,pairs);r['checks']['main_steel']=[{'pose':a,'gap':gaps[(a,b)],'volume':v.volume} for (a,b),v in zip(pairs,results) if (a,b) in gaps];record()
# Assembly stages and removable retention features.
sh={n:shape(d.getObject(n)) for n in physical};shapes=dict(sh);pairs=[]
for side in ('R','L'):
 for lift in (5.,15.,30.,45.,47.,50.,53.,55.,60.):
  key='side-entry'+side+str(lift);s=sh['SideMotor'+side].copy();s.translate(App.Vector(0,0,lift));shapes[key]=s;pairs.append((key,'PendulumFrame'))
main_rigid=sh['PendulumFrame'].cut(bg.rx(bg.main_latch_hooks(bg.P(p)),p.main_tilt.Value));shapes['main_rigid']=main_rigid;v=App.Rotation(App.Vector(1,0,0),p.main_tilt.Value).multVec(App.Vector(0,-1,0))
obstacles={'main_rigid','SideMotorR','SideMotorL','GArmPinionR','GArmPinionL','GArmGrubR','GArmGrubL'}
for distance in (0.,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
 for n in ('MainMotor','MainGear','GMainGrub'):
  key='main-entry'+str(distance)+n;s=sh[n].copy();s.translate(v*distance);shapes[key]=s
  for other in obstacles:pairs.append((key,other))
for side,sign in (('R',1),('L',-1)):
 for dist in (2.,5.,10.,20.,30.):
  for stem,others in [('PoleBearing',('GSideExt','GArmGear','Cap')),('GArm',('GSideExt',))]:
   key='insert'+stem+side+str(dist);s=sh[stem+side].copy();s.translate(App.Vector(sign*dist,0,0));shapes[key]=s
   for other in others:pairs.append((key,other+side))
# WS module from+Y with its six covers already fitted; fixed sun remains off.
for distance in (0.,.5,1.,2.,5.,10.,20.,40.,60.):
 for n in ws_moving:
  key='ws-entry'+str(distance)+n;s=sh[n].copy();s.translate(App.Vector(0,distance,0));shapes[key]=s;pairs.append((key,'PendulumFrame'))
g=bg.ws_geom(bg.P(p));sun=sh['GArmPlateR'].cut(bg.d_section_cyl(p.ws_key_radius.Value,g['gy1']-1.75,g['gy1']-.85,.15))
for distance in (0.,.5,1.,2.,5.,10.,20.):
 key='sun-entry'+str(distance);s=sun.copy();s.translate(App.Vector(0,distance,0));shapes[key]=s
 for other in ws_moving|{'PendulumFrame'}:pairs.append((key,other))
batch('assembly_insertion',shapes,pairs)
# Tools: side inputs are tightened before the main module and outputs/caps.
shapes=dict(sh);pairs=[];removed={'MainMotor','MainGear','GMainGrub','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','CapR','CapL','GArmLidR','GArmLidL','GArmGrubR','GArmGrubL'}
for side,sign in (('R',1),('L',-1)):
 g=bg.arm_gear_geom(bg.P(p));key='tool'+side;shapes[key]=Part.makeCylinder(1.,30,App.Vector(sign*(g['xg0']-1.5),g['y'],g['z']+2.5-p.shaft_flat_depth.Value+5.5),App.Vector(0,0,1))
 for other in physical-removed:pairs.append((key,other))
batch('side_tool_access',shapes,pairs)
# Explicit positive withdrawal captures and each actual cap screw engagement.
shapes=dict(sh);pairs=[]
for i in range(6):
 for dist in (.3,.5,1.):
  key='cover'+str(i)+'-'+str(dist);s=sh['GCoinRetainer'+str(i)].copy();s.translate(App.Vector(0,-dist,0));shapes[key]=s;pairs.append((key,'BatteryCase'))
for side,sign in (('R',1),('L',-1)):
 for dist in (.3,.5,1.):
  key='ext'+side+str(dist);s=sh['GSideExt'+side].copy();s.translate(App.Vector(sign*dist,0,0));shapes[key]=s;pairs.append((key,'PoleBearing'+side))
values=batch('positive_capture',shapes,pairs,'capture');r['checks']['positive_capture']['blocked_volumes']=[v.volume for v in values]
shapes={'frame':sh['PendulumFrame']};pairs=[]
for i,s in enumerate(d.getObject('GCapScrews').Shape.Solids):shapes['cap'+str(i)]=s;pairs.append(('cap'+str(i),'frame'))
values=check_pairs(shapes,pairs,workers=4);r['checks']['individual_cap_threads']=[v.volume for v in values]
# Endstop engagement must touch only the round plunger, never rigid switch body.
shapes={};pairs=[]
for side,sign in (('A',1),('B',-1)):
 m.swing=sign*90.;d.recompute();a,hh,xb0,xb1,wb=bg.switch_dims(bg.P(p));plunger=bg._placed(Part.makeCylinder(p.switch_plunger_diameter.Value/2,p.switch_plunger_height.Value,App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),bg.stop_matrix(bg.P(p),sign))
 shapes[side+'cradle']=shape(d.getObject('BatteryCase'));shapes[side+'plunger']=plunger;shapes[side+'body']=sh['GSwitch'+side].cut(plunger);pairs.extend(((side+'cradle',side+'plunger'),(side+'cradle',side+'body')))
m.swing=0.;d.recompute();values=check_pairs(shapes,pairs,workers=4);r['checks']['endstop_isolation']=[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)]
r['checks']['invalid_objects']=[o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
r['checks']['proxy_states']={o.Name:{'module':type(o.Proxy).__module__,'revision_matches':o.Proxy.dumps().get('revision')==bg._GENERATOR_REVISION} for o in d.Objects if hasattr(o,'Kind')}
# Keep the exact input geometry artifact immutable during the replay. All live
# motion changes above returned to zero; report checks pertain to this source.
r['ready']=(not r['unexpected_hits'] and not r['checks']['invalid_objects'] and all(v['valid'] and v['volume']>0 and (n not in printed or v['solids']==1) for n,v in r['checks']['parts'].items()) and all(v['gap']<.05 and v['volume']<.01 for name in ('side_steel','ws_steel','main_steel') for v in r['checks'][name]) and len(r['checks']['individual_cap_threads'])==6 and all(12.<v<14. for v in r['checks']['individual_cap_threads']) and all(v>.05 for v in r['checks']['positive_capture']['blocked_volumes']) and all(v['volume']<.01 if v['b'].endswith('body') else 3.<v['volume']<3.7 for v in r['checks']['endstop_isolation']))
r['status']='passed' if r['ready'] else 'failed';record();print('FINAL CORRECTED V7',r['ready'],'unexpected',len(r['unexpected_hits']),flush=True)
