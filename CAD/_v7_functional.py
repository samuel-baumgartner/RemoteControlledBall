"""Rebuild and verify V7 on an isolated FreeCAD GUI display.

Run with remote-work cad-gui CAD/_v7_functional.py. The input CAD is never
modified: the candidate and measured validation report go to REMOTE_OUTPUT_DIR.
"""
import itertools
import hashlib
import json
import math
import re
import os
from pathlib import Path
import sys
import zipfile
import xml.etree.ElementTree as ET
import FreeCAD as App
import FreeCADGui as Gui
import Part
import ballgen7_functional as bg

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0, str(ROOT / 'tools'))
from parallel_collision import check_pairs

PRINTED = {'PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear',
           'GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ',
           'GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL',
           'GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}
HARDWARE = {'SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck',
            'GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins','GArmRetainerR','GArmRetainerL','GMainGrub','GWSGrub','GArmGrubR','GArmGrubL','GCapScrews'}
PRINTED.update('GCoinRetainer'+str(i) for i in range(6))
VISIBLE = PRINTED | HARDWARE
report = {'ready':False,'status':'building','unresolved':['Validation has not finished.'],'version':7,'source':'Ball_v7.FCStd','validation_sources':{'generator_sha256':hashlib.sha256(Path(bg.__file__).read_bytes()).hexdigest(),'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'collision_sha256':hashlib.sha256((ROOT/'tools'/'parallel_collision.py').read_bytes()).hexdigest()},'checks':{},'limitations':[
    'CAD fit checks do not verify motor torque, printed plastic strength, wiring or physical hardware.',
    'M3x5 grub screws are required for the two new side-pinion hubs; cut/tap the printed pilot for the actual screw.',
    'Snap latch flex and fit depend on material and printer calibration.'
]}

def write_report():
    (OUT/'v7_functional_report.json').write_text(json.dumps(report,indent=2))


def compare_shapes(a,b,tag):
    paths=[OUT/(tag+'-'+suffix+'.brep') for suffix in ('candidate','reference')]
    a.exportBrep(str(paths[0]));b.exportBrep(str(paths[1]))
    exact=hashlib.sha256(paths[0].read_bytes()).digest()==hashlib.sha256(paths[1].read_bytes()).digest()
    return {'volume_delta':a.Volume-b.Volume,'exact_serialized_brep_equal':exact,
            'symmetric_difference':0.0 if exact else a.cut(b).Volume+b.cut(a).Volume}


def rgb(obj):
    color=obj.ViewObject.ShapeAppearance[0].DiffuseColor
    return tuple(round(float(color[i]),5) for i in range(3))


if hasattr(Gui,'showMainWindow'):
    Gui.showMainWindow()
# A migration is reproducible after promotion: regenerate from the immutable backup.
input_path=ROOT/'Ball_v7.FCStd'
with zipfile.ZipFile(input_path) as baseline_zip:
    baseline_xml=ET.fromstring(baseline_zip.read('Document.xml'))
frame_type=next(o.attrib.get('type') for o in baseline_xml.findall('./Objects/Object') if o.attrib.get('name')=='PendulumFrame')
if frame_type=='PartDesign::FeaturePython' or frame_type=='Part::FeaturePython':
    input_path=ROOT/'backups'/'Ball_v7.before-functional-20261031.FCStd'
report['input']={'path':str(input_path),'sha256':hashlib.sha256(input_path.read_bytes()).hexdigest()}
def validation_failure(kind,value,traceback):
    report.update(ready=False,status='failed',unresolved=[str(value)])
    write_report()
    sys.__excepthook__(kind,value,traceback)
sys.excepthook=validation_failure
print('Opening V7 baseline',flush=True)
d=App.openDocument(str(input_path))
p=d.getObject('Params')
m=d.getObject('Motion') or d.addObject('App::VarSet','Motion')
m.Label='Motion'
for name in ('arm_angle_r','arm_angle_l','swing','shell_angle','chassis_angle'):
    if name not in p.PropertiesList:
        p.addProperty('App::PropertyAngle',name,'Legacy motion','Inactive legacy control; use Motion')
    p.setExpression(name,None);setattr(p,name,0.0);p.setEditorMode(name,2)
    if name not in m.PropertiesList:
        m.addProperty('App::PropertyAngle',name,'Assembly motion','Assembly angle in degrees')
    m.setExpression(name,None);setattr(m,name,0.0)
if 'motor_shaft_length' not in p.PropertiesList:
    p.addProperty('App::PropertyLength','motor_shaft_length','Hardware','Stock NEMA17 shaft length, unchanged metal hardware')
p.motor_shaft_length=23.5
# The user's existing bearings are the current V2 hardware interface.
# Read that saved reference, rather than substituting catalogue dimensions.
with zipfile.ZipFile(ROOT/'Ball_ringgear_v2.FCStd') as reference_zip:
    reference_xml=ET.fromstring(reference_zip.read('Document.xml'))
reference_params=reference_xml.find("./ObjectData/Object[@name='Params']/Properties")
bearing_reference={}
for name in ('bearing_bore','bearing_od','bearing_width','bearing_seat_fit','bearing_shaft_fit'):
    value=float(reference_params.find("Property[@name='%s']/Float"%name).attrib['value'])
    p.setExpression(name,None)
    setattr(p,name,value)
    bearing_reference[name]=value
report['bearing_reference']={'source':'current Ball_ringgear_v2.FCStd','values':bearing_reference}
for side in ('R','L'):
    d.getObject('PoleBearing'+side).Label='Existing V2 pole bearing '+side
if 'chassis_angle' not in p.PropertiesList:
    p.addProperty('App::PropertyAngle','chassis_angle','Motion','Internal carrier angle about global x; main drive uses shell minus carrier motion')
p.chassis_angle=0.0
d.getObject('Pendulum').setExpression('.Placement','placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); Params.chassis_angle))')
for name,value in {'stepdown_d':68.5,'ws_motor_y0':19.5,'battery_y0':-0.3,'ws_depth':33.0,'ws_sun_teeth':51,'ws_shaft_length':23.5}.items():
    p.setExpression(name,None)
    setattr(p,name,value)
d.getObject('MainMotorShaft').setExpression('Height','Params.motor_shaft_length')
d.getObject('WSMotorShaft').setExpression('Height','Params.motor_shaft_length')
d.getObject('WSMotorShaftD').setExpression('.Placement',
    'placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 1; 0); Params.swing * Params.ws_sun_teeth / Params.ws_gear_teeth))')
# Rebind only this private candidate to the staged generator module.
for obj in d.Objects:
    if hasattr(obj,'Kind'):
        # Local links cause App::Part.addObject to drag Params and the whole
        # dependent mechanism across groups. Parameters are document-global.
        params=obj.Params
        if obj.getTypeIdOfProperty('Params')!='App::PropertyLinkGlobal':
            obj.removeProperty('Params')
            obj.addProperty('App::PropertyLinkGlobal','Params','Generator','Document-global parameter set')
            obj.Params=params
        if obj.Kind in bg.Gen.SWING_BUILDERS:
            if 'Motion' in obj.PropertiesList and obj.getTypeIdOfProperty('Motion')!='App::PropertyLinkGlobal':
                obj.removeProperty('Motion')
            if 'Motion' not in obj.PropertiesList:
                obj.addProperty('App::PropertyLinkGlobal','Motion','Generator','Weight-shift pose input')
            obj.Motion=m
        elif 'Motion' in obj.PropertiesList:
            obj.removeProperty('Motion')
        obj.Proxy=bg.Gen.__new__(bg.Gen)
for group in d.Objects:
    if group.TypeId=='App::Part' and p in group.Group:
        group.removeObject(p)
original_shell={n:d.getObject(n).Shape.copy() for n in ('ShellRightJ','ShellLeftJ')}
for s in ('r','l'):
    name='arm_angle_'+s
    if name not in p.PropertiesList:
        p.addProperty('App::PropertyAngle',name,'Motion','Output arm angle about global +x; drives gear, extension and retainer together')
    setattr(p,name,0.0)

for side in ('R','L'):
    d.getObject('SideMotor'+side+'Shaft').setExpression('Height','Params.motor_shaft_length')
# Main drive follows the printed internal ring with the same direction
# and the actual 60:20 ratio. The motor body remains attached to the frame.
main_turn='placement(vector(0 mm; -Params.main_motor_radius; 0 mm); rotation(vector(1; 0; 0); (Params.shell_angle - Params.chassis_angle) * Params.ring_teeth / Params.pinion_teeth)) * placement(vector(0 mm; Params.main_motor_radius; 0 mm); rotation(vector(1; 0; 0); 0 deg))'
main_pose='placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); Params.main_tilt)) * '+main_turn
d.getObject('PinionProfile').setExpression('.Placement',
    'placement(vector(Params.ring_x; -Params.main_motor_radius; 0); rotation(vector(1; 0; 0); Params.pinion_phase) * rotation(vector(0; 1; 0); 90))')
d.getObject('MainGear').setExpression('.Placement',main_pose)
d.getObject('MainMotorShaftD').setExpression('.Placement',main_turn)
for name,kind in [('GCapScrews','CapScrews'),('GMainGrub','MainGrub'),('GWSGrub','WSGrub'),('GArmGrubR','ArmGrubR'),('GArmGrubL','ArmGrubL')]:
    if d.getObject(name) is None:
        bg.make(d,name,kind,p,'Six M3x10 cap screws' if name=='GCapScrews' else name+' (metal set screw)')
d.getObject('GMainGrub').setExpression('.Placement',main_pose)
# Keep actual 23.5 mm NEMA shafts; the old setup silently truncated them.
d.getObject('SideMotorLShaft').setExpression('.Placement.Base.x',
    '-(Params.arm_motor_x + Params.motor_length + Params.motor_shaft_length)')
for side in ('R','L'):
    if d.getObject('GArmSpacer'+side) is None:
        bg.make(d,'GArmSpacer'+side,'ArmSpacer'+side,p,'Arm '+side+' thrust spacer')
    clamp='GArmRetainer'+side
    if d.getObject(clamp) is None:
        o=bg.make(d,clamp,'ArmRetainer'+side,p,'Arm '+side+' retaining screw and washer')
        d.getObject('Pendulum').addObject(o)
    d.getObject('GArm'+side).Label='Arm '+side+' (keyed taper, retained by removable M3 screw/washer)'
    angle='Params.arm_angle_'+side.lower()
    turn='placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); '+angle+'))'
    for n in ('GArmGear','GSideExt','GArm','GArmRetainer','GArmSpacer'):
        d.getObject(n+side).setExpression('.Placement',turn)
    motor='(-Params.arm_gear_teeth / Params.arm_pinion_teeth) * '+angle
    expr=('placement(vector(0 mm; Params.arm_axis_y; Params.arm_axis_z); rotation(vector(1; 0; 0); '+motor+'))'
          ' * placement(vector(0 mm; -Params.arm_axis_y; -Params.arm_axis_z); rotation(vector(1; 0; 0); 0 deg))')
    d.getObject('GArmPinion'+side).setExpression('.Placement',expr)
    d.getObject('SideMotor'+side+'ShaftD').setExpression('.Placement',expr)
    d.getObject('GArmGrub'+side).setExpression('.Placement',expr)

# Keep the whole internal mechanism attached when its App::Part is moved.
# Existing older documents left newly added gears/lids outside Pendulum.
for n in sorted(VISIBLE):
    obj=d.getObject(n)
    if obj is None:
        continue
    if n in {'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'}:
        d.getObject('ShellAssembly').addObject(obj)
    else:
        d.getObject('Pendulum').addObject(obj)
for i in range(6):
    name='GCoinRetainer'+str(i)
    if d.getObject(name) is None:bg.make(d,name,'CoinRetainer'+str(i),p,'Coin cup '+str(i+1)+' removable cover')
    d.getObject('Pendulum').addObject(d.getObject(name))
    d.getObject(name).setExpression('.Placement','placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 1; 0); -Params.swing))')
mounts=d.getObject('GCapFrameMounts')
if mounts is None:
    mounts=bg.make(d,'GCapFrameMounts','CapFrameMounts',p,'Cap screw bosses (M3x10)')
    d.getObject('Pendulum').addObject(mounts)
support=bg.make(d,'GMainLatchSupport','MainLatchSupport',p,'Upper motor lip rooted cantilever')
d.getObject('Pendulum').addObject(support)
frame=d.getObject('PendulumFrame')
raw=d.addObject('Part::FeaturePython','PendulumFrameRaw')
bg.FrameUnion(raw,list(frame.Shapes)+[mounts,support])
label=frame.Label
# The saved baseline has only its App::Part as an incoming reference. Keep
# the public final-part name while retaining the raw boolean construction.
external=[obj for obj in frame.InList if obj.Name!='Pendulum']
if external:
    raise RuntimeError('Unexpected incoming links to frame: '+str([obj.Name for obj in external]))
d.removeObject(frame.Name)
frame=d.addObject('Part::FeaturePython','PendulumFrame')
bg.ConnectedFrame(frame,raw)
frame.Label=label
d.getObject('Pendulum').addObject(raw)
d.getObject('Pendulum').addObject(frame)
for o in d.Objects:
    if hasattr(o,'Kind'):
        o.touch()
probe=d.getObject('GArmPinionR')
probe.Proxy.execute(probe)
probe_volume=probe.Shape.Volume
saved_fit=p.shaft_bore_fit.Value
p.shaft_bore_fit=saved_fit+0.01
probe.Proxy.execute(probe)
probe_changed=probe.Shape.Volume
p.shaft_bore_fit=saved_fit
probe.Proxy.execute(probe)
report['checks']['cache_geometry_parameter_invalidation']={
    'parameter':'shaft_bore_fit','change_mm':0.01,
    'before_volume':probe_volume,'changed_volume':probe_changed,
    'changed':abs(probe_changed-probe_volume)>1e-6,
    'restored':abs(probe.Shape.Volume-probe_volume)<1e-6}
control_pattern=re.compile(r'(?<!\w)\.?(?:Params|Motion)\.(arm_angle_r|arm_angle_l|chassis_angle|shell_angle|swing)\b')
for obj in d.Objects:
    for path,expression in list(getattr(obj,'ExpressionEngine',[])):
        rewritten=control_pattern.sub(r'<<Motion>>.\1',expression)
        if rewritten!=expression:
            obj.setExpression(path,rewritten)
report['checks']['motion_architecture']={
    'label':m.Label,
    'motion_at_document_root':not any(m in group.Group for group in d.Objects if group.TypeId=='App::Part'),
    'params_backlinks':[obj.Name for obj in p.OutList if obj is m],
    'params_aliases':[(path,expression) for path,expression in p.ExpressionEngine if 'Motion' in expression],
    'dynamic_motion_links':{obj.Name:obj.Kind for obj in d.Objects if 'Motion' in obj.PropertiesList},
    'expected_dynamic_kinds':sorted(bg.Gen.SWING_BUILDERS)}
print('Rebuilding all candidate geometry',flush=True)
d.recompute()
print('Candidate geometry rebuilt; checking validity and shells',flush=True)
d.saveAs(str(OUT/'Ball_v7_geometry_checkpoint.FCStd'))
report['checks']['invalid_objects']=[o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
report['checks']['frame_union_diagnostics']=list(raw.UnionDiagnostics)
report['checks']['object_errors']={o.Name:o.getStatusString() for o in d.Objects if ('Invalid' in o.State or 'Error' in o.State) and hasattr(o,'getStatusString')}
report['checks']['actual_groups']={name:[obj.Name for obj in d.getObject(name).Group] for name in ('Pendulum','ShellAssembly')}
report['checks']['params_at_document_root']=not any(p in group.Group for group in d.Objects if group.TypeId=='App::Part')
report['checks']['shell_group_membership']={n:d.getObject(n) in d.getObject('ShellAssembly').Group for n in ('GPoleAdapterR','GPoleAdapterL','PoleBearingR','PoleBearingL','ShellRightJ','ShellLeftJ')}
report['checks']['internal_group_membership']={n:d.getObject(n) in d.getObject('Pendulum').Group for n in sorted(VISIBLE) if d.getObject(n) and n not in {'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'}}
report['checks']['shell_unchanged']={n:compare_shapes(d.getObject(n).Shape,shape,'input-'+n)
     for n,shape in original_shell.items()}
write_report()
report['checks']['cap_fasteners']={'quantity':6,'specification':'M3x10','access':'axial, before closing shell','pilot_mm':2.5,'clearance_mm':3.4,'angles_deg':[90,180,270]}
report['checks']['missing_required_parts']=sorted(n for n in VISIBLE if d.getObject(n) is None)
report['checks']['parts']={n:{'valid':False if d.getObject(n).Shape.isNull() else d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),
     'volume':d.getObject(n).Shape.Volume,
     'solid_details':[{'volume':solid.Volume,'bounds':[solid.BoundBox.XMin,solid.BoundBox.XMax,solid.BoundBox.YMin,solid.BoundBox.YMax,solid.BoundBox.ZMin,solid.BoundBox.ZMax]}
         for solid in d.getObject(n).Shape.Solids]} for n in sorted(VISIBLE) if d.getObject(n)}
report['checks']['disconnected_printed_parts']={n:v['solids'] for n,v in report['checks']['parts'].items() if n in PRINTED and v['solids']!=1}
write_report()
d.saveAs(str(OUT/'Ball_v7_geometry_checkpoint.FCStd'))

# Save real GUI materials, never borrow binary view providers from unrelated parts.
print('Applying reference colors and saving GUI candidate',flush=True)
v5=App.openDocument(str(ROOT/'Ball_v5.FCStd'))
borrow={'GCoinRetainer'+str(i):'BatteryCase' for i in range(6)}
borrow.update({'GArmGearR':'MainGear','GArmGearL':'MainGear','GArmPinionR':'MainGear','GArmPinionL':'MainGear',
        'GArmLidR':'CapR','GArmLidL':'CapL','GPoleAdapterR':'CapR','GPoleAdapterL':'CapL',
        'GArmSpacerR':'GSideExtR','GArmSpacerL':'GSideExtL',
        'GArmRetainerR':'PoleBearingR','GArmRetainerL':'PoleBearingL',
        'GCapScrews':'PoleBearingR','GMainGrub':'PoleBearingR','GWSGrub':'PoleBearingR','GArmGrubR':'PoleBearingR','GArmGrubL':'PoleBearingR','GArmPlateR':'GArmR'})
for parent_name in ('Pendulum','ShellAssembly'):
    d.getObject(parent_name).ViewObject.Visibility=True
for o in d.Objects:
    vo=o.ViewObject
    if vo is None:
        continue
    source=v5.getObject(borrow.get(o.Name,o.Name))
    if source and source.ViewObject and hasattr(vo,'ShapeAppearance') and hasattr(source.ViewObject,'ShapeAppearance'):
        vo.ShapeAppearance=[source.ViewObject.ShapeAppearance[0]]
    if hasattr(vo,'OverrideMaterial'):
        vo.OverrideMaterial=False
    if 'DisplayMode' in vo.PropertiesList and 'Flat Lines' in vo.listDisplayModes():
        vo.DisplayMode='Flat Lines'
    vo.Visibility=o.Name in VISIBLE or o.Name in {'Pendulum','ShellAssembly'}
App.closeDocument(v5.Name)
App.setActiveDocument(d.Name)
# Object display modes are explicit; no version-specific global command is assumed.
Gui.activeDocument().activeView().viewAxonometric()
Gui.activeDocument().activeView().fitAll()
Gui.updateGui()
colors_before={n:rgb(d.getObject(n)) for n in sorted(VISIBLE) if d.getObject(n)}
candidate=OUT/'Ball_v7.FCStd'
d.saveAs(str(candidate))
App.closeDocument(d.Name)
d=App.openDocument(str(candidate))
colors_after={n:rgb(d.getObject(n)) for n in colors_before}
report['checks']['color_roundtrip']=colors_before==colors_after
report['checks']['unique_part_color_count']=len(set(colors_after.values()))
report['colors']=colors_after
# Exercise the expressions in the reopened saved document. This validates the
# saved connection graph, independently from the later BREP sweep checks.
p=d.getObject('Params')
m=d.getObject('Motion')
initial_ws={n:d.getObject(n).Placement for n in ('BatteryCase','GCoins','WSMotor')+tuple('GCoinRetainer'+str(i) for i in range(6))}
print('Checking expressions in reopened candidate',flush=True)
m.arm_angle_r=15.0
m.arm_angle_l=-10.0
m.swing=12.0
m.shell_angle=4.0
m.chassis_angle=2.0
d.recompute()
checks={}
for side,angle in (('R',15.0),('L',-10.0)):
    expected=App.Rotation(App.Vector(1,0,0),angle).multVec(App.Vector(0,1,0))
    for stem in ('GArmGear','GSideExt','GArm','GArmRetainer','GArmSpacer'):
        obj=d.getObject(stem+side)
        checks[obj.Name]=(obj.Placement.Rotation.multVec(App.Vector(0,1,0))-expected).Length<1e-7
    obj=d.getObject('GArmPinion'+side)
    center=App.Vector(0,p.arm_axis_y.Value,p.arm_axis_z.Value)
    angle_in=-angle*float(p.arm_gear_teeth)/float(p.arm_pinion_teeth)
    expected_in=App.Rotation(App.Vector(1,0,0),angle_in).multVec(App.Vector(0,1,0))
    checks[obj.Name]=((obj.Placement.multVec(center)-center).Length<1e-7 and
        (obj.Placement.Rotation.multVec(App.Vector(0,1,0))-expected_in).Length<1e-7)
turn=App.Placement(App.Vector(0,0,0),App.Rotation(App.Vector(0,1,0),-12.0))
for n,initial in initial_ws.items():
    expected=turn.multiply(initial)
    actual=d.getObject(n).Placement
    checks[n]=all((actual.multVec(v)-expected.multVec(v)).Length<1e-7
        for v in (App.Vector(0,0,0),App.Vector(1,0,0),App.Vector(0,1,0),App.Vector(0,0,1)))
expected_ws=App.Rotation(App.Vector(0,1,0),12.0*float(p.ws_sun_teeth)/float(p.ws_gear_teeth))
checks['WSMotorShaftD']=(d.getObject('WSMotorShaftD').Placement.Rotation.multVec(App.Vector(1,0,0))-expected_ws.multVec(App.Vector(1,0,0))).Length<1e-7
spin=App.Placement(App.Vector(0,-p.main_motor_radius.Value,0),App.Rotation(App.Vector(1,0,0),(4.0-2.0)*float(p.ring_teeth)/float(p.pinion_teeth))).multiply(App.Placement(App.Vector(0,p.main_motor_radius.Value,0),App.Rotation()))
main_expected=App.Placement(App.Vector(0,0,0),App.Rotation(App.Vector(1,0,0),p.main_tilt.Value)).multiply(spin)
for name,expected in [('MainGear',main_expected),('GMainGrub',main_expected),('MainMotorShaftD',spin)]:
    actual=d.getObject(name).Placement
    checks[name]=all((actual.multVec(v)-expected.multVec(v)).Length<1e-7 for v in (App.Vector(0,0,0),App.Vector(0,1,0),App.Vector(0,0,1)))
checks['carrier_angle']=(d.getObject('Pendulum').Placement.Rotation.multVec(App.Vector(0,1,0))-App.Rotation(App.Vector(1,0,0),2.0).multVec(App.Vector(0,1,0))).Length<1e-7
report['checks']['saved_motion_relations']=checks
m.arm_angle_r=0.0
m.arm_angle_l=0.0
m.swing=0.0
m.shell_angle=0.0
m.chassis_angle=0.0
d.recompute()
report['checks']['generator_cache_counts']={o.Name:{'builds':getattr(o.Proxy,'_geometry_builds',0),'motion_skips':getattr(o.Proxy,'_motion_skips',0)} for o in d.Objects if hasattr(o,'Kind')}
report['checks']['motion_recompute_errors']=[o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
print('Saved-expression checks finished; capturing views',flush=True)
report['checks']['visible_parts']=[o.Name for o in d.Objects if o.ViewObject and o.ViewObject.Visibility]
Gui.activeDocument().activeView().viewAxonometric()
Gui.activeDocument().activeView().fitAll()
Gui.updateGui()
Gui.activeDocument().activeView().saveImage(str(OUT/'v7_assembly.png'),1600,1200,'White')
# Interior view is a second screenshot only; saved reopen state stays assembled.
for n in ('ShellRightJ','ShellLeftJ'):
    d.getObject(n).ViewObject.Visibility=False
Gui.updateGui()
Gui.activeDocument().activeView().saveImage(str(OUT/'v7_interior.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):
    d.getObject(n).ViewObject.Visibility=True
write_report()

v2=App.openDocument(str(ROOT/'Ball_ringgear_v2.FCStd'))
report['checks']['printed_v2_shell_unchanged']={n:compare_shapes(d.getObject(n).Shape,v2.getObject(n).Shape,'printed-v2-'+n)
    for n in ('ShellRightJ','ShellLeftJ')}
report['checks']['existing_v2_bearing_geometry']={n:compare_shapes(d.getObject(n).Shape,v2.getObject(n).Shape,'existing-v2-'+n)
    for n in ('PoleBearingR','PoleBearingL')}
App.closeDocument(v2.Name)
App.setActiveDocument(d.Name)
write_report()

def global_shape(obj):
    shape=obj.Shape.copy()
    parent=obj.getParentGeoFeatureGroup()
    while parent is not None:
        shape.Placement=parent.Placement.multiply(shape.Placement)
        parent=parent.getParentGeoFeatureGroup()
    return shape

# Measure actual transformed metal, including nested terminal-motor placement.
metal_shapes={};metal_pairs=[];metal_gaps={};fit_pairs=[]
for swing in (-72.,-45.,-12.,0.,12.,45.,72.):
    m.swing=swing;d.recompute();tag='swing'+str(swing)
    for label,grub_name,motor_name,gear_name in (
            ('ws','GWSGrub','WSMotor','WSGearPrint'),
            ('main','GMainGrub','MainMotor','MainGear'),
            ('sideR','GArmGrubR','SideMotorR','GArmPinionR'),
            ('sideL','GArmGrubL','SideMotorL','GArmPinionL')):
        motor=d.getObject(motor_name);shaft=d.getObject(motor_name+'ShaftD')
        metal=shaft.Shape.copy();metal.Placement=motor.getGlobalPlacement().multiply(shaft.Placement)
        grub=global_shape(d.getObject(grub_name))
        key=tag+label;metal_shapes[key+'steel']=metal;metal_shapes[key+'grub']=grub
        pair=(key+'steel',key+'grub');metal_pairs.append(pair);metal_gaps[pair]=metal.distToShape(grub)[0]
        metal_shapes[key+'gear']=global_shape(d.getObject(gear_name))
        metal_shapes[key+'motor']=global_shape(motor);fit_pairs.append((key+'gear',key+'motor'))
rs=check_pairs(metal_shapes,metal_pairs+fit_pairs,workers=3)
report['checks']['actual_metal_contacts']=[{'pose':a,'gap':metal_gaps[(a,b)],'volume':r.volume} for (a,b),r in zip(metal_pairs,rs[:len(metal_pairs)])]
report['checks']['actual_coupler_motor_fit']=[{'pose':a,'volume':r.volume} for (a,b),r in zip(fit_pairs,rs[len(metal_pairs):])]
m.swing=0.;d.recompute()
write_report()

mesh_shapes={};mesh_pairs=[]
for shell,carrier in ((1.,0.),(2.,0.),(3.,0.),(4.,2.),(1.,2.)):
    m.shell_angle=shell;m.chassis_angle=carrier;d.recompute()
    tag='shell%s-carrier%s'%(shell,carrier)
    mesh_shapes[tag+'gear']=global_shape(d.getObject('MainGear'))
    mesh_shapes[tag+'shell']=global_shape(d.getObject('ShellRightJ'))
    mesh_shapes[tag+'motor']=global_shape(d.getObject('MainMotor'))
    mesh_pairs.append((tag+'gear',tag+'motor'))
    mesh_pairs.append((tag+'gear',tag+'shell'))
rs=check_pairs(mesh_shapes,mesh_pairs,workers=3)
report['checks']['main_fractional_mesh']=[{'pose':a,'volume':r.volume} for (a,b),r in zip(mesh_pairs,rs)]
m.shell_angle=0.;m.chassis_angle=0.;d.recompute()
write_report()

sh={n:d.getObject(n).Shape.copy() for n in sorted(VISIBLE) if d.getObject(n)}
mounts=d.getObject('GCapFrameMounts')
cap_containment=check_pairs({'cap_mounts':mounts.Shape.copy(),'frame':d.getObject('PendulumFrame').Shape.copy()},[('cap_mounts','frame')],workers=1)
report['checks']['cap_boss_material_preserved']={
    'input_volume':mounts.Shape.Volume,'retained_volume':cap_containment[0].volume,
    'missing_material_volume':mounts.Shape.cut(d.getObject('PendulumFrame').Shape).Volume,
    'all_retained':mounts.Shape.cut(d.getObject('PendulumFrame').Shape).Volume<.01}
write_report()
pairs=list(itertools.combinations(sh,2))
rs=check_pairs(sh,pairs,workers=4)
report['checks']['static_pair_count']=len(pairs)
report['checks']['static_overlaps']=[{'a':a,'b':b,'volume':r.volume,'bounds':r.bounds}
     for (a,b),r in zip(pairs,rs) if r.volume>0.05]
write_report()
# Independent output samples use the saved neutral BREP snapshots; each rigid
# member receives the same transform and the input pinion turns at -5:1.
motion_shapes={}
motion_pairs=[]
for side in ('R','L'):
    moving=['GArmGear'+side,'GSideExt'+side,'GArm'+side,'GArmRetainer'+side,'GArmSpacer'+side]
    fixed=[n for n in sh if n not in moving and n not in {'GArmPinion'+side,'GArmGrub'+side,'SideMotor'+side}]
    for angle in (-45.0,-15.0,15.0,45.0):
        tag=side+str(angle)
        for name in moving:
            key=tag+name
            shape=sh[name].copy()
            shape.rotate(App.Vector(0,0,0),App.Vector(1,0,0),angle)
            motion_shapes[key]=shape
            for obstacle in fixed:
                motion_pairs.append((key,obstacle))
        key=tag+'GArmPinion'+side
        shape=sh['GArmPinion'+side].copy()
        shape.rotate(App.Vector(0,p.arm_axis_y.Value,p.arm_axis_z.Value),App.Vector(1,0,0),
                     -angle*float(p.arm_gear_teeth)/float(p.arm_pinion_teeth))
        motion_shapes[key]=shape
        motor_parts=[]
        for child in d.getObject('SideMotor'+side).Shapes:
            piece=child.Shape.copy()
            if child.Name.endswith('ShaftD'):
                piece.rotate(App.Vector(0,p.arm_axis_y.Value,p.arm_axis_z.Value),App.Vector(1,0,0),
                    -angle*float(p.arm_gear_teeth)/float(p.arm_pinion_teeth))
            motor_parts.append(piece)
        motor_key=tag+'SideMotor'+side
        motion_shapes[motor_key]=Part.makeCompound(motor_parts)
        motion_pairs.append((key,motor_key))
        for name in moving:
            motion_pairs.append((tag+name,motor_key))
        grub=sh['GArmGrub'+side].copy()
        grub.rotate(App.Vector(0,p.arm_axis_y.Value,p.arm_axis_z.Value),App.Vector(1,0,0),
                    -angle*float(p.arm_gear_teeth)/float(p.arm_pinion_teeth))
        grub_key=tag+'GArmGrub'+side
        motion_shapes[grub_key]=grub
        for obstacle in fixed:
            motion_pairs.append((grub_key,obstacle))
        motion_pairs.append((tag+'GArmGear'+side,key))
        for obstacle in fixed:
            motion_pairs.append((key,obstacle))
motion_shapes.update(sh)
rs=check_pairs(motion_shapes,motion_pairs,workers=4)
report['checks']['arm_motion_pair_count']=len(motion_pairs)
report['checks']['arm_motion_overlaps']=[{'a':a,'b':b,'volume':r.volume,'bounds':r.bounds}
    for (a,b),r in zip(motion_pairs,rs) if r.volume>0.05]
write_report()
ws_shapes=dict(sh)
ws_pairs=[]
ws_moving={'BatteryCase','GCoins','WSMotor','WSGearPrint','GWSGrub'}|{'GCoinRetainer'+str(i) for i in range(6)}
for angle in (-90.0,-75.0,-72.0,-45.0,45.0,72.0,75.0,90.0):
    tag='WS'+str(angle)
    for name in ws_moving:
        shape=sh[name].copy()
        if name in {'WSGearPrint','GWSGrub'}:
            shape.rotate(App.Vector(0,0,-p.ws_depth.Value),App.Vector(0,1,0),
                -angle*float(p.ws_sun_teeth)/float(p.ws_gear_teeth))
        shape.rotate(App.Vector(0,0,0),App.Vector(0,1,0),-angle)
        key=tag+name
        ws_shapes[key]=shape
        for other in sh:
            if other not in ws_moving:
                ws_pairs.append((key,other))
rs=check_pairs(ws_shapes,ws_pairs,workers=4)
report['checks']['weight_shift_pair_count']=len(ws_pairs)
report['checks']['weight_shift_overlaps']=[{'a':a,'b':b,'volume':r.volume,'bounds':r.bounds}
    for (a,b),r in zip(ws_pairs,rs) if r.volume>0.05]
write_report()
# The side steppers are inserted before the removable output gears and pinions.
# Fit pinions axially with lids off, then the output gear/shaft from each pole.
insertion_shapes={'frame':sh['PendulumFrame']}
insertion_pairs=[]
for side in ('R','L'):
    for lift in (5.0,15.0,30.0,45.0,47.0,50.0,53.0,55.0,60.0):
        key=side+str(lift)
        shape=sh['SideMotor'+side].copy()
        shape.translate(App.Vector(0,0,lift))
        insertion_shapes[key]=shape
        insertion_pairs.append((key,'frame'))
rs=check_pairs(insertion_shapes,insertion_pairs,workers=4)
report['checks']['motor_top_insertion']=[{'a':a,'lift_mm':float(a[1:]),'volume':r.volume}
    for (a,b),r in zip(insertion_pairs,rs)]
# Main motor approaches from angled front/top along its local -Y axis.
# Both snap lips deliberately flex; the fixed frame and new support must clear.
main_rigid=sh['PendulumFrame'].cut(bg.rx(bg.main_latch_hooks(bg.P(p)),p.main_tilt.Value))
main_insert_shapes={'rigid_frame':main_rigid};main_insert_pairs=[]
main_direction=App.Rotation(App.Vector(1,0,0),p.main_tilt.Value).multVec(App.Vector(0,-1,0))
for distance in (0.,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
    key='main'+str(distance);shape=Part.makeCompound([sh[n] for n in ('MainMotor','MainGear','GMainGrub')]);shape.translate(main_direction*distance)
    main_insert_shapes[key]=shape;main_insert_pairs.append((key,'rigid_frame'))
rs=check_pairs(main_insert_shapes,main_insert_pairs,workers=3)
report['checks']['main_motor_insertion']={'direction':list(main_direction),
    'snap_lip_deflection_bound_mm':p.latch_hook_depth.Value,
    'samples':[{'pose':a,'volume':r.volume} for (a,b),r in zip(main_insert_pairs,rs)],
    'limitation':'The two snap lips are excluded only for the insertion envelope; printed-material flex and survival remain untested.'}
write_report()

report['assembly_sequence']=[
    'Prepare the printed pilots. Leave shells, output gears, caps, lids and the complete main motor module off.',
    'Drop side motors vertically through the open hatches. Fit each input pinion and tighten its M3x5 grub from above while the main module is absent.',
    'Outside the frame, fit the main pinion and tighten its M3x6 grub. Insert this complete module FROM angled front/top world(0,-0.766,+0.643), moving TOWARD the seat along(0,+0.766,-0.643). Spread only the two retaining lips; printed flex requires a fit test.',
    'Insert each driven gear and integral output shaft from the corresponding pole; mesh the spur teeth, then install the caps.',
    'Snap the motor lids into the frame: the four feet capture the motor top with 0.2 mm nominal clearance.',
    'Install the fixed electronics/battery and weight-shift cradle as the open subassembly.',
    'Fit the existing V2 bearings in the printed-pole adapters, slide on the unchanged V2 shells and close their seam.',
    'Slide the bearings and keyed arms onto the headless extensions; fit OD9 washers and M3x10 screws last.'
]
# Demonstrate bearing/arm insertion with removable retainers and spacers off,
# then deliberately attempt extension withdrawal to verify positive capture.
assembly_shapes=dict(sh)
assembly_pairs=[]
for side,sign in (('R',1),('L',-1)):
    for distance in (2.0,5.0,10.0,20.0,30.0):
        key='bearing-'+side+str(distance)
        shape=sh['PoleBearing'+side].copy();shape.translate(App.Vector(sign*distance,0,0))
        assembly_shapes[key]=shape
        for other in ('GSideExt'+side,'GArmGear'+side,'Cap'+side):
            assembly_pairs.append((key,other))
        key='arm-'+side+str(distance)
        shape=sh['GArm'+side].copy();shape.translate(App.Vector(sign*distance,0,0))
        assembly_shapes[key]=shape
        assembly_pairs.append((key,'GSideExt'+side))
    for distance in (0.3,0.5,1.0):
        key='withdraw-extension-'+side+str(distance)
        shape=sh['GSideExt'+side].copy();shape.translate(App.Vector(sign*distance,0,0))
        assembly_shapes[key]=shape
        assembly_pairs.append((key,'PoleBearing'+side))
rs=check_pairs(assembly_shapes,assembly_pairs,workers=4)
report['checks']['bearing_arm_insertion_overlaps']=[{'a':a,'b':b,'volume':r.volume}
    for (a,b),r in zip(assembly_pairs,rs) if not a.startswith('withdraw-') and r.volume>0.05]
report['checks']['extension_withdrawal_capture']=[{'a':a,'bearing':b,'blocked_volume':r.volume}
    for (a,b),r in zip(assembly_pairs,rs) if a.startswith('withdraw-')]
# Screwdriver approaches are checked with the shell halves and motor lids off.
tool_shapes=dict(sh)
tool_pairs=[]
removed={'ShellRightJ','ShellLeftJ','GArmLidR','GArmLidL','MainMotor','MainGear','GMainGrub'}
for side,sign in (('R',1),('L',-1)):
    g=bg.arm_gear_geom(bg.P(p))
    tip=App.Vector(sign*(g['xg0']-1.5),g['y'],g['z']+2.5-p.shaft_flat_depth.Value+5.5)
    tool_shapes['side-grub-tool-'+side]=Part.makeCylinder(1.0,30,tip,App.Vector(0,0,1))
for name in ('main','ws'):
    if name=='main':
        tip=App.Vector(p.main_motor_front_x.Value+10,-p.main_motor_radius.Value,2.5-p.shaft_flat_depth.Value+6.5)
        axis=App.Vector(0,0,1)
        rotate=App.Rotation(App.Vector(1,0,0),p.main_tilt.Value)
        tip=rotate.multVec(tip);axis=rotate.multVec(axis)
    else:
        g=bg.ws_geom(bg.P(p))
        tip=App.Vector(0,g['gy1']+p.ws_hub_length.Value/2,-g['d']-(2.5-p.shaft_flat_depth.Value)-4.5)
        axis=App.Vector(0,0,-1)
    tool_shapes[name+'-grub-tool']=Part.makeCylinder(1.0,30,tip,axis)
for tool in sorted(n for n in tool_shapes if '-tool' in n):
    for other in sh:
        if other not in removed and other not in {'GMainGrub','GWSGrub','GArmGrubR','GArmGrubL'}:
            tool_pairs.append((tool,other))
rs=check_pairs(tool_shapes,tool_pairs,workers=4)
report['checks']['grub_tool_access_overlaps']=[{'tool':a,'obstacle':b,'volume':r.volume}
    for (a,b),r in zip(tool_pairs,rs) if r.volume>0.05]
write_report()
print('V7 check summary',json.dumps({'invalid':report['checks']['invalid_objects'],
    'color_roundtrip':report['checks']['color_roundtrip'],
    'saved_motion_relations':report['checks']['saved_motion_relations'],
    'static_overlap_count':len(report['checks']['static_overlaps']),
    'arm_motion_overlap_count':len(report['checks']['arm_motion_overlaps']),
    'motor_top_insertion':report['checks']['motor_top_insertion']}),flush=True)
print('V7 candidate and measured checks saved to',OUT,flush=True)

checks=report['checks'];unresolved=[]
def require(ok,message):
    if not ok:unresolved.append(message)
require(not checks['missing_required_parts'],'Required physical parts missing.')
require(not checks['invalid_objects'] and not checks['motion_recompute_errors'],'Invalid or errored document objects.')
require(all(v['valid'] and v['volume']>0 for v in checks['parts'].values()),'Invalid physical solid.')
require(not checks['disconnected_printed_parts'],'Disconnected printed parts.')
require(checks['params_at_document_root'] and all(checks['shell_group_membership'].values()) and all(checks['internal_group_membership'].values()),'Incorrect rigid group membership.')
require(checks['color_roundtrip'] and checks['unique_part_color_count']>=8,'Colors failed save/reopen.')
require(all(checks['saved_motion_relations'].values()),'Saved motion relations failed.')
require(all(checks['cache_geometry_parameter_invalidation'][k] for k in ('changed','restored')),'Geometry parameter cache invalidation failed.')
require(not checks['motion_architecture']['params_backlinks'] and not checks['motion_architecture']['params_aliases'],'Motion feeds back into static parameters.')
require(checks['motion_architecture']['label']=='Motion' and checks['motion_architecture']['motion_at_document_root'],'Motion label/root incompatible with expressions.')
require(sorted(checks['motion_architecture']['dynamic_motion_links'].values())==sorted(bg.Gen.SWING_BUILDERS),'Unexpected dynamic Motion dependencies.')
for name in ('shell_unchanged','printed_v2_shell_unchanged','existing_v2_bearing_geometry'):
    require(all(abs(v['symmetric_difference'])<1e-3 for v in checks[name].values()),name+' failed.')
require(checks['cap_boss_material_preserved']['all_retained'],'Cap bosses not retained in frame.')
require(len(checks['main_fractional_mesh'])==10 and all(v['volume']<.05 for v in checks['main_fractional_mesh']),'Main ring/pinion fractional motion interference.')
require(len(checks['motor_top_insertion'])==18 and all(v['volume']<.05 for v in checks['motor_top_insertion']),'Side motor insertion interference.')
require(len(checks['main_motor_insertion']['samples'])==11 and all(v['volume']<.05 for v in checks['main_motor_insertion']['samples']),'Main motor rigid insertion interference.')
require(not checks['bearing_arm_insertion_overlaps'],'Bearing/arm insertion interference.')
require(len(checks['extension_withdrawal_capture'])==6 and all(v['blocked_volume']>.05 for v in checks['extension_withdrawal_capture']),'Output extension lacks positive axial capture.')
require(len(checks['actual_metal_contacts'])==28 and all(v['gap']<.05 and v['volume']<.01 for v in checks['actual_metal_contacts']),'Metal set screws do not contact actual steel flats.')
require(len(checks['actual_coupler_motor_fit'])==28 and all(v['volume']<.05 for v in checks['actual_coupler_motor_fit']),'Actual coupler/motor overlap at swing.')
require(not checks['grub_tool_access_overlaps'],'Grub tool access blocked in stated assembly stage.')
# Retain raw measured contacts and admit only named, bounded physical fits.
fit_bounds={frozenset(('GArmGrub'+side,'GArmPinion'+side)):(9.,11.,'M3x5 pinion thread') for side in ('R','L')}
fit_bounds.update({frozenset(('GArmRetainer'+side,'GSideExt'+side)):(19.,21.,'M3x10 extension thread') for side in ('R','L')})
fit_bounds.update({frozenset(('GCapScrews','PendulumFrame')):(75.,81.,'Six M3 cap threads'),frozenset(('GMainGrub','MainGear')):(12.,13.,'M3x6 main thread'),frozenset(('GWSGrub','WSGearPrint')):(7.5,8.7,'M3x4 WS thread'),frozenset(('GArmPlateR','PendulumFrame')):(2.8,3.8,'Fixed-sun split snap ridge')})
report['intentional_contacts']=[];unexpected=[]
for sample in ('static_overlaps','arm_motion_overlaps','weight_shift_overlaps'):
    for row in checks[sample]:
        def canonical(name):return next((n for n in sorted(VISIBLE,key=len,reverse=True) if name.endswith(n)),name)
        pair=frozenset((canonical(row['a']),canonical(row['b'])));rule=fit_bounds.get(pair)
        if sample=='weight_shift_overlaps' and row['a'].startswith(('WS-90.0','WS90.0')) and canonical(row['a'])=='BatteryCase' and canonical(row['b']) in {'GSwitchA','GSwitchB'}:
            rule=(3.,3.7,'Endstop round-plunger nominal0.4mm compression; body isolation checked in final repair report')
        if rule and rule[0]<row['volume']<rule[1]:report['intentional_contacts'].append(dict(sample=sample,minimum=rule[0],maximum=rule[1],classification=rule[2],**row))
        else:unexpected.append(dict(sample=sample,**row))
checks['unexpected_overlaps']=unexpected
require(not unexpected,'Unexpected static or motion interference.')
cap_shapes={'frame':d.getObject('PendulumFrame').Shape};cap_pairs=[]
for index,solid in enumerate(d.getObject('GCapScrews').Shape.Solids):
    name='cap'+str(index);cap_shapes[name]=solid;cap_pairs.append((name,'frame'))
cap_results=check_pairs(cap_shapes,cap_pairs,workers=3)
checks['individual_cap_threads']=[{'screw':a,'volume':result.volume} for (a,b),result in zip(cap_pairs,cap_results)]
require(len(cap_results)==6 and all(12.<result.volume<14. for result in cap_results),'Missing or unengaged individual cap screw.')
report.update(ready=not unresolved,status='passed' if not unresolved else 'failed',unresolved=unresolved)
d.saveAs(str(candidate));write_report()
print('FINAL V7 readiness',report['ready'],report['unresolved'],flush=True)
