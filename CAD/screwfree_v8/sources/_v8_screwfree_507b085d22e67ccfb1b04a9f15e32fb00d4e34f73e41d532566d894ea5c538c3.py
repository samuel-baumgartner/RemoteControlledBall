"""Isolated screwfree V8 migration. Never overwrites the promoted input.

Run remote-work cad-gui CAD/_v8_screwfree.py. Outputs are a review candidate,
separate physical-part print exports, and explicit validation reports.
"""
import hashlib,itertools,json,os,re,sys,time
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
# Old proxies MUST be registered before opening the promoted source.
import ballgen8_functional
import ballgen8_screwfree as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
from v8_view import reset_camera

PRINTED={
 'PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear',
 'GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ',
 'GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL',
 'GPoleAdapterR','GPoleAdapterL','GArmRetainerR','GArmRetainerL',
 'GOutputSpacerR','GOutputSpacerL','GCoinRetainerR','GCoinRetainerL',
 'GWSRetainerClip','GWSMotorKeeper','GMainPinionFork','GCapKeyR0','GCapKeyR1','GCapKeyL0','GCapKeyL1',
 'GSwitchKeeperA','GSwitchKeeperB','GXT60Gate',
 'GWinderKeeperR0','GWinderKeeperR1','GWinderKeeperL0','GWinderKeeperL1','GWinderKeeperMain0','GWinderKeeperMain1',
}
HARDWARE={
 'SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck',
 'GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB',
 'GXT60','GCoins',
}
PHYSICAL=PRINTED|HARDWARE
SHELL={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'}
SOURCE_SHA='23a30f3292c5b4a50958f9265bc984d02b63d9ff0e6a5065ef8a349543c7d761'

def world_shape(obj):
 sh=obj.Shape.copy();sh.Placement=obj.getGlobalPlacement().multiply(obj.Placement.inverse()).multiply(sh.Placement);return sh

def snapshot(d):
 missing=PHYSICAL-{o.Name for o in d.Objects}
 if missing:raise RuntimeError('Missingphysicalparts '+str(sorted(missing)))
 return {n:world_shape(d.getObject(n))for n in PHYSICAL}

def rx(angle):return f'placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); {angle}))'

def ensure(name,kind,label=None):
 o=d.getObject(name)
 if o is None:o=bg.make(d,name,kind,p,label)
 else:o.Kind=kind;o.Proxy=bg.Gen.__new__(bg.Gen)
 d.Pendulum.addObject(o)
 return o

src=ROOT/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'
assert hashlib.sha256(src.read_bytes()).hexdigest()==SOURCE_SHA
assert hashlib.sha256((ROOT/'generator/ballgen8_functional.py').read_bytes()).hexdigest()=='8aeca05f6ab77d2f30f2370addbf8a869a7dca6bac913d80dd62c687f0612e8c'
d=App.openDocument(str(src));p=d.Params;motion=d.Motion
for key in ('arm_angle_r','arm_angle_l','swing','shell_angle','chassis_angle'):setattr(motion,key,0)
p.ws_side_bottom=-49.5;p.ws_hub_length=4.2;p.xt60_z=-54.5
# Remove actual obsolete holes and hardware, not merely their visibility.
d.BatteryCase.Shapes=[d.CaseCut,d.Travel0,d.Travel1]
remove={'GCaseSnap','CaseWithSnap','GCapPilots','GCableCuts','GMainGrub','GWSGrub','GWSFixedRetainer',
 'GArmPinionScrewR','GArmPinionScrewL','GCapScrewR0','GCapScrewR1','GCapScrewL0','GCapScrewL1'}
d.PendulumCutters.Shapes=[o for o in d.PendulumCutters.Shapes if o.Name not in remove]
for name in ('CaseWithSnap','GCaseSnap')+tuple(sorted(remove-{'CaseWithSnap','GCaseSnap'})):
 if d.getObject(name):d.removeObject(name)
for o in d.Objects:
 if hasattr(o,'Kind') and o.Kind:
  if o.getTypeIdOfProperty('Params')!='App::PropertyLinkGlobal':
   o.removeProperty('Params');o.addProperty('App::PropertyLinkGlobal','Params','Generator');o.Params=p
  o.Proxy=bg.Gen.__new__(bg.Gen)
  if o.Kind in {'WSBore','WSHub'}:
   if 'Motion' not in o.PropertiesList:o.addProperty('App::PropertyLinkGlobal','Motion','Generator')
   o.Motion=motion
  elif 'Motion' in o.PropertiesList:o.removeProperty('Motion')
for name,kind in [('GSwitchKeeperA','SwitchKeeperA'),('GSwitchKeeperB','SwitchKeeperB'),('GXT60Gate','XT60Gate'),('GMainPinionFork','MainPinionFork'),('GSidePinionForkR','SidePinionForkR'),
 ('GSidePinionForkL','SidePinionForkL'),('GMainForkReceiver','MainForkReceiver'),('GMainForkSlots','MainForkSlots'),('GLidSlots','LidSlots'),('GLidCounterfaces','LidCounterfaces'),('GPCBBridges','PCBBridges'),('GSwitchPocketClearance','SwitchPocketClearance'),('GWSMotorKeeper','WSMotorKeeper'),('GWSRetainerClip','WSRetainerClip'),
 ('GWinderKeeperR0','WinderKeeperR0'),('GWinderKeeperR1','WinderKeeperR1'),('GWinderKeeperL0','WinderKeeperL0'),('GWinderKeeperL1','WinderKeeperL1'),('GWinderKeeperMain0','WinderKeeperMain0'),('GWinderKeeperMain1','WinderKeeperMain1')]:ensure(name,kind)
for side in ('R','L'):
 for i in range(2):ensure('GCapKey'+side+str(i),'CapKey'+side+str(i),'Removableprintedcapkey '+side+str(i))
 d.getObject('GArmRetainer'+side).Label='PrintedremovableCkey '+side
 d.getObject('GArm'+side).Label='Keyedexternalarm '+side+' — removableprintedCkey'
d.GWSMotorKeeper.setExpression('Placement','placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 1; 0); -<<Motion>>.swing))')
frame_appearance=d.PendulumFrame.ViewObject.ShapeAppearance
# Original terminal frame has no downstream geometry users; replace only it.
d.removeObject('PendulumFrame')
frame=ensure('PendulumFrame','FinalFrame','Connected frame with explicit complete WS clearance')
for name,target in [('SourceBase',d.PendulumTrimmed),('SourceSweep',d.GArmSweep),('SourceSwitchCuts',d.GSwitchPocketClearance),('SourceMainSlots',d.GMainForkSlots),('SourceLidSlots',d.GLidSlots),('Addition0',d.GMainLatchHooks),('Addition1',d.GCapMounts),('Addition2',d.GMainForkReceiver),('Addition3',d.GSidePinionForkR),('Addition4',d.GSidePinionForkL),('Addition5',d.GLidCounterfaces),('Addition6',d.GPCBBridges)]:
 frame.addProperty('App::PropertyLinkGlobal',name,'Construction');setattr(frame,name,target)
frame.ViewObject.ShapeAppearance=frame_appearance
for name in ('PendulumCutters','PendulumFrameCut','PendulumTrimmed'):d.getObject(name).Refine=False
for name in PHYSICAL:d.getObject('ShellAssembly'if name in SHELL else 'Pendulum').addObject(d.getObject(name))
for carrier in ('ShellAssembly','Pendulum'):
 if p in d.getObject(carrier).Group:d.getObject(carrier).removeObject(p)
for o in d.Objects:
 if hasattr(o,'Kind') and o.Kind:o.touch()
print('RECOMPUTE_SCREWFREE',flush=True);started=time.monotonic();d.recompute();print('RECOMPUTED_SECONDS',time.monotonic()-started,flush=True)
errors=[(o.Name,str(o.State))for o in d.Objects if any(x in o.State for x in ('Invalid','Error'))]
if errors:
 # Preserve the freshly recomputed operands; do not discard an expensive failed
 # build and diagnose against a stale saved base instead.
 import zipfile
 diagnostic={'errors':errors,'generator_sha256':hashlib.sha256((ROOT/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'shapes':{}}
 shapes={'fresh_base':d.PendulumTrimmed.Shape.copy(),'fresh_sweep':d.GArmSweep.Shape.copy()}
 shapes['base_cut_sweep']=shapes['fresh_base'].cut(shapes['fresh_sweep'])
 shapes['planar_motor_cutter']=bg.sf_planar_swing_envelopes(bg.P(p))[0][1]
 shapes['base_cut_planar_motor']=shapes['base_cut_sweep'].cut(shapes['planar_motor_cutter'])
 for name,shape in shapes.items():
  diagnostic['shapes'][name]={'valid':shape.isValid(),'type':shape.ShapeType,'solids':len(shape.Solids),'volume':shape.Volume,'solid_volumes':[ss.Volume for ss in shape.Solids],'bounds':str(shape.BoundBox)}
  shape.exportBrep(str(OUT/(name+'.brep')))
 print('FAILED_GEOMETRY',json.dumps(diagnostic),flush=True)
 (OUT/'failed_recompute_diagnostic.json').write_text(json.dumps(diagnostic,indent=2))
 d.saveAs(str(OUT/'Ball_v8_failed_recompute.FCStd'))
 with zipfile.ZipFile(OUT/'failed_operands.zip','w',zipfile.ZIP_DEFLATED)as archive:
  for name in shapes:archive.write(OUT/(name+'.brep'),name+'.brep')
 raise RuntimeError(str(errors))
neutral=snapshot(d);topology={};issues=[]
for n,sh in neutral.items():
 topology[n]={'valid':sh.isValid(),'solids':len(sh.Solids),'volume':sh.Volume}
 if sh.isNull()or not sh.isValid()or(n in PRINTED and len(sh.Solids)!=1):issues.append({'part':n,**topology[n]})
# Retain established colors and make removable keys conspicuous.
newkeys={'GSwitchKeeperA','GSwitchKeeperB','GXT60Gate','GWSRetainerClip','GWSMotorKeeper','GMainPinionFork','GArmRetainerR','GArmRetainerL','GCapKeyR0','GCapKeyR1','GCapKeyL0','GCapKeyL1','GWinderKeeperR0','GWinderKeeperR1','GWinderKeeperL0','GWinderKeeperL1','GWinderKeeperMain0','GWinderKeeperMain1'}
ref=d.GCoinRetainerR.ViewObject.ShapeAppearance[0]
for n in newkeys:
 vo=d.getObject(n).ViewObject;vo.ShapeAppearance=(ref,);mat=list(vo.ShapeAppearance);mat[0].DiffuseColor=(1.,.63,.12);vo.ShapeAppearance=mat;vo.Transparency=0
for name in ('Pendulum','ShellAssembly'):
 vo=d.getObject(name).ViewObject;vo.Visibility=True
 if 'OverrideMaterial'in vo.PropertiesList:vo.OverrideMaterial=False
for o in d.Objects:
 if o.Name not in ('Pendulum','ShellAssembly')and o.ViewObject:o.ViewObject.Visibility=o.Name in PHYSICAL
 if o.Name in PHYSICAL:
  vo=o.ViewObject;vo.ShapeAppearance=(vo.ShapeAppearance[0],);vo.DisplayMode='Flat Lines';vo.LineColor=(.1,.1,.1)
for name in ('ShellRightJ','ShellLeftJ'):d.getObject(name).ViewObject.Transparency=80
# Save an early reviewable model; this checkpoint is never a release claim.
reset_camera(d,PHYSICAL);candidate=OUT/'Ball_v8_screwfree_checkpoint.FCStd';d.saveAs(str(candidate));App.closeDocument(d.Name)
d=App.openDocument(str(candidate));p=d.Params;motion=d.Motion
assert all(type(o.Proxy).__module__=='ballgen8_screwfree'for o in d.Objects if hasattr(o,'Kind')and o.Kind)
reset_camera(d,PHYSICAL);Gui.activeDocument().activeView().redraw();Gui.updateGui();Gui.activeDocument().activeView().saveImage(str(OUT/'v8_screwfree_checkpoint.png'),1600,1200,'White')
for name in ('ShellRightJ','ShellLeftJ'):d.getObject(name).ViewObject.Visibility=False
Gui.updateGui();Gui.activeDocument().activeView().redraw();Gui.activeDocument().activeView().saveImage(str(OUT/'v8_screwfree_internal.png'),1600,1200,'White')
for name in ('ShellRightJ','ShellLeftJ'):d.getObject(name).ViewObject.Visibility=True
provenance={'ready':False,'stage':'geometry_checkpoint_pending_full_audit','input_sha256':SOURCE_SHA,
 'generator_sha256':hashlib.sha256((ROOT/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),
 'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256((ROOT/'tools/parallel_collision.py').read_bytes()).hexdigest(),
 'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'issues':issues,'physical':sorted(PHYSICAL),'printed':sorted(PRINTED),'hardware':sorted(HARDWARE),'topology':topology}
(OUT/'screwfree_checkpoint_report.json').write_text(json.dumps(provenance,indent=2));print('CHECKPOINT_SAVED',candidate,flush=True)

if issues:raise RuntimeError('Checkpoint has invalid/disconnected parts: '+str(issues))
