"""Build V7 integral connector retention from the preserved layout release."""
import os,sys,json,hashlib,math,shutil
from pathlib import Path
import FreeCAD as A,FreeCADGui as G,Part,MeshPart
import ballgen7_layout
import ballgen7_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from v7_view import reset_camera
PRINTED=['PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL','GCoinRetainer0','GCoinRetainer1','GSwitchKeeperA','GSwitchKeeperB']
HARDWARE=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins']
PHYSICAL=set(PRINTED)|set(HARDWARE)
V=A.Vector
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
src=R/'revision_integral_v7/candidate/Ball_v7.FCStd';expected='e79867f56cd2642b7dcbb2b13939ced7f0d9ae67c161b304a5c40b97c83bfb7f';assert sha(src)==expected,'Use the preserved layout native as input'
r={'ready':False,'stage':'building','input_sha256':expected,'generator_sha256':b._GENERATOR_REVISION,'builder_sha256':sha(Path(__file__)),'removed':['GWSRetainerClip'],'main_pinion_retention':'Stepper press fit is enough, as tested by the user. All pinion bores, shafts, teeth and hubs are preserved. No pinion thrust clips.'}
def write():(O/'practical_build.json').write_text(json.dumps(r,indent=2))
def fail(k,e,t):r.update(stage='failed',exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=fail;write()
d=A.openDocument(str(src));p=d.Params;pp=b.P(p)
for n in('swing','arm_angle_l','arm_angle_r','chassis_angle','shell_angle'):setattr(d.Motion,n,0.)
old_breps=O/'before_brep';old_breps.mkdir()
for n in PHYSICAL:d.getObject(n).Shape.exportBrep(str(old_breps/(n+'.brep')))
for n in r['removed']:d.removeObject(n)
# Each generator is normally recomputed against the frozen integral source.
for o in d.Objects:
 if hasattr(o,'Kind'):o.Proxy=b.Gen.__new__(b.Gen);o.touch()
for n in('PendulumFrameRaw','SmallMountFrameUnion'):
 d.getObject(n).Proxy=b.FrameUnion.__new__(b.FrameUnion);d.getObject(n).touch()
d.PendulumFrame.Proxy=b.ConnectedFrame.__new__(b.ConnectedFrame);d.PendulumFrame.touch()
p.battery_x=float(os.environ.get('V7_BATTERY_X','-8.988093782320059'))
p.setExpression('main_winder_x',None)
p.main_winder_x=-33.
for name,label in {'GArmLidR':'Right motor hatch lid (press-fit pinion)','GArmLidL':'Left motor hatch lid (press-fit pinion)','GArmPlateR':'Fixed51T sun with integral release leaves','GCapLugsR':'Right broad exterior cap catches','GCapLugsL':'Left broad exterior cap catches','GMainForkAnchors':'Main frame support webs (legacy receiver lands)'}.items():d.getObject(name).Label=label
print('INTEGRAL_RECOMPUTE_START',flush=True);d.recompute();print('INTEGRAL_RECOMPUTE_DONE',flush=True)
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
hw={'SideMotorR':.280,'SideMotorL':.280,'MainMotor':.280,'WSMotor':.280,'GBoard_cnc':.040,'GBoard_steck':.013,'GBoard_stepdown':.015,'Battery':.080,'PoleBearingR':.012,'PoleBearingL':.012,'GSwitchA':.001,'GSwitchB':.001,'GXT60':.015,'GCoins':.096}
sliced=json.loads((R.parent/'sim/sliced_masses.json').read_text());hw.update(ShellRightJ=sliced['shell_right']/1000,ShellLeftJ=sliced['shell_left']/1000)
MOVING={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'}
def center(s):return sum((q.CenterOfMass*q.Volume for q in s.Solids),V())/sum(q.Volume for q in s.Solids)
def measure():
 shapes={n:world(n)for n in PHYSICAL};mom={'fixed':V(),'moving':V()};mass={'fixed':0.,'moving':0.};rows=[]
 for n in sorted(PHYSICAL):
  rho=.553 if n=='PendulumFrame'else .92 if n=='BatteryCase'else .734 if n.startswith('Cap')else .85
  kg=hw.get(n,rho*shapes[n].Volume/1e6);c=center(shapes[n]);g='moving'if n in MOVING else'fixed';mom[g]+=c*kg;mass[g]+=kg;rows.append({'part':n,'kg':kg,'com':list(c),'body':g})
 for g,n,kg in [('fixed','PendulumFrame',.035),('moving','WSMotor',.005)]:mom[g]+=center(shapes[n])*kg;mass[g]+=kg
 return shapes,mom,mass,rows
r['balance_iterations']=[]
for i in range(4):
 sh,mom,mass,rows=measure();fx=mom['fixed'].x;r['balance_iterations'].append({'battery_x_mm':pp.battery_x,'fixed_moment_x_kg_mm':fx});write()
 if abs(fx)<.002:break
 shift=-fx/.089;assert abs(shift)<1.5
 p.battery_x=pp.battery_x+shift
 for o in d.Objects:
  if hasattr(o,'Kind')or o.Name in('PendulumFrameRaw','SmallMountFrameUnion','PendulumFrame'):o.touch()
 print('BALANCE_RECOMPUTE',i,pp.battery_x,flush=True);d.recompute()
assert abs(mom['fixed'].x)<.003,r['balance_iterations']
r['errors']=[(o.Name,list(o.State))for o in d.Objects if any(x in o.State for x in('Invalid','Error'))];assert not r['errors'],r['errors']
r['topology']={n:{'valid':sh[n].isValid(),'solids':len(sh[n].Solids),'volume':sh[n].Volume}for n in sorted(PHYSICAL)}
assert all(q['valid']and q['solids']==(32 if n=='GCoins'else 1)for n,q in r['topology'].items())
f,a=mom['fixed'],mom['moving'];vals=[]
for i in range(7201):
 t=math.radians(-90+i*.025);x=f.x+a.x*math.cos(t)-a.z*math.sin(t);z=f.z+a.x*math.sin(t)+a.z*math.cos(t);vals.append(math.degrees(math.atan2(x,math.hypot(f.y+a.y,z))))
r['mass_balance']={'moments':{k:list(v)for k,v in mom.items()},'mass_kg':mass,'parts':rows,'lean_extrema_deg':[min(vals),max(vals)],'absolute_max_mismatch_deg':abs(min(vals)+max(vals))};assert abs(min(vals)+max(vals))<.25
r['layout']={'battery_x_mm':pp.battery_x,'main_motor_front_x_mm':pp.main_motor_front_x,'main_winder_x_mm':pp.main_winder_x,'main_winder_y_mm':pp.practical_main_coil_y}
assert abs(pp.main_winder_x+33.)<1e-9,'Main coil datum expression must not override the intended service-clear position'
new_breps=O/'after_brep';new_breps.mkdir();r['retained_brep']={}
for n in sorted(PHYSICAL):
 f=new_breps/(n+'.brep');d.getObject(n).Shape.exportBrep(str(f));r['retained_brep'][n]={'before':sha(old_breps/f.name),'after':sha(f),'byte_equal':sha(old_breps/f.name)==sha(f)}
for n,q in r['retained_brep'].items():
 if n in('PendulumFrame','Battery','BatteryCase','GArmLidR','GArmLidL','GArmPlateR','CapR','CapL'):continue
 before=(old_breps/(n+'.brep')).read_text().split();after=(new_breps/(n+'.brep')).read_text().split();assert len(before)==len(after),('Retained BREP topology token count changed',n)
 max_delta=0.;numeric=0
 for left,right in zip(before,after):
  if left==right:continue
  try:delta=abs(float(left)-float(right))
  except ValueError:raise AssertionError(('Retained BREP nonnumeric structure changed',n,left,right))
  assert math.isfinite(delta)and delta<=1e-9,('Retained BREP numerical geometry changed',n,left,right)
  max_delta=max(max_delta,delta);numeric+=1
 q.update(tokenwise_numeric_equivalent=True,numeric_absolute_tolerance=1e-9,max_numeric_delta=max_delta,token_count=len(before),differing_numeric_tokens=numeric)
r['retained_geometry_equivalent']=True
write()
r['working_coils']={}
for name in('R','L','Main'):
 if name=='Main':
  g=b.winder_records(pp)['Main'];desired=b.winder(pp,'y',V(g['x'],sum(g['ys'])/2,0),g['ys'][1]-g['ys'][0],g['z0'],g['z1'])
 else:desired=b.top_winder(pp,1 if name=='R'else -1)
 r['working_coils'][name]={'desired_volume_mm3':desired.Volume,'missing_saved_frame_volume_mm3':desired.cut(sh['PendulumFrame']).Volume,'bounds':[desired.BoundBox.XMin,desired.BoundBox.XMax,desired.BoundBox.YMin,desired.BoundBox.YMax,desired.BoundBox.ZMin,desired.BoundBox.ZMax]}
write();assert all(q['missing_saved_frame_volume_mm3']<.001 for q in r['working_coils'].values()),r['working_coils']
for o in d.Objects:
 if o.ViewObject and o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in PHYSICAL
for n in('Pendulum','ShellAssembly'):d.getObject(n).ViewObject.Visibility=True
reset_camera(d,PHYSICAL);G.updateGui();out=O/'Ball_v7.FCStd';d.saveAs(str(out));r['candidate_sha256']=sha(out);r['stage']='candidate_saved';write()
kit=O/'print_checks';kit.mkdir();old=json.loads((R/'print_screwfree_v7/manifest.json').read_text());parts=[]
for e in old['parts']:
 n=e['part']
 if n in r['removed']:continue
 e=dict(e);f=kit/e['file']
 if n in('PendulumFrame','BatteryCase','GArmPlateR','GArmLidR','GArmLidL','CapR','CapL'):
  s=d.getObject(n).Shape.copy()
  if n=='PendulumFrame':rot=A.Rotation(V(0,1,0),-90)
  elif n in('BatteryCase','GArmPlateR'):rot=A.Rotation(V(1,0,0),90)
  elif n.startswith('GArmLid'):rot=A.Rotation(V(1,0,0),180)
  else:
   rot=A.Rotation(V(0,1,0),90)
   if n.endswith('L'):rot=rot.multiply(A.Rotation(V(0,1,0),180))
  s.Placement=A.Placement(V(),rot)*s.Placement;s.translate(V(0,0,-s.BoundBox.ZMin));mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False);mesh.translate(0.,0.,-mesh.BoundBox.ZMin);mesh.write(str(f));e['sha256']=sha(f)
  if n=='BatteryCase':e['support_notes']='Cradle fork removed. Existing coin floors still need supports withdrawn through the open coin mouths before coins.'
  elif n=='GArmPlateR':e['support_notes']='Integral two2mm leaves rooted separately into sun front face. Print+Y-up. Leaf and hook undersides need accessible support withdrawn radially through open front slit before assembly; D bore remains through-open.'
  elif n.startswith('GArmLid'):e['support_notes']='Redundant thrust fork removed. Original lid motor catches and exposed release leaves remain.'
  elif n.startswith('Cap'):e['support_notes']='Broad2mm thick,7.2mm axial width,20mm tangential exterior cantilevers with full-width root ledges and3x3mm columns. Print outer cap face down. Transverse roots/fingers need exterior supports removed before cap installation.'
 else:
  oldfile=R/'print_screwfree_v7'/e['file'];assert sha(oldfile)==e['sha256'];shutil.copy2(oldfile,f)
 parts.append(e)
assert len(parts)==25
manifest=dict(old);manifest.update(revision='practical',model_sha256=r['candidate_sha256'],generator_sha256=b._GENERATOR_REVISION,builder_sha256=r['builder_sha256'],printed_stl_count=25,parts=parts)
(kit/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');r.update(stage='exported',printed=PRINTED,hardware=HARDWARE,exported=25);write();print('INTEGRAL_V7_EXPORTED',r['candidate_sha256'],r['mass_balance']['lean_extrema_deg'],flush=True)
