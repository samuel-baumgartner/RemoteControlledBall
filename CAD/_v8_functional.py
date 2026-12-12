"""Connect V8 drive motion and restore every fitted part's persistent colors.

Run with remote-work cad-gui CAD/_v8_functional.py. This never edits the input
file: the reviewed result and reopened screenshots go to REMOTE_OUTPUT_DIR.
Angles are global +X rotations on either side, not outward-view rotations.
"""
import itertools
import json
import os
from pathlib import Path
import shutil
import sys
import time

import FreeCAD as App
import FreeCADGui as Gui
import Part

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0, str(ROOT / 'tools'))
from parallel_collision import check_pairs
from v8_view import reset_camera

PHYSICAL = {
    'PendulumFrame', 'BatteryCase', 'GArmPlateR', 'WSGearPrint', 'MainGear',
    'GSideExtR', 'GSideExtL', 'GArmR', 'GArmL', 'CapR', 'CapL',
    'ShellRightJ', 'ShellLeftJ',
    'GArmGearR', 'GArmGearL', 'GArmPinionR', 'GArmPinionL',
    'GArmLidR', 'GArmLidL', 'GPoleAdapterR', 'GPoleAdapterL',
    'GArmRetainerR', 'GArmRetainerL','GOutputSpacerR','GOutputSpacerL', 'GArmPinionScrewR', 'GArmPinionScrewL',
    'GMainGrub','GWSGrub','GWSFixedRetainer','GCapScrewR0','GCapScrewR1','GCapScrewL0','GCapScrewL1',
    'SideMotorR', 'SideMotorL', 'MainMotor', 'WSMotor',
    'GBoard_cnc', 'GBoard_steck', 'GBoard_stepdown',
    'Battery', 'PoleBearingR', 'PoleBearingL', 'GSwitchA', 'GSwitchB',
    'GXT60', 'GCoins', 'GCoinRetainerR','GCoinRetainerL',
}


def expr(o, value):
    o.setExpression('Placement', value)


def rx(angle):
    return f'placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); {angle}))'


def orbit_x(y, z, angle):
    return (f'placement(vector(0 mm; {y}; {z}); rotation(vector(1; 0; 0); {angle}))'
            f' * placement(vector(0 mm; -({y}); -({z})); rotation(vector(1; 0; 0); 0 deg))')


def world_shape(obj):
    sh=obj.Shape.copy()
    sh.Placement=obj.getGlobalPlacement().multiply(obj.Placement.inverse()).multiply(sh.Placement)
    return sh


def center_of_mass(shape):
    solids=shape.Solids
    total=sum(s.Volume for s in solids)
    if total<=0:raise RuntimeError('Zero-volume physical part')
    result=App.Vector()
    for solid in solids:result=result+solid.CenterOfMass*solid.Volume
    return result/total


def snapshot(d):
    missing = sorted(n for n in PHYSICAL if d.getObject(n) is None)
    if missing:raise RuntimeError('Missing physical parts: '+', '.join(missing))
    return {n:world_shape(d.getObject(n)) for n in PHYSICAL}


import ballgen8
import ballgen8_functional as bg
import ballgen5
import ballgen2

src = ROOT / 'Ball_v8.FCStd'
d = App.openDocument(str(src))
p = d.getObject('Params')
motion=d.getObject('Motion')
if motion is None:motion=d.addObject('App::VarSet','Motion')
motion.Label='Motion'
control_names=('arm_angle_r','arm_angle_l','swing','shell_angle','chassis_angle')
for name in control_names:
    if name not in motion.PropertiesList:
        motion.addProperty('App::PropertyAngle',name,'Motion','Assembly pose; does not rebuild fixed printed geometry')
    setattr(motion,name,0)
    if name in p.PropertiesList:
        p.setExpression(name,None)
        setattr(p,name,0)
        p.setEditorMode(name,2)
if 'motor_shaft_length' not in p.PropertiesList:
    p.addProperty('App::PropertyLength','motor_shaft_length','Hardware','Stock V2 NEMA17 shaft projection; no cutting or substitute motor')
p.motor_shaft_length=23.5
# Reuse real stock V2 hardware dimensions; keep the 105:15 tooth band at x66.
for name,value in [('arm_motor_x',6.0),('arm_gear_gap',20.5),('ws_motor_y0',19.5),('battery_y0',-0.3),('stepdown_d',62.5),('steck_d',45.1)]:
    p.setExpression(name,None)
    setattr(p,name,value)
p.arm_axis_y=36*__import__('math').cos(__import__('math').radians(228))
p.arm_axis_z=36*__import__('math').sin(__import__('math').radians(228))
# The user's already-fitted V2 bearings are the source of truth. Their
# current7.5mm interface intentionally overrides a generic catalog width.
import zipfile
import xml.etree.ElementTree as ET
with zipfile.ZipFile(ROOT/'Ball_ringgear_v2.FCStd') as archive:
    v2xml=ET.fromstring(archive.read('Document.xml'))
v2props=v2xml.find('./ObjectData/Object[@name="Params"]/Properties')
bearing_reference={}
for name in ('bearing_bore','bearing_od','bearing_width','bearing_seat_fit','bearing_shaft_fit',
             'pole_bearing_od','pole_bearing_width','pole_bearing_x'):
    node=v2props.find('./Property[@name="'+name+'"]')
    value=float(node[0].attrib['value'])
    p.setExpression(name,None)
    setattr(p,name,value)
    bearing_reference[name]=value
p.ws_shaft_length=p.motor_shaft_length
for side in ('R','L'):
    d.getObject('SideMotor'+side+'Shaft').setExpression('Height','Params.motor_shaft_length')
d.getObject('SideMotorLShaft').setExpression('Placement.Base.x','-(Params.arm_motor_x + Params.motor_length + Params.motor_shaft_length)')
d.getObject('MainMotorShaft').setExpression('Height','Params.motor_shaft_length')

import ballgen8_functional as bg
for obj in d.Objects:
    if hasattr(obj,'Kind') and obj.Kind:
        # A local PropertyLink makes App::Part ownership absorb Params and
        # recursively move unrelated parts. The parameter set is global.
        if obj.getTypeIdOfProperty('Params')!='App::PropertyLinkGlobal':
            obj.removeProperty('Params')
            obj.addProperty('App::PropertyLinkGlobal','Params','Generator','Global parameter set; never claim into a carrier')
            obj.Params=p
        if obj.Kind in {'WSBore','WSHub','WSGrub'}:
            if 'Motion' not in obj.PropertiesList:
                obj.addProperty('App::PropertyLinkGlobal','Motion','Generator','Dynamic WS pose dependency')
            obj.Motion=motion
        obj.Proxy=bg.Gen.__new__(bg.Gen)

for side in ('R','L'):
    name = 'GArmPinionScrew'+side
    if not d.getObject(name):
        obj=bg.make(d,name,'ArmPinionScrew'+side,p,'M3x6 arm pinion grub screw '+side)
        d.getObject('Pendulum').addObject(obj)
for name in ('GArmPinionR','GArmPinionL','GArmDriveCut','GArmLidR','GArmLidL'):
    obj=d.getObject(name)
    if obj:
        obj.touch()

for name,kind in [('GArmSweep','ArmSweep'),('GCapMounts','CapMounts'),('GCapPilots','CapPilots'),('GMainGrub','MainGrub'),('GWSGrub','WSGrub'),('GWSFixedRetainer','WSFixedRetainer'),('GBoardMountReliefs','BoardMountReliefs'),('GXT60TailClearance','XT60TailClearance')]:
    if not d.getObject(name):
        bg.make(d,name,kind,p)
for side in ('R','L'):
    if not d.getObject('GCoinRetainer'+side):bg.make(d,'GCoinRetainer'+side,'CoinRetainer'+side,p,'Removable coin snap cover '+side)
for name in ('GCapMounts','GCapPilots','GBoardMountReliefs','GXT60TailClearance'):
    d.getObject('Pendulum').addObject(d.getObject(name))
for side in ('R','L'):
    if not d.getObject('GOutputSpacer'+side):
        bg.make(d,'GOutputSpacer'+side,'OutputSpacer'+side,p,'Printed 608 inner-race thrust spacer '+side)
    if not d.getObject('GArmRetainer'+side):
        bg.make(d,'GArmRetainer'+side,'ArmRetainer'+side,p,'M3x10 screw and OD9 washer '+side)
    for suffix,kind in [('Tabs','CapTabs'),('Clearance','CapClearance')]:
        if not d.getObject('GCap'+suffix+side):
            bg.make(d,'GCap'+suffix+side,kind+side,p)
        d.getObject('Pendulum').addObject(d.getObject('GCap'+suffix+side))
    body=d.getObject('CapBody'+side)
    body.Shapes=[o for o in body.Shapes if o.Name!='GCapLugs'+side]+[d.getObject('GCapTabs'+side)]
    holes=d.getObject('CapHoles'+side)
    holes.Shapes=list(holes.Shapes)+[d.getObject('GCapClearance'+side)]
    for index in (0,1):
        name='GCapScrew'+side+str(index)
        if not d.getObject(name):
            bg.make(d,name,'CapScrew'+side+str(index),p,'M2x16 countersunk cap screw '+side+str(index))
frame=d.getObject('PendulumFrame')
frame.Shapes=list(frame.Shapes)+[d.getObject('GCapMounts')]
cutters=d.getObject('PendulumCutters')
cutters.Shapes=list(cutters.Shapes)+[d.getObject(name) for name in ('GArmSweep','GCapPilots','GBoardMountReliefs','GXT60TailClearance')]
# Preserve independent sweep topology through the native frame boolean chain.
for name in ('PendulumCutters','PendulumFrameCut','PendulumTrimmed','PendulumFrame'):
    d.getObject(name).Refine=False

# The historical steck-named feature is the actual NodeMCU, not the
# unused breadboard carrier rectangle. Old ad-hoc -1.1 mm displacement made
# it intersect its own retention lip; the new motor position clears it.
d.getObject('GBoard_steck').Kind='EspBoard'
d.getObject('GBoard_steck').setExpression('Placement',None)
d.getObject('GBoard_steck').Placement=App.Placement()
d.getObject('GBoard_steck').Label='NodeMCU ESP8266 — seated in printed corner rests and snap fingers'

# Normalize actual ownership: root-level parts previously stayed behind when
# their chassis App::Part was moved. Each physical part belongs to one carrier.
shell_parts={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'}
for name in PHYSICAL:
    obj=d.getObject(name)
    if obj:
        d.getObject('ShellAssembly' if name in shell_parts else 'Pendulum').addObject(obj)
for carrier in ('Pendulum','ShellAssembly'):
    group=d.getObject(carrier)
    if p in group.Group:
        group.removeObject(p)
for name in PHYSICAL:
    expected='ShellAssembly' if name in shell_parts else 'Pendulum'
    if d.getObject(name) not in d.getObject(expected).Group:
        raise RuntimeError('Wrong physical carrier: '+name+' expected '+expected)
for name in ('GPoleAdapterR','GPoleAdapterL'):
    expr(d.getObject(name),None)
    d.getObject(name).Placement=App.Placement()
expr(d.getObject('Pendulum'),rx('Motion.chassis_angle'))

for side in ('R','L'):
    d.getObject('PoleBearing'+side).Label='Existing V2 bearing '+side+' — '+str(bearing_reference['bearing_bore'])+' x '+str(bearing_reference['bearing_od'])+' x '+str(bearing_reference['bearing_width'])+' mm'

# The entire physical output chain is driven by one parameter on each side.
# Previously these five parts had unrelated identity placements.
for side in ('R', 'L'):
    angle = 'Motion.arm_angle_' + side.lower()
    for name in ('GArmGear', 'GSideExt', 'GArm', 'GArmRetainer','GOutputSpacer'):
        expr(d.getObject(name + side), rx(angle))
    drive = angle + ' * Params.arm_gear_teeth / Params.arm_pinion_teeth'
    transform = orbit_x('Params.arm_axis_y', 'Params.arm_axis_z', drive)
    expr(d.getObject('GArmPinion' + side), transform)
    expr(d.getObject('GArmPinionScrew' + side), transform)
    # Rotate the D shaft with its pinion; leave the stator and connector fixed.
    expr(d.getObject('SideMotor' + side + 'ShaftD'), transform)
    d.getObject('GArm' + side).Label = 'Arm ' + side + ' — keyed taper, retained by M3 screw and washer'
    d.getObject('GSideExt' + side).Label = 'Output extension ' + side + ' — gear D shaft to keyed arm'

# The printed V2 internal ring drives the pinion with equal rotation direction.
# Tilt first establishes the eccentric shaft center, then self rotation occurs
# around that shaft. The shaft D flat follows exactly the same self rotation.
# The old profile animated only its teeth. The complete pinion now rotates as
# one rigid body, so remove that old profile spin to avoid doubling it.
expr(d.getObject('PinionProfile'),'placement(vector(Params.ring_x; -Params.main_motor_radius; 0); rotation(vector(1; 0; 0); Params.pinion_phase) * rotation(vector(0; 1; 0); 90))')
spin = '(Motion.shell_angle - Motion.chassis_angle) * Params.ring_teeth / Params.pinion_teeth'
main = orbit_x('-Params.main_motor_radius', '0 mm', spin)
expr(d.getObject('MainGear'), rx('Params.main_tilt') + ' * ' + main)
expr(d.getObject('MainMotorShaftD'), main)
expr(d.getObject('GMainGrub'),rx('Params.main_tilt')+' * '+main)

# The WS pinion already has orbit + self-spin in WSGearProfile. Its rotor D flat
# previously stayed fixed in the stator. The motor model reverses local Y, so
# positive local rotor spin becomes negative pinion spin in cradle coordinates.
expr(d.getObject('WSMotorShaftD'), 'placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 1; 0); Motion.swing * Params.ws_sun_teeth / Params.ws_gear_teeth))')
for side in ('R','L'):
    expr(d.getObject('GCoinRetainer'+side),'placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 1; 0); -Motion.swing))')

ref=App.openDocument(str(ROOT/'Ball_v5.FCStd'))
borrow={'GArmGearR':'MainGear','GArmGearL':'MainGear',
        'GArmPinionR':'MainGear','GArmPinionL':'MainGear',
        'GArmLidR':'CapR','GArmLidL':'CapL',
        'GArmRetainerR':'SideMotorR','GArmRetainerL':'SideMotorL','GOutputSpacerR':'CapR','GOutputSpacerL':'CapL',
        'GPoleAdapterR':'CapR','GPoleAdapterL':'CapL',
        'GArmPinionScrewR':'SideMotorR','GArmPinionScrewL':'SideMotorL',
        'GCoinRetainerR':'CapR','GCoinRetainerL':'CapR','GMainGrub':'MainMotor','GWSGrub':'WSMotor','GWSFixedRetainer':'MainMotor',
        'GCapScrewR0':'MainMotor','GCapScrewR1':'MainMotor','GCapScrewL0':'MainMotor','GCapScrewL1':'MainMotor'}
for n in PHYSICAL:
    obj=d.getObject(n)
    base=ref.getObject(borrow.get(n,n))
    if obj and base and hasattr(obj.ViewObject,'ShapeAppearance'):
        obj.ViewObject.ShapeAppearance=(base.ViewObject.ShapeAppearance[0],)
App.closeDocument(ref.Name)
App.setActiveDocument(d.Name)
for name in ('Pendulum','ShellAssembly'):
    vo=d.getObject(name).ViewObject
    if 'OverrideMaterial' in vo.PropertiesList:
        vo.OverrideMaterial=False
for name in ('Pendulum','ShellAssembly'):d.getObject(name).ViewObject.Visibility=True
for obj in d.Objects:
    if hasattr(obj, 'ViewObject') and obj.ViewObject:
        if obj.Name not in ('Pendulum','ShellAssembly'):
            obj.ViewObject.Visibility = obj.Name in PHYSICAL
        if obj.Name in PHYSICAL:
            obj.ViewObject.DisplayMode = 'Flat Lines'
            # Restore color display after monochrome/material overrides.
            obj.ViewObject.LineColor = (0.10, 0.10, 0.10)
            if obj.Name.startswith('GArmPinionScrew'):
                obj.ViewObject.ShapeColor=(0.60,0.62,0.65)
            if obj.Name.startswith('GAxleClamp'):
                obj.ViewObject.ShapeColor = (0.95, 0.55, 0.12)
                obj.ViewObject.Transparency = 0
            if obj.Name.startswith('GPoleAdapter'):
                obj.ViewObject.ShapeColor = (0.45, 0.7, 0.95)
            if obj.Name.startswith('Shell'):
                obj.ViewObject.Transparency = 80

# Rewrite only exact pose tokens, preserving dimensional swing_max fields.
import re
pose_pattern=re.compile(r'(?<!\w)\.?(?:Params|Motion)\.(arm_angle_r|arm_angle_l|swing|shell_angle|chassis_angle)\b')
for obj in d.Objects:
    for path,expression in list(obj.ExpressionEngine):
        rewritten=pose_pattern.sub(lambda m:'<<Motion>>.'+m.group(1),expression)
        if rewritten!=expression:obj.setExpression(path,rewritten)
if any('Motion' in expression for path,expression in p.ExpressionEngine):
    raise RuntimeError('Geometry Params must not depend on Motion')
for obj in d.Objects:
    if hasattr(obj,'Kind') and obj.Kind:
        obj.touch()
print('recompute connected model', flush=True)
d.recompute()
for name in PHYSICAL:
    obj=d.getObject(name)
    if obj and hasattr(obj.ViewObject,'ShapeAppearance'):
        appearance=list(obj.ViewObject.ShapeAppearance)
        if appearance:
            obj.ViewObject.ShapeAppearance=(appearance[0],)
errors = [(o.Name, str(o.State)) for o in d.Objects if any(x in o.State for x in ('Invalid', 'Error'))]
print('ERRORS', errors, flush=True)
if errors:
    raise RuntimeError(str(errors))
# Emit reviewable colors before potentially expensive validation batches.
reset_camera(d,PHYSICAL)
checkpoint=OUT/'Ball_v8_checkpoint.FCStd'
d.saveAs(str(checkpoint))
App.closeDocument(d.Name)
d=App.openDocument(str(checkpoint))
p=d.getObject('Params')
motion=d.getObject('Motion')
reset_camera(d,PHYSICAL)
Gui.activeDocument().activeView().saveImage(str(OUT/'v8_checkpoint.png'),1600,1200,'White')
for name in ('ShellRightJ','ShellLeftJ'):
    d.getObject(name).ViewObject.Visibility=False
Gui.updateGui()
Gui.activeDocument().activeView().saveImage(str(OUT/'v8_checkpoint_internal.png'),1600,1200,'White')
for name in ('ShellRightJ','ShellLeftJ'):
    d.getObject(name).ViewObject.Visibility=True
print('CHECKPOINT',checkpoint,flush=True)
if os.environ.get('CAD_CHECKPOINT_ONLY')=='1':
    topology={}
    for name in sorted(PHYSICAL):
        obj=d.getObject(name)
        if obj:
            sh=obj.Shape
            ss=sorted(sh.Solids,key=lambda x:x.Volume,reverse=True)
            item={'valid':sh.isValid(),'solids':len(ss),'diffuse':list(obj.ViewObject.ShapeAppearance[0].DiffuseColor[:3]),'appearance_count':len(obj.ViewObject.ShapeAppearance),'visible':obj.ViewObject.Visibility,'pieces':[]}
            for solid in ss:
                b=solid.BoundBox
                item['pieces'].append({'volume':solid.Volume,'bounds':[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]})
            topology[name]=item
    import hashlib
    (OUT/'v8_checkpoint_source.json').write_text(json.dumps({'generator_sha256':hashlib.sha256((ROOT/'generator'/'ballgen8_functional.py').read_bytes()).hexdigest(),'builder_sha256':hashlib.sha256((ROOT/'_v8_functional.py').read_bytes()).hexdigest(),'stock_shaft_mm':float(p.motor_shaft_length),'bearing_width_mm':float(p.bearing_width),'ws_motor_y0':float(p.ws_motor_y0),'battery_y0':float(p.battery_y0),'stepdown_d':float(p.stepdown_d)},indent=2))
    (OUT/'v8_checkpoint_carriers.json').write_text(json.dumps({name:[o.Name for o in d.getObject(name).Group] for name in ('Pendulum','ShellAssembly')},indent=2))
    (OUT/'v8_checkpoint_report.json').write_text(json.dumps(topology,indent=2))
    print('CHECKPOINT_TOPOLOGY',json.dumps({n:x['solids'] for n,x in topology.items()}),flush=True)
    raise SystemExit(0)
# Prove the stored cutter still covers actual physical parts after every
# downstream document boolean has executed; BREP validity alone is insufficient.
sweep_coverage=[]
coverage_shapes={'envelope':d.GArmSweep.Shape.copy()}
coverage_pairs=[]
for angle in (-90,0,90):
    for name in ('BatteryCase','GCoins','GCoinRetainerR','GCoinRetainerL'):
        key=name+'@'+str(angle)
        coverage_shapes[key]=bg.ry(d.getObject(name).Shape,angle)
        coverage_pairs.append((key,'envelope'))
coverage_results=check_pairs(coverage_shapes,coverage_pairs,workers=3)
for pair,result in zip(coverage_pairs,coverage_results):
    missing=max(0,coverage_shapes[pair[0]].Volume-result.volume)
    sweep_coverage.append({'part_pose':pair[0],'missing_mm3':missing})
    if missing>.05:raise RuntimeError('Stored sweep misses '+pair[0]+': '+str(missing)+'mm3')
print('STORED_SWEEP_COVERAGE',json.dumps(sweep_coverage),flush=True)
neutral = snapshot(d)
import hashlib
report = {'generator_sha256':hashlib.sha256((ROOT/'generator'/'ballgen8_functional.py').read_bytes()).hexdigest(),'builder_sha256':hashlib.sha256((ROOT/'_v8_functional.py').read_bytes()).hexdigest(),'collision_helper_sha256':hashlib.sha256((ROOT/'tools'/'parallel_collision.py').read_bytes()).hexdigest(),'bearing_reference':bearing_reference,'stored_sweep_coverage':sweep_coverage,'invalid': errors, 'solids': {}, 'motion': [], 'collisions': [], 'colors': {}}
for n, sh in neutral.items():
    report['solids'][n] = {'valid': sh.isValid(), 'solids': len(sh.Solids), 'volume': sh.Volume}
    if not sh.isValid() or sh.isNull():
        raise RuntimeError('Invalid fitted part ' + n)

# Compare exact saved printed-shell solids against V2 without altering geometry.
v2 = App.openDocument(str(ROOT / 'Ball_ringgear_v2.FCStd'))
report['shell_bounds'] = {}
for name in ('ShellRightJ', 'ShellLeftJ'):
    a, b = neutral[name], v2.getObject(name).Shape
    report['shell_bounds'][name] = {'v8_volume': a.Volume, 'v2_volume': b.Volume,
                                  'symmetric_difference': a.cut(b).Volume+b.cut(a).Volume}
    if report['shell_bounds'][name]['symmetric_difference']>0.01:
        raise RuntimeError('Printed V2 shell changed: '+name)
App.closeDocument(v2.Name)
App.setActiveDocument(d.Name)

# A moving sample must follow all rigid output-chain placements, not merely a
# transformed copy in the collision checker. Check both arms independently.
for name, value in [('arm_angle_r', 30), ('arm_angle_l', -30)]:
    setattr(motion, name, value)
    started=time.monotonic()
    d.recompute()
    elapsed=time.monotonic()-started
    side = name[-1].upper()
    states = {n: float(d.getObject(n+side).Placement.Rotation.Angle * 180 / 3.141592653589793)
              for n in ('GArmGear', 'GSideExt', 'GArm', 'GArmRetainer','GOutputSpacer')}
    report['motion'].append({'parameter':name,'value':value,'recompute_seconds':elapsed,'rotations':states})
    for n in states:
        expected = App.Placement(App.Vector(), App.Rotation(App.Vector(1,0,0),value))
        actual = d.getObject(n+side).Placement
        if not actual.isSame(expected, 1e-7):
            raise RuntimeError('Disconnected placement '+n+side)
    setattr(motion, name, 0)
    d.recompute()

# Verify real carrier behavior, not just stored expressions.
report['carrier_motion']=[]
motion.chassis_angle=10
d.recompute()
for name in sorted(PHYSICAL):
    if name in {'MainGear','MainMotor','GMainGrub'}:
        continue
    actual=center_of_mass(world_shape(d.getObject(name)))
    expected=center_of_mass(neutral[name])
    if name not in shell_parts:
        expected=App.Rotation(App.Vector(1,0,0),10).multVec(expected)
    error=(actual-expected).Length
    report['carrier_motion'].append({'part':name,'error_mm':error})
    if error>1e-5:
        raise RuntimeError('Actual carrier failed: '+name+' error '+str(error))
motion.chassis_angle=0
d.recompute()

report['main_mesh']=[]
for angle in (0,1,2,3,6,12,30):
    motion.shell_angle=angle
    d.recompute()
    sh={n:world_shape(d.getObject(n)) for n in ('MainGear','ShellRightJ')}
    rr=check_pairs(sh,[('MainGear','ShellRightJ')],workers=1)
    report['main_mesh'].append({'shell_angle':angle,'volume':rr[0].volume})
    print('MAIN_MESH',angle,rr[0].volume,flush=True)
motion.shell_angle=0
d.recompute()

report['ws_sweep']=[]
ws_moving=['WSMotor','BatteryCase','WSGearPrint','GCoins','GWSGrub','GCoinRetainerR','GCoinRetainerL']
ws_fixed=sorted(PHYSICAL-set(ws_moving))
for angle in (-float(p.swing_max_neg),-82,-78,-75,-72,-60,-30,0,30,60,72,75,78,82,float(p.swing_max)):
    motion.swing=angle
    started=time.monotonic()
    d.recompute()
    elapsed=time.monotonic()-started
    sh={n:world_shape(d.getObject(n)) for n in ws_moving+ws_fixed}
    pp=[(a,b) for a in ws_moving for b in ws_fixed]
    rr=check_pairs(sh,pp,workers=3)
    hits=[{'pair':pair,'volume':r.volume,'bounds':r.bounds} for pair,r in zip(pp,rr) if r.volume>.05]
    for hit in hits:
        hit['accepted']=False
        switch='GSwitchA' if angle==float(p.swing_max) else ('GSwitchB' if angle==-float(p.swing_max_neg) else None)
        if switch and set(hit['pair'])=={'BatteryCase',switch}:
            # Only the actual switch plunger may be depressed at the hard stop.
            ppgeom=bg.P(p)
            a,h,xb0,xb1,wb=bg.switch_dims(ppgeom)
            plunger=bg._placed(Part.makeCylinder(float(p.switch_plunger_diameter)/2,float(p.switch_plunger_height),App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),bg.stop_matrix(ppgeom,1 if switch=='GSwitchA' else -1))
            residual=sh['BatteryCase'].common(sh[switch]).cut(plunger).Volume
            hit['outside_plunger_mm3']=residual
            hit['classification']='Intentional end-stop plunger depression; configured travel '+str(float(p.endstop_approach))+'mm'
            hit['accepted']=residual<.001 and hit['volume']<=3.5
    report['ws_sweep'].append({'angle':angle,'recompute_seconds':elapsed,'hits':hits})
    print('WS_SWEEP',angle,json.dumps(hits),flush=True)
motion.swing=0
d.recompute()

report['coin_retention']={'coin_count':len(neutral['GCoins'].Solids),'covers':{}}
if report['coin_retention']['coin_count']!=32:raise RuntimeError('Existing32 coin mass changed')
for side in ('R','L'):
    cap=neutral['GCoinRetainer'+side]
    report['coin_retention']['covers'][side]={'valid':cap.isValid(),'solids':len(cap.Solids),'cradle_overlap':cap.common(neutral['BatteryCase']).Volume,'coin_overlap':cap.common(neutral['GCoins']).Volume,'ridge_undercut_mm':.25,'groove_depth_mm':.4,'finger_length_mm':8.2,'required_release_deflection_mm':.4}
    if len(cap.Solids)!=1 or report['coin_retention']['covers'][side]['cradle_overlap']>.05 or report['coin_retention']['covers'][side]['coin_overlap']>.05:raise RuntimeError('Coin cover fit failed')

# All fitted pairs, including formerly hidden clamps. Signed fit values remain
# reported for review; the checker never silently turns incomplete into clear.
pairs = list(itertools.combinations(sorted(neutral), 2))
results = check_pairs(neutral, pairs, workers=4)
for pair, result in zip(pairs, results):
    if result.volume > 0.05:
        report['collisions'].append({'pair':pair,'volume':result.volume,'bounds':result.bounds})
print('STATIC_HITS', json.dumps(report['collisions']), flush=True)

# Collision samples use immutable copies of the exact generated solids. Motion
# expression coherence was checked above against real recomputed placements.
report['sweep'] = []
for side in ('R','L'):
    moving = ['GArmGear'+side,'GSideExt'+side,'GArm'+side,'GArmRetainer'+side,'GOutputSpacer'+side,
              'GArmPinion'+side,'GArmPinionScrew'+side]
    blockers = ['PendulumFrame','Cap'+side,'GArmLid'+side,'ShellRightJ','ShellLeftJ']
    for angle in (-90,-45,7.5,15,30,45,90):
        sampled = {n:neutral[n].copy() for n in moving+blockers}
        for n in moving:
            if 'Pinion' in n:
                sampled[n].rotate(App.Vector(0,float(p.arm_axis_y),float(p.arm_axis_z)),App.Vector(1,0,0),7*angle)
            else:
                sampled[n].rotate(App.Vector(),App.Vector(1,0,0),angle)
        pp=[(a,b) for a in moving for b in blockers]+[('GArmGear'+side,'GArmPinion'+side)]
        rr=check_pairs(sampled,pp,workers=4)
        hits=[{'pair':pair,'volume':r.volume,'bounds':r.bounds} for pair,r in zip(pp,rr) if r.volume>0.05]
        report['sweep'].append({'side':side,'angle':angle,'hits':hits})
        print('SWEEP',side,angle,json.dumps(hits),flush=True)

# Open-shell insertion order: gears first from the poles, side motor and its
# retained pinion through the open top hatch, then lid. Sample top withdrawal
# against the fixed frame with arm gears removed; shell must be off for this.
report['insertion'] = []
for side in ('R','L'):
    for distance in (4,12,24,48,64,80):
        moving = {}
        for n in ('SideMotor'+side,'GArmPinion'+side,'GArmPinionScrew'+side):
            moving[n] = neutral[n].copy()
            moving[n].translate(App.Vector(0,0,distance))
        moving['PendulumFrame']=neutral['PendulumFrame']
        pp=[(n,'PendulumFrame') for n in moving if n!='PendulumFrame']
        rr=check_pairs(moving,pp,workers=4)
        hits=[{'pair':pair,'volume':r.volume} for pair,r in zip(pp,rr) if r.volume>0.05]
        report['insertion'].append({'side':side,'withdraw_z':distance,'hits':hits})
        print('INSERT',side,distance,json.dumps(hits),flush=True)

# With the lid removed a 3 mm diameter hex driver must reach each M3 screw
# straight from +z. Exclude the screw, its pinion and its shaft from obstacles.
report['driver_access'] = []
g=bg.arm_gear_geom(bg.P(p))
for side,sign in (('R',1),('L',-1)):
    tool=Part.makeCylinder(1.5,65,App.Vector(sign*(g['xg0']-2),g['y'],g['z']+8.1),App.Vector(0,0,1))
    shapes={'driver':tool}
    blockers=['PendulumFrame','GArmGear'+side,'Cap'+side]
    shapes.update({n:neutral[n] for n in blockers})
    pp=[('driver',n) for n in blockers]
    rr=check_pairs(shapes,pp,workers=4)
    report['driver_access'].append({'side':side,'hits':[{'pair':pair,'volume':r.volume} for pair,r in zip(pp,rr) if r.volume>0.05]})

# Main drive enters its open radial slot with the pinion already retained.
for distance in (4,12,24,40):
    shift=App.Rotation(App.Vector(1,0,0),float(p.main_tilt)).multVec(App.Vector(0,-distance,0))
    sh={n:neutral[n].copy() for n in ('MainMotor','MainGear','GMainGrub')}
    for shape in sh.values():shape.translate(shift)
    blockers=['PendulumFrame','SideMotorR','SideMotorL']
    sh.update({n:neutral[n] for n in blockers})
    pp=[(a,b) for a in ('MainMotor','MainGear','GMainGrub') for b in blockers]
    rr=check_pairs(sh,pp,workers=3)
    hits=[{'pair':pair,'volume':r.volume} for pair,r in zip(pp,rr) if r.volume>.05]
    for hit in hits:
        hit['accepted']=False
        if set(hit['pair'])=={'MainMotor','PendulumFrame'}:
            hooks=bg.rx(bg.main_latch_hooks(bg.P(p)),float(p.main_tilt))
            residual=sh['MainMotor'].common(sh['PendulumFrame']).cut(hooks).Volume
            hit['outside_elastic_hooks_mm3']=residual
            hit['classification']='Intentional elastic deflection of the main holder snap hooks during insertion'
            hit['accepted']=residual<.001 and hit['volume']<=15
    report['insertion'].append({'part':'main motor with pinion','withdraw_mm':distance,'hits':hits})

# Caps and captured rings are assembled before the shell halves close.
for side,sign in (('R',1),('L',-1)):
    for distance in (4,12,24):
        sh={n:neutral[n].copy() for n in ('Cap'+side,'GArmGear'+side)}
        for shape in sh.values():shape.translate(App.Vector(sign*distance,0,0))
        blockers=['PendulumFrame','SideMotor'+side,'GArmPinion'+side]
        sh.update({n:neutral[n] for n in blockers})
        pp=[(a,b) for a in ('Cap'+side,'GArmGear'+side) for b in blockers]
        rr=check_pairs(sh,pp,workers=3)
        hits=[{'pair':pair,'volume':r.volume} for pair,r in zip(pp,rr) if r.volume>.05]
        report['insertion'].append({'part':'cap and internal ring '+side,'withdraw_mm':distance,'hits':hits})

# The side extension's headless tail and keyed spigot must pass a real bearing
# and the arm throat before their removable washer/screw is installed.
report['assembly_diameters']={'bearing_id':float(p.bearing_bore),'neck_od':2*bg.NECK_R,
                             'key_max_od':float(p.arm_spigot_af)*2/(3**.5),'arm_throat_id':2*bg.CLAMP_BORE}
if report['assembly_diameters']['key_max_od']>=float(p.bearing_bore) or 2*bg.NECK_R>=2*bg.CLAMP_BORE:
    raise RuntimeError('Bearing or arm trapped behind extension feature')

# Test screwdriver approaches in their actual assembly stages.
extra_tools=[]
main_tool=Part.makeCylinder(1.5,60,App.Vector(float(p.main_motor_front_x)+10,-float(p.main_motor_radius),8.1),App.Vector(0,0,1))
main_tool.rotate(App.Vector(),App.Vector(1,0,0),float(p.main_tilt))
extra_tools.append(('main grub before motor insertion',main_tool,['MainMotor']))
w=bg.ws_geom(bg.P(p))
extra_tools.append(('WS grub with shell open',Part.makeCylinder(1.5,60,App.Vector(0,w['gy1']+float(p.ws_hub_length)/2,-w['d']-6.1),App.Vector(0,0,-1)),['PendulumFrame','WSMotor']))
extra_tools.append(('fixed sun retainer with shell open',Part.makeCylinder(1.5,40,App.Vector(0,w['gy1']+3.1,0),App.Vector(0,1,0)),['PendulumFrame','WSMotor']))
for side,sign in (('R',1),('L',-1)):
    for y,z in bg.cap_mount_centers(bg.P(p)):
        extra_tools.append(('cap M2 '+side,Part.makeCylinder(.9,40,App.Vector(sign*(bg.holder_end(bg.P(p))+4.1),y,z),App.Vector(sign,0,0)),['PendulumFrame','GArmGear'+side,'GSideExt'+side]))
for name,tool,blockers in extra_tools:
    sh={'driver':tool,**{n:neutral[n] for n in blockers}}
    pp=[('driver',n) for n in blockers]
    rr=check_pairs(sh,pp,workers=3)
    report['driver_access'].append({'stage':name,'hits':[{'pair':pair,'volume':r.volume} for pair,r in zip(pp,rr) if r.volume>.05]})

report['hardware_shafts']={name:float(d.getObject(name).Height) for name in ('SideMotorRShaft','SideMotorLShaft','MainMotorShaft','WSMotorShaft')}
if any(abs(length-23.5)>1e-7 for length in report['hardware_shafts'].values()):
    raise RuntimeError('Stock NEMA17 shaft altered')
report['main_D_engagement_mm']=min(float(p.main_motor_front_x)+23.5,float(p.ring_x)-.4)-max(float(p.main_motor_front_x)+float(p.shaft_round_length),float(p.main_motor_front_x)+3)
if report['main_D_engagement_mm']<8:
    raise RuntimeError('Insufficient main pinion D-flat engagement')

report['retention']={}
report['ring_axial_capture']={'inboard':0.30,'outboard':0.35,'disc_thickness':1.8,'cap_recess':2.45,
                            'description':'V8 ring disc is captured in cap recess; axial total play0.65mm versus3.2mm tooth width'}
for side in ('R','L'):
    screw=neutral['GArmPinionScrew'+side]
    raw=d.getObject('SideMotor'+side+'ShaftD')
    shaft=raw.Shape.copy()
    shaft.Placement=d.getObject('SideMotor'+side).getGlobalPlacement().multiply(raw.Shape.Placement)
    report['retention'][side]={'screw_shaft_gap':screw.distToShape(shaft)[0],
                               'screw_shaft_overlap':screw.common(shaft).Volume,
                               'lid_motor_gap':neutral['GArmLid'+side].distToShape(neutral['SideMotor'+side])[0]}
    print('RETENTION',side,report['retention'][side],flush=True)

# Save with the real GUI, close completely, then reopen the artifact and record
# actual ViewProvider colors and visibility. No GUI XML patching is used.
# Explicitly classify each overlap; unclassified interference remains a failure.
allowed={frozenset(('BatteryCase','WSMotor')):(5.0,'0.05mm elastic preload at the cradle motor snap hooks'),
         frozenset(('GSideExtR','GArmR')):(2.0,'keyed taper preload'),
         frozenset(('GSideExtL','GArmL')):(2.0,'keyed taper preload'),
         frozenset(('GSideExtR','GArmRetainerR')):(22.0,'M3 thread engagement in arm retainer pilot'),
         frozenset(('GSideExtL','GArmRetainerL')):(22.0,'M3 thread engagement in arm retainer pilot'),
         frozenset(('GArmPinionR','GArmPinionScrewR')):(12.0,'M3 thread engagement in tapped pilot'),
         frozenset(('GArmPinionL','GArmPinionScrewL')):(12.0,'M3 thread engagement in tapped pilot')}
allowed[frozenset(('MainGear','GMainGrub'))]=(15.0,'M3 main-hub thread engagement')
allowed[frozenset(('WSGearPrint','GWSGrub'))]=(12.0,'M3 WS-hub thread engagement')
for side in ('R','L'):
    for index in (0,1):
        allowed[frozenset(('PendulumFrame','GCapScrew'+side+str(index)))]=(8.0,'M2 cap-post thread engagement')
allowed[frozenset(('PendulumFrame','GWSFixedRetainer'))]=(24.0,'M3 fixed-sun retaining screw thread engagement')
report['unresolved']=[]
printed={'PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL',
         'GCoinRetainerR','GCoinRetainerL','GArmR','GArmL','CapR','CapL','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL',
         'GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GOutputSpacerR','GOutputSpacerL'}
for name in printed:
    count=report['solids'][name]['solids']
    if count!=1:
        report['unresolved'].append({'disconnected_printed_part':name,'solids':count})
for hit in report['collisions']:
    limit,why=allowed.get(frozenset(hit['pair']),(0.05,'unintended interference'))
    hit['classification']=why
    hit['accepted']=hit['volume']<=limit
    if not hit['accepted']:
        report['unresolved'].append(hit)
for item in report['main_mesh']:
    if item['volume']>.05:report['unresolved'].append({'main_mesh':item})
for sample in report['ws_sweep']:
    if any(not hit.get('accepted',False) for hit in sample['hits']):report['unresolved'].append({'ws_sweep':sample})
for category in ('sweep','insertion','driver_access'):
    for sample in report[category]:
        if any(not hit.get('accepted',False) for hit in sample['hits']):
            report['unresolved'].append({'category':category,**sample})
for side,ret in report['retention'].items():
    if ret['screw_shaft_gap']>0.05 or ret['screw_shaft_overlap']>0.5 or not (0.15<=ret['lid_motor_gap']<=0.25):
        report['unresolved'].append({'retention':side,**ret})
report['ready']=not report['unresolved']
result_path = OUT / ('Ball_v8.FCStd' if report['ready'] else 'Ball_v8_candidate.FCStd')
reset_camera(d,PHYSICAL)
d.saveAs(str(result_path))
App.closeDocument(d.Name)
d = App.openDocument(str(result_path))
visible_helpers=[obj.Name for obj in d.Objects if hasattr(obj,'Shape') and obj.Name not in PHYSICAL and obj.TypeId!='App::Part' and obj.ViewObject.Visibility]
if visible_helpers:raise RuntimeError('Construction helpers visible after real reopen: '+str(visible_helpers))
reset_camera(d,PHYSICAL)
for n in sorted(PHYSICAL):
    obj = d.getObject(n)
    if obj:
        report['colors'][n] = {'rgb':list(obj.ViewObject.ShapeColor[:3]),
                              'visible':obj.ViewObject.Visibility,
                              'display':obj.ViewObject.DisplayMode,
                              'diffuse':list(obj.ViewObject.ShapeAppearance[0].DiffuseColor[:3])}
        if not obj.ViewObject.Visibility:
            raise RuntimeError('Fitted part hidden after reopen: '+n)
Gui.activeDocument().activeView().saveImage(str(OUT / 'v8_reopened.png'), 1600, 1200, 'White')
for n in ('ShellRightJ', 'ShellLeftJ'):
    d.getObject(n).ViewObject.Visibility = False
Gui.updateGui()
Gui.activeDocument().activeView().saveImage(str(OUT / 'v8_internal.png'), 1600, 1200, 'White')
for n in ('ShellRightJ', 'ShellLeftJ'):
    d.getObject(n).ViewObject.Visibility = True
report['artifact_sha256']=hashlib.sha256(result_path.read_bytes()).hexdigest()
report['presentation_helper_sha256']=hashlib.sha256((ROOT/'tools'/'v8_view.py').read_bytes()).hexdigest()
(OUT / 'v8_functional_report.json').write_text(json.dumps(report, indent=2))
print('SAVED', result_path, flush=True)
if not report['ready']:raise SystemExit(1)
