"""Presentation and extra contact proof on an exact already-built V7 artifact.

Input CAD/_v7_functional_candidate.FCStd is a fetched private output, not the
user's source document. No feature is touched and no geometry parameter changes.
"""
import hashlib,json,os,sys
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
import ballgen7_functional as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
r={'source_job':'20261031T194954-da4bcd3d65e3','generator_sha256':hashlib.sha256(Path(bg.__file__).read_bytes()).hexdigest(),'checks':{},'ready':False}
d=App.openDocument(str(ROOT/'_v7_functional_candidate.FCStd'));m=d.getObject('Motion')
source_report=json.loads((ROOT/'_v7_source_report.json').read_text())
physical=set(source_report['checks']['parts'])
def save_report(): (OUT/'v7_finalize_report.json').write_text(json.dumps(r,indent=2))
def global_shape(obj):
 s=obj.Shape.copy();s.Placement=obj.getGlobalPlacement();return s
# Show parent containers before explicit child visibility, so the parent view
# provider cannot reveal old construction inputs after they have been hidden.
for name in ('Pendulum','ShellAssembly'):d.getObject(name).ViewObject.Visibility=True
for obj in d.Objects:
 if obj.ViewObject:
  obj.ViewObject.Visibility=obj.Name in physical or obj.Name in ('Pendulum','ShellAssembly')
  if hasattr(obj.ViewObject,'OverrideMaterial'):obj.ViewObject.OverrideMaterial=False
view=Gui.activeDocument().activeView();view.setCameraType('Orthographic');view.viewAxonometric();view.fitAll();Gui.updateGui()
before={n:tuple(d.getObject(n).ViewObject.ShapeAppearance[0].DiffuseColor) for n in physical}
output=OUT/'Ball_v7.FCStd';d.saveAs(str(output));App.closeDocument(d.Name);d=App.openDocument(str(output));m=d.getObject('Motion')
after={n:tuple(d.getObject(n).ViewObject.ShapeAppearance[0].DiffuseColor) for n in physical}
r['checks']['color_roundtrip']=before==after
r['checks']['visible_construction_shapes']=[o.Name for o in d.Objects if hasattr(o,'Shape') and o.ViewObject.Visibility and o.Name not in physical and o.TypeId!='App::Part']
r['checks']['missing_visible_physical']=[n for n in physical if not d.getObject(n).ViewObject.Visibility]
view=Gui.activeDocument().activeView();view.setCameraType('Orthographic');view.viewAxonometric();view.fitAll();Gui.updateGui();view.saveImage(str(OUT/'v7_assembly.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();view.saveImage(str(OUT/'v7_interior.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
# Actual main metal contact at fractional ring phases; one terminal transform.
shapes={};pairs=[];gaps={}
for shell,carrier in ((1.,0.),(2.,0.),(3.,0.),(4.,2.),(1.,2.)):
 m.shell_angle=shell;m.chassis_angle=carrier;d.recompute();tag='main%s-%s'%(shell,carrier)
 motor=d.getObject('MainMotor');shaft=d.getObject('MainMotorShaftD')
 steel=shaft.Shape.copy();steel.Placement=motor.getGlobalPlacement().multiply(shaft.Placement)
 grub=global_shape(d.getObject('GMainGrub'));shapes[tag+'steel']=steel;shapes[tag+'grub']=grub
 pair=(tag+'steel',tag+'grub');pairs.append(pair);gaps[pair]=steel.distToShape(grub)[0]
rs=check_pairs(shapes,pairs,workers=3)
r['checks']['main_fractional_steel_contacts']=[{'pose':a,'gap':gaps[(a,b)],'volume':v.volume} for (a,b),v in zip(pairs,rs)]
m.shell_angle=0.;m.chassis_angle=0.;d.recompute()
# Positive withdrawal restraint for every reusable coin cover.
shapes={'cradle':d.getObject('BatteryCase').Shape.copy()};pairs=[]
for i in range(6):
 for distance in (.3,.5,1.):
  key='cover%d-withdraw%g'%(i,distance);s=d.getObject('GCoinRetainer'+str(i)).Shape.copy();s.translate(App.Vector(0,-distance,0));shapes[key]=s;pairs.append((key,'cradle'))
rs=check_pairs(shapes,pairs,workers=3)
r['checks']['coin_cover_withdrawal_capture']=[{'pose':a,'blocked_volume':v.volume} for (a,b),v in zip(pairs,rs)]
r['checks']['invalid_objects']=[o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
r['ready']=(r['checks']['color_roundtrip'] and not r['checks']['visible_construction_shapes'] and not r['checks']['missing_visible_physical'] and not r['checks']['invalid_objects'] and all(x['gap']<.05 and x['volume']<.01 for x in r['checks']['main_fractional_steel_contacts']) and all(x['blocked_volume']>.05 for x in r['checks']['coin_cover_withdrawal_capture']))
d.saveAs(str(output));save_report();print(json.dumps(r),flush=True)
