"""Private V7 screwfree migration. Never writes the project's canonical CAD.

Run remote-work cad-gui CAD/_v7_screwfree.py. A checkpoint is diagnostic until
its exact candidate passes the separate mechanical audit and fresh GUI checks.
"""
import os,sys,json,hashlib,math,re,itertools
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part,MeshPart
import ballgen7_functional
import ballgen7_screwfree as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from v7_view import reset_camera
PRINTED=['PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL','GCoinRetainer0','GCoinRetainer1','GArmKeeperR','GArmKeeperL','GWinderKeeperR','GWinderKeeperL','GWinderKeeperMain','GMainFork','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate']
HARDWARE=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins']
PHYSICAL=set(PRINTED)|set(HARDWARE)
INPUT=ROOT/'backups/screwfree_v7_20261031/Ball_v7.bolted-validated.FCStd'
report={'ready':False,'status':'building','unresolved':['Mechanical and fresh GUI audits pending.'],'revision':'V7 screwfree lower ballast','checks':{},'provenance':{'input_sha256':hashlib.sha256(INPUT.read_bytes()).hexdigest(),'generator_sha256':hashlib.sha256(Path(bg.__file__).read_bytes()).hexdigest(),'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'collision_sha256':hashlib.sha256((ROOT/'tools/parallel_collision.py').read_bytes()).hexdigest()},'limitations':['CAD does not prove printed strength, motor torque, cable reliability or physical operation.','All snap fits require printer/material calibration and physical fit testing.']}
def write(): (OUT/'v7_screwfree_build.json').write_text(json.dumps(report,indent=2))
def fail(kind,error,trace):
 report.update(status='failed',ready=False);report['unresolved']=[str(error)];write();sys.__excepthook__(kind,error,trace)
sys.excepthook=fail
write();Gui.getMainWindow().show();print('Opening immutable bolted V7 baseline',flush=True)
d=App.openDocument(str(INPUT));p=d.getObject('Params');m=d.getObject('Motion');m.Label='Motion'
for field in bg.Gen.MOTION_FIELDS:setattr(m,field,0.)
original_shell={n:d.getObject(n).Shape.exportBrepToString() for n in ('ShellRightJ','ShellLeftJ')}
# Remove the actual old hardware and now-unused covers before rebinding proxies.
removed=['GCapScrews','GMainGrub','GWSGrub','GArmGrubR','GArmGrubL','GArmRetainerR','GArmRetainerL','GCoinRetainer2','GCoinRetainer3','GCoinRetainer4','GCoinRetainer5']
for name in removed:
 if d.getObject(name):d.removeObject(name)
report['removed_objects']=removed
p.setExpression('arm_gear_gap',None);p.arm_gear_gap=9.5
# Lift striker contact6mm above the rear coin-loading bores. Both existing
# switch mounts retain positive2.15mm+ roots into the directly rooted PCBstand.
p.ws_switch_z=-27.
# Existing external bearing/journal/arm faces remain fixed; only internal gear
# plane moves1mm to make room for a positive fork, replacing the radial screws.
for obj in d.Objects:
 if hasattr(obj,'Kind'):
  if obj.Kind not in bg.BUILDERS:raise RuntimeError('Obsolete builder remains: '+obj.Name+':'+obj.Kind)
  if obj.getTypeIdOfProperty('Params')!='App::PropertyLinkGlobal':
   obj.removeProperty('Params');obj.addProperty('App::PropertyLinkGlobal','Params','Generator');obj.Params=p
  if obj.Kind in bg.Gen.SWING_BUILDERS:
   if 'Motion' not in obj.PropertiesList:obj.addProperty('App::PropertyLinkGlobal','Motion','Generator')
   obj.Motion=m
  elif 'Motion' in obj.PropertiesList:obj.removeProperty('Motion')
  obj.Proxy=bg.Gen.__new__(bg.Gen)
raw=d.getObject('PendulumFrameRaw');raw.Proxy=bg.FrameUnion.__new__(bg.FrameUnion)
frame=d.getObject('PendulumFrame');frame.Proxy=bg.ConnectedFrame.__new__(bg.ConnectedFrame)
for side in ('R','L'):
 o=bg.make(d,'GArmKeeper'+side,'ArmRetainer'+side,p,'Arm '+side+' removable printed C keeper')
 d.getObject('Pendulum').addObject(o)
 o.setExpression('.Placement','placement(vector(0 mm;0 mm;0 mm); rotation(vector(1;0;0); <<Motion>>.arm_angle_'+side.lower()+'))')
 d.getObject('GArm'+side).Label='Arm '+side+' keyed taper, removable printed keeper'
 d.getObject('GArmLid'+side).Label='Side motor lid '+side+' with integral thrust fork'
for name in ('R','L','Main'):
 o=bg.make(d,'GWinderKeeper'+name,'WinderKeeper'+name,p,'Cable winder '+name+' removable open strap')
 d.getObject('Pendulum').addObject(o)
fork=bg.make(d,'GMainFork','MainFork',p,'Main pinion removable flat thrust key')
anchors=bg.make(d,'GMainForkAnchors','MainForkAnchors',p,'Open main key receiver channels outside side-motor insertion')
lid_lands=bg.make(d,'GLidCounterfaces','LidCounterfaces',p,'Positive side-lid snap counterfaces')
d.getObject('Pendulum').addObject(fork)
d.getObject('Pendulum').addObject(anchors)
d.getObject('Pendulum').addObject(lid_lands)
bridges=bg.make(d,'GPCBBridges','PCBBridges',p,'Direct upper PCB stand to holder structural bridges')
d.getObject('Pendulum').addObject(bridges);raw.Shapes=list(raw.Shapes)+[anchors,bridges,lid_lands]
# Named small-mount relief is applied after the existing raw source union,
# so other frame inputs cannot reclose exposed release/support channels.
small=bg.make(d,'GSmallMountCutters','SmallMountCutters',p,'Open PCB/switch assembly and print-support channels')
cnc_leaf=bg.make(d,'GCNCEntryLeaf','CNCLeaf',p,'Exposed positive-Y CNC entry leaf')
esp_leaf=bg.make(d,'GESPEntryLeaf','ESPLeaf',p,'Exposed ESP top-edge leaf with rear load spine')
bypass=bg.make(d,'GPCBLeftBypass','PCBLeftBypass',p,'Full2.6mm PCB-stand bypass outside CNC release opening')
cut=d.addObject('Part::Cut','SmallMountFrameCut');cut.Base=raw;cut.Tool=small;cut.Refine=False
checked=d.addObject('PartDesign::FeaturePython','SmallMountFrameUnion');bg.FrameUnion(checked,[cut,cnc_leaf,esp_leaf,bypass]);frame.Source=checked
for obj in (small,cnc_leaf,esp_leaf,bypass,cut,checked):d.getObject('Pendulum').addObject(obj)
for side in ('A','B'):
 o=bg.make(d,'GSwitchKeeper'+side,'SwitchKeeper'+side,p,'Switch '+side+' removable keyed front keeper, exposed release paddle');d.getObject('Pendulum').addObject(o)
o=bg.make(d,'GXT60Gate','XT60Gate',p,'XT60 removable lower gate; release before unplugging');d.getObject('Pendulum').addObject(o)
report['named_rim_removal']={'source':'output-holder rim strips isolated by1mm gear-plane relocation','measured_pretrim_volumes_mm3':[39.26873621693161,39.268736216931536],'regions':[[72.7,74.5,-32.75,-28.755844122715704,-4.005844122715723,15.673669920923968],[-74.5,-72.7,-32.75,-28.755844122715715,-4.005844122715757,15.673669920923949]],'reason':'Disconnected strips beyond gear plane, outside all newcap lands and remote from bearings; no bearing/gear/cap load path retained by them.'}
d.getObject('GCapFrameMounts').Label='Two opposing open cap snap lands per side'
# Two new coin covers retain all32 coins in the two useful lower banks.
for i in range(2):d.getObject('GCoinRetainer'+str(i)).Label='Lower16-coin bank '+str(i+1)+' removable snap cover'
# Fixed document-global links prevent group operations stealing Params.
for n in PHYSICAL:
 parent='ShellAssembly' if n in {'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'} else 'Pendulum'
 o=d.getObject(n)
 if o is None:raise RuntimeError('Missing physical part '+n)
 d.getObject(parent).addObject(o)
for group in d.Objects:
 if group.TypeId=='App::Part':
  for var in (p,m):
   if var in group.Group:group.removeObject(var)
# All source geometry regenerates normally. New Proxy instances deliberately
# invalidate saved caches; no touched state is purged or falsely marked clean.
for o in d.Objects:
 if hasattr(o,'Kind') or o in (raw,frame):o.touch()
print('Full screwfree geometry recompute',flush=True);d.recompute();print('Full recompute returned',flush=True)
report['checks']['invalid_objects']=[o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
report['checks']['parts']={n:{'valid':not d.getObject(n).Shape.isNull() and d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume} for n in PHYSICAL}
report['checks']['frame_diagnostics']=list(raw.UnionDiagnostics)
report['checks']['shell_unchanged_exact_brep']={n:d.getObject(n).Shape.exportBrepToString()==s for n,s in original_shell.items()}
report['checks']['groups']={n:[x.Name for x in d.getObject(n).Group] for n in ('Pendulum','ShellAssembly')}
report['checks']['motion_links']={o.Name:o.Kind for o in d.Objects if 'Motion' in o.PropertiesList}
report['checks']['no_metal_fasteners']=not any(d.getObject(n) for n in removed[:7])
d.saveAs(str(OUT/'Ball_v7_geometry_checkpoint.FCStd'))
# Reference material is a single uniform material per physical part, avoiding
# stale per-face arrays after topology changes. Parent visibility comes first.
v5=App.openDocument(str(ROOT/'Ball_v5.FCStd'))
borrow={'GArmGearR':'MainGear','GArmGearL':'MainGear','GArmPinionR':'MainGear','GArmPinionL':'MainGear','GArmLidR':'CapR','GArmLidL':'CapL','GPoleAdapterR':'CapR','GPoleAdapterL':'CapL','GArmSpacerR':'GSideExtR','GArmSpacerL':'GSideExtL','GArmPlateR':'GArmR'}
for n in ('GCoinRetainer0','GCoinRetainer1','GArmKeeperR','GArmKeeperL','GWinderKeeperR','GWinderKeeperL','GWinderKeeperMain','GMainFork','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):borrow[n]='GArmR'
for n in ('Pendulum','ShellAssembly'):d.getObject(n).ViewObject.Visibility=True
for o in d.Objects:
 vo=o.ViewObject
 if vo is None:continue
 ref=v5.getObject(borrow.get(o.Name,o.Name))
 if ref and hasattr(vo,'ShapeAppearance') and hasattr(ref.ViewObject,'ShapeAppearance'):vo.ShapeAppearance=[ref.ViewObject.ShapeAppearance[0]]
 if hasattr(vo,'OverrideMaterial'):vo.OverrideMaterial=False
 if hasattr(vo,'DisplayMode') and 'Flat Lines' in vo.listDisplayModes():vo.DisplayMode='Flat Lines'
 if o.TypeId!='App::Part':vo.Visibility=o.Name in PHYSICAL
App.closeDocument(v5.Name);App.setActiveDocument(d.Name)
for n in ('GArmKeeperR','GArmKeeperL','GCoinRetainer0','GCoinRetainer1','GWinderKeeperR','GWinderKeeperL','GWinderKeeperMain','GMainFork','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):
 vo=d.getObject(n).ViewObject;mat=vo.ShapeAppearance[0];mat.DiffuseColor=(1.,.65,.03);vo.ShapeAppearance=[mat]
reset_camera(d,PHYSICAL);Gui.updateGui()
CANDIDATE=OUT/'Ball_v7.FCStd';d.saveAs(str(CANDIDATE));Gui.activeDocument().activeView().saveImage(str(OUT/'v7_screwfree_assembly.png'),1800,1400,'White')
report.update(status='checkpoint_saved');report['provenance']['candidate_sha256']=hashlib.sha256(CANDIDATE.read_bytes()).hexdigest();write()
print('Private candidate saved for independent UI and exact-candidate audit',flush=True)
# Bed-oriented terminal parts: never export a boolean helper or two-piece pair.
(OUT/'print_checks').mkdir(exist_ok=True);manifest=[]
unchanged={'ShellRightJ','ShellLeftJ','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GArmSpacerR','GArmSpacerL','GArmPlateR'}
for n in PRINTED:
 if n in unchanged:continue
 s=d.getObject(n).Shape.copy();rot=App.Rotation();orientation='Z-up';notes=''
 if n=='PendulumFrame':rot=App.Rotation(App.Vector(0,1,0),-90);orientation='x-up';notes='Slicer supports required for transverse roofs/beam. Full open motor hatches, fork mouths and external peg platform expose support material before assembly.'
 elif n=='BatteryCase':rot=App.Rotation(App.Vector(1,0,0),90);orientation='back face down,+Y up';notes='Coin floor and front bridge supports removed through19.75mm full cup mouths and10.4mm open fork mouth before motor/coins.'
 elif n=='GMainFork':rot=App.Rotation(App.Vector(0,1,0),-90);orientation='flat axial face down,+X up';notes='Single flat key;17mm exposed release leaf, no enclosed support roof.'
 elif n.startswith('GSwitchKeeper'):rot=App.Rotation(App.Vector(1,0,0),-90);orientation='front stop plate down,-Y up';notes='Single exposed top-leaf barb has0.4mm projection; calibrated shortbridge or tiny removable external support. Side guide toes start in plate. Remove supports with keeper loose.'
 elif n=='GXT60Gate':rot=App.Rotation();orientation='bottom C face down,rawZ up';notes='Two exposed upper hanger hooks need local removable support. Remove lower gate before unplugging either XT60 half.'
 elif n=='MainGear':rot=App.Rotation(App.Vector(0,1,0),90).multiply(App.Rotation(App.Vector(1,0,0),-bg.P(p).main_tilt));orientation='outer gear face down,-X up';notes='Waist collar ramps grow from existing core; through D bore stays open.'
 elif n=='WSGearPrint' or n.startswith('GCoinRetainer'):rot=App.Rotation(App.Vector(1,0,0),90);orientation='gear or cover disk down,+Y up';notes='Accessible exterior snap ridge may need calibrated bridging.'
 elif n.startswith(('GSideExt','GArmPinion','Cap')):rot=App.Rotation(App.Vector(0,1,0),90);orientation='outer/tail face down,-X up';notes='Cap and extension external shoulders need exposed supports; blind extension socket opens upward. Pinion45degree return collar grows from core.'
 elif n.startswith(('GArmGear','GArmKeeper')):rot=App.Rotation(App.Vector(0,1,0),-90);orientation='inboard flat face down,+X up'
 elif n.startswith('GArmLid'):rot=App.Rotation(App.Vector(1,0,0),180);orientation='outer flange down,-Z up';notes='Fork roof supports removable through full open mouth before lid installation.'
 if n.endswith('L') and n.startswith(('GSideExt','GArmPinion','GArmGear','GArmKeeper','Cap')):rot=rot.multiply(App.Rotation(App.Vector(0,1,0),180))
 s.Placement=App.Placement(App.Vector(),rot).multiply(s.Placement);s.translate(App.Vector(0,0,-s.BoundBox.ZMin))
 path=OUT/'print_checks'/(n+'.stl');mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False);mesh.translate(0.,0.,-mesh.BoundBox.ZMin);mesh.write(str(path));manifest.append({'name':n,'file':path.name,'orientation':orientation,'support_notes':notes,'bed_z':s.BoundBox.ZMin})
(OUT/'print_checks/manifest.json').write_text(json.dumps(manifest,indent=2));report['print_manifest']=manifest
report['unresolved']=['Exact-candidate collision/motion/retention/support-access audit and independent fresh GUI proof pending.'];write();print('Screwfree build/export finished; ready remains false until audits pass.',flush=True)
