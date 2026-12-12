"""V8 integral retention candidate; canonical files are read-only inputs."""
import os,sys,json,hashlib,math,ast,shutil,re,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
import FreeCAD as A,FreeCADGui as G,Part,MeshPart
import ballgen8_layout
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from v8_view import reset_camera
PRINTED=['PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GOutputSpacerR','GOutputSpacerL','GCoinRetainerR','GCoinRetainerL','GSwitchKeeperA','GSwitchKeeperB']
HARDWARE=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins']
PHYSICAL=set(PRINTED)|set(HARDWARE)
V=A.Vector;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
report={'ready':False,'stage':'building','input_sha256':sha(R/'Ball_v8.FCStd'),'generator_sha256':sha(b.__file__),'builder_sha256':sha(__file__),'removed':['GWSRetainerClip'],'press_fit_evidence':'User physically tested stepper press fit and accepts it as pinion retention. All four original pinion bores, hubs, waists, teeth and stock23.5mm shafts are preserved. No thrust forks, keys or grub screws.'}
def write():(O/'practical_build.json').write_text(json.dumps(report,indent=2))
def failure(k,e,t):report.update(stage='failed',exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=failure;write()
d=A.openDocument(str(R/'Ball_v8.FCStd'));p=d.Params;m=d.Motion
for n in('swing','arm_angle_r','arm_angle_l','chassis_angle','shell_angle'):setattr(m,n,0.)
old={n:d.getObject(n).Shape.exportBrepToString()for n in PHYSICAL}
old_shapes={n:d.getObject(n).Shape.copy()for n in PHYSICAL}
for n in report['removed']:
 if d.getObject(n):d.removeObject(n)
# Remove only nonstructural fork additions, before normal dependency recompute.
for n in ('Addition2','Addition3','Addition4'):
 d.PendulumFrame.removeProperty(n)
for n in ('GMainForkReceiver','GSidePinionForkR','GSidePinionForkL'):
 d.removeObject(n)
for o in d.Objects:
 if hasattr(o,'Kind'):o.Proxy=b.Gen.__new__(b.Gen);o.touch()
# Preserve every original keep-out, but apply its23 source operands separately.
# The legacy giant mixed cutter returned a valid-but-empty SourceBase.
d.PendulumFrame.addProperty('App::PropertyString','PracticalSpoolAudit','Construction')
source=b.make(d,'GPracticalFrameSource','PracticalFrameSource',p,'Frame source with all original keep-outs applied sequentially')
original_cutters=list(d.PendulumCutters.Shapes)
for key,target in(('BaseSolids',d.PendulumSolids),('BallSpace',d.PendulumBallSpace)):
 source.addProperty('App::PropertyLinkGlobal',key,'Construction');setattr(source,key,target)
source.addProperty('App::PropertyLinkList','OriginalCutters','Construction');source.OriginalCutters=original_cutters
source.addProperty('App::PropertyString','ConstructionAudit','Construction');d.Pendulum.addObject(source);d.PendulumFrame.SourceBase=source
# These unused legacy mixed-Boolean nodes are replaced by the equivalent
# explicit source above. Preserve all23 individual tool features and sphere.
for name in('PendulumTrimmed','PendulumFrameCut','PendulumCutters'):
 oldnode=d.getObject(name);remaining=[q.Name for q in oldnode.InList if q.TypeId!='App::Part']
 assert not remaining,('Legacy node still referenced',name,remaining)
 d.removeObject(name)
report['removed_unused_legacy_construction']=['PendulumTrimmed','PendulumFrameCut','PendulumCutters']
# Existing integral cradle source links, saddle and top tongues are preserved.
p.side_winder_x=45.5
p.side_winder_length=16.
p.main_winder_x=0.
p.main_winder_y0=-15.7
p.main_winder_y1=-3.7
p.battery_x=float(os.environ.get('V8_PRACTICAL_BATTERY_X','-3.3353530089056087'))
# Side-pinion bending at the 3.2 mm face is about 95 MPa at the stepper's
# 0.43 N·m hold. An 8 mm face brings that to about 38 MPa, under solid PETG.
# The band stays put at its inboard face (x66, clear of the main pinion) and
# grows outboard. Both the ring and the pinion use this width.
p.arm_gear_width=8.
report['arm_gear_face_mm']=float(p.arm_gear_width)
print('INTEGRAL_REBUILD_START',flush=True);d.recompute();print('INTEGRAL_REBUILD_DONE',flush=True)
def shape(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
def center(s):return sum((q.CenterOfMass*q.Volume for q in s.Solids),V())/sum(q.Volume for q in s.Solids)
hardware={'SideMotorR':.280,'SideMotorL':.280,'MainMotor':.280,'WSMotor':.280,'GBoard_cnc':.040,'GBoard_steck':.013,'GBoard_stepdown':.015,'Battery':.080,'PoleBearingR':.012,'PoleBearingL':.012,'GSwitchA':.001,'GSwitchB':.001,'GXT60':.015,'GCoins':.096}
sliced=json.loads((R.parent/'sim/sliced_masses.json').read_text());hardware.update(ShellRightJ=sliced['shell_right']/1000,ShellLeftJ=sliced['shell_left']/1000)
MOVING={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL'}
def moments():
 sh={n:shape(n)for n in PHYSICAL};mom={'fixed':V(),'moving':V()};mass={'fixed':0.,'moving':0.};rows=[]
 for n,s in sorted(sh.items()):
  rho=.553 if n=='PendulumFrame'else .92 if n=='BatteryCase'else .734 if n.startswith('Cap')else .85
  kg=hardware.get(n,rho*s.Volume/1e6);c=center(s);group='moving'if n in MOVING else'fixed';mom[group]+=c*kg;mass[group]+=kg;rows.append({'part':n,'kg':kg,'com':list(c),'body':group})
 for group,n,kg in [('fixed','PendulumFrame',.035),('moving','WSMotor',.005)]:mom[group]+=center(sh[n])*kg;mass[group]+=kg
 return mom,mass,rows
report['balance_iterations']=[]
for i in range(4):
 mom,mass,rows=moments();fx=mom['fixed'].x;report['balance_iterations'].append({'battery_x':float(p.battery_x),'fixed_x_kg_mm':fx});write()
 if abs(fx)<.02:break
 shift=-fx/.089
 assert abs(shift)<1.5,('Unexpected balance move',shift)
 p.battery_x=float(p.battery_x)+shift
 print('BATTERY_BALANCE',i,float(p.battery_x),flush=True);d.recompute()
assert abs(mom['fixed'].x)<.02,('Balance did not converge',mom['fixed'].x)
f,a=mom['fixed'],mom['moving']
def lean(deg):
 t=math.radians(deg);x=f.x+a.x*math.cos(t)-a.z*math.sin(t);z=f.z+a.x*math.sin(t)+a.z*math.cos(t);return math.degrees(math.atan2(x,math.hypot(f.y+a.y,z)))
values=[lean(-90+i*.025)for i in range(7201)]
report['mass_balance']={'moments_kg_mm':{k:list(v)for k,v in mom.items()},'mass_kg':mass,'parts':rows,'lean_extrema_deg':[min(values),max(values)],'difference_deg':abs(min(values)+max(values))}
assert abs(min(values)+max(values))<=.25,('Actual lean mismatch',min(values),max(values))
report['sequential_source_construction']=json.loads(source.ConstructionAudit)
report['source_keepout_residuals_mm3']={q.Name:source.Shape.common(q.Shape,1e-8).Volume for q in source.OriginalCutters}
assert all(math.isfinite(v)and-1e-6<=v<=1e-5 for v in report['source_keepout_residuals_mm3'].values()),report['source_keepout_residuals_mm3']
report['complete_spool_restoration']=json.loads(d.PendulumFrame.PracticalSpoolAudit)
report['battery_x_mm']=float(p.battery_x)
report['flex_geometry']={'caps':{'leaf_thickness_mm':2.,'width_mm':7.6,'free_span_mm':21.5,'effective_hook_span_mm':18.7,'pad_release_mm':1.1,'hook_release_mm':1.1*(18.7/21.5)**2,'positive_engagement_mm':.6,'estimated_outer_fiber_strain':3*2.*(1.1*(18.7/21.5)**2)/(2*18.7**2)},'sun':{'leaf_thickness_mm':2.,'width_mm':5.,'hook_span_mm':11.5,'release_mm':.8,'printed_stub_narrow_tail_extension_mm':2.,'estimated_outer_fiber_strain':3*2.*.8/(2*11.5**2)},'limits':'Small-deflection cantilever estimate for geometry comparison only; physical PETG force/fatigue and printer tolerances need bench checks.'}
report['errors']=[(o.Name,list(o.State))for o in d.Objects if any(s in o.State for s in('Invalid','Error'))]
report['topology']={n:{'valid':d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume}for n in PHYSICAL}
def equal_brep(a,b):
 rx=r'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?'
 aa=[float(x.group())for x in re.finditer(rx,a)];bb=[float(x.group())for x in re.finditer(rx,b)];same=re.sub(rx,'#',a)==re.sub(rx,'#',b)and len(aa)==len(bb);error=max((abs(x-y)for x,y in zip(aa,bb)),default=0.)if same else None
 return {'equivalent':same and error<=1e-9,'exact_bytes':a==b,'same_structure':same,'max_numeric_error':error}
# Save the normally recomputed pending candidate before independent geometry
# equivalence proofs. It remains explicitly unready until those proofs finish.
for o in d.Objects:
 if o.ViewObject and o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in PHYSICAL
for n in('Pendulum','ShellAssembly'):
 d.getObject(n).ViewObject.Visibility=True
 if hasattr(d.getObject(n).ViewObject,'OverrideMaterial'):d.getObject(n).ViewObject.OverrideMaterial=False
labels={'GArmPlateR':'Fixed sun with integral2mm axial release fingers','CapR':'Right cap: two broad long integral outside-release catches','CapL':'Left cap: two broad long integral outside-release catches','GArmLidR':'Right motor lid; pinion retained by unchanged D press fit','GArmLidL':'Left motor lid; pinion retained by unchanged D press fit','GCableRibs':'Three smooth continuous oval cable spools with integral broad caps','BatteryCase':'WS cradle with integral saddle and top-release motor tongues; no pinion thrust fork','MainGear':'Main pinion: unchanged user-tested stock stepper press fit','WSGearPrint':'WS pinion: unchanged stock stepper D press fit','GArmPinionR':'Right side pinion: unchanged stock stepper D press fit','GArmPinionL':'Left side pinion: unchanged stock stepper D press fit'}
for n,label in labels.items():d.getObject(n).Label=label
reset_camera(d,PHYSICAL);G.updateGui();path=O/'Ball_v8.FCStd';d.saveAs(str(path));report.update(stage='candidate_pending_geometry_checks',candidate_sha256=sha(path));write();G.activeDocument().activeView().saveImage(str(O/'practical.png'),1600,1200,'White')
REBUILD={'PendulumFrame','BatteryCase','CapR','CapL','GArmPlateR','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL'}
report['retained_geometry_certificate']={n:equal_brep(d.getObject(n).Shape.exportBrepToString(),old[n])for n in PHYSICAL-REBUILD-{'Battery'}}
def native_payloads(filename):
 with zipfile.ZipFile(filename)as z:
  xml=ET.fromstring(z.read('Document.xml'));out={}
  for obj in xml.findall('./ObjectData/Object'):
   prop=obj.find("./Properties/Property[@name='Shape']/Part")
   if prop is not None:out[obj.get('name')]=z.read(prop.get('file'))
  return out
saved_before=native_payloads(R/'Ball_v8.FCStd');saved_after=native_payloads(path)
for n,q in report['retained_geometry_certificate'].items():
 if saved_before.get(n)and saved_before.get(n)==saved_after.get(n):
  q.update(equivalent=True,method='Byteidentical saved native BREP payload',saved_payload_sha256=hashlib.sha256(saved_after[n]).hexdigest())
 if q['equivalent']:continue
 print('GEOMETRY_DIFFERENCE_CHECK',n,flush=True)
 current=d.getObject(n).Shape.copy();prior=old_shapes[n]
 ab=current.cut(prior,1e-8).Volume;ba=prior.cut(current,1e-8).Volume
 bounds_error=max(abs(getattr(current.BoundBox,k)-getattr(prior.BoundBox,k))for k in('XMin','XMax','YMin','YMax','ZMin','ZMax'));COM_error=(current.CenterOfMass-prior.CenterOfMass).Length
 q.update(candidate_minus_prior_mm3=ab,prior_minus_candidate_mm3=ba,method='Native bidirectional OCC difference at bounded1e-8mm numerical tolerance; no Shape replacement',OCC_fuzzy_tolerance_mm=1e-8,bounds_error_mm=bounds_error,COM_error_mm=COM_error,same_solid_count=len(current.Solids)==len(prior.Solids))
 q['equivalent']=len(current.Solids)==len(prior.Solids)and bounds_error<=1e-7 and COM_error<=1e-7 and all(math.isfinite(x)and-1e-6<=x<=1e-5 for x in(ab,ba))
 write()
report['retained_geometry_byteidentical']={n:q['exact_bytes']for n,q in report['retained_geometry_certificate'].items()}
report['retained_geometry_equivalent']={n:q['equivalent']for n,q in report['retained_geometry_certificate'].items()}
write();assert not report['errors'];assert all(report['retained_geometry_equivalent'].values()),report['retained_geometry_certificate'];assert all(q['valid']and(q['solids']==1 if n in PRINTED else True)for n,q in report['topology'].items())
assert sha(path)==report['candidate_sha256'];report.update(stage='candidate_saved');write()
# Copy exact certified unchanged meshes; mesh only the two modified bodies.
oldmanifest=json.loads((R/'revision_integral_v8/candidate/print_checks/manifest.json').read_text());entries={q['part']:q for q in oldmanifest['parts']};kit=O/'print_checks';kit.mkdir();out=[]
for n in PRINTED:
 if n in('ShellRightJ','ShellLeftJ'):continue
 entry=dict(entries[n]);target=kit/entry['file']
 if n not in REBUILD:
  assert report['retained_geometry_equivalent'][n]
  shutil.copy2(R/'revision_integral_v8/candidate/print_checks'/entry['file'],target)
 else:
  s=d.getObject(n).Shape.copy();mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.025,AngularDeflection=.12,Relative=False);mesh.transform(A.Placement(V(),A.Rotation(V(*entry['orientation_up']),V(0,0,1))).toMatrix());bb=mesh.BoundBox;mesh.translate(-bb.XMin,-bb.YMin,-bb.ZMin);mesh.write(str(target));entry.update(sha256=sha(target),valid=True,solids=1)
 if n=='PendulumFrame':entry['supportnotes']='X-up. External supports required under holder/board faces, smooth broad spool caps, long cap receiver rail and extended printed stub neck/head. Remove supports through open outside and annular front opening before hardware.'
 elif n=='BatteryCase':entry['supportnotes']='Front face down, -Yup. External support under integral saddle, frontplate and top-tongue rear hooks; clean through open motor mouth before hardware. No pinion thrust fork.'
 elif n in('CapR','CapL'):entry['supportnotes']='Axis up as specified. Broad2x7.6mm long integral cap leaves and root shoulders need accessible external supports; remove through open outside before fitting.'
 elif n=='GArmPlateR':entry['supportnotes']='Back face down,+Yup. Open axial slots; support required under inward snap lips. Remove through open center and side slots before installing sun.'
 out.append(entry)
manifest={'version':8,'revision':'practical','model_sha256':report['candidate_sha256'],'generator_sha256':report['generator_sha256'],'builder_sha256':report['builder_sha256'],'parts':out,'printed_stl_count':len(out),'reused_existing':['ShellRightJ','ShellLeftJ']}
(kit/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');report.update(stage='exported',printed=PRINTED,hardware=HARDWARE,exported=len(out));write();print('INTEGRAL_CANDIDATE_EXPORTED',report['candidate_sha256'],'battery_x',float(p.battery_x),'lean',report['mass_balance']['lean_extrema_deg'],flush=True)
