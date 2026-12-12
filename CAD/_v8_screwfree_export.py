"""Export exact checkpoint parts in explicit bed orientations for layer checks."""
import os,json,hashlib
from pathlib import Path
import FreeCAD as App,MeshPart
import ballgen8_functional,ballgen8_screwfree
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);(O/'print_checks').mkdir(exist_ok=True)
src=Path(os.environ.get('V8_EXPORT_INPUT',str(R/'screwfree_v8/stepdown_revised_candidate/Ball_v8.FCStd')));src=src if src.is_absolute()else R.parent/src;meta=json.loads(src.with_name('screwfree_checkpoint_report.json').read_text());assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['candidate_sha256'];assert hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest()==meta['generator_sha256']
d=App.openDocument(str(src));rows=[]
def export(name,up,notes):
 sh=d.getObject(name).Shape.copy();assert sh.isValid()and len(sh.Solids)==1,name
 m=MeshPart.meshFromShape(Shape=sh,LinearDeflection=.025,AngularDeflection=.12,Relative=False);m.transform(App.Placement(App.Vector(),App.Rotation(App.Vector(*up),App.Vector(0,0,1))).toMatrix());b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin);path=O/'print_checks'/(name+'.stl');m.write(str(path));rows.append({'part':name,'file':'print_checks/'+name+'.stl','orientation_up':up,'supportnotes':notes,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'valid':True,'solids':1})
export('PendulumFrame',(1,0,0),'External supports under fork undersides, horizontal peg shoulders and mirrored exposed post necks; accessible through open mouths/from outside. No closed support-trapping slots. Inspect board rails before assembly.')
export('BatteryCase',(0,-1,0),'External supports under projecting front plate/fork and coin bridges. Remove through open motor mouth/fork aperture before assembly; no blind hole needs support.')
export('GMainPinionFork',(1,0,0),'Flat sliding key: complete outline starts on bed; exposed17mm snap leaf, no support or blind latch pocket.')
for side in('A','B'):export('GSwitchKeeper'+side,(0,-1,0),'Front plate on bed; exposed long leaf grows from plate. Tiny external barb needs removable local support; no support inside a closed cavity.')
export('GXT60Gate',(0,0,1),'Bottom C face on bed. Two exposed upper hooks need local external support, removed before installation. Release jaws then slide+worldX10mm and lower40mm before unplugging.')
export('MainGear',(-1,0,0),'Gear face down, hub up: waist return ramp grows from existing core. Tiny openD-transition span0.27mm, less than0.4mm bead.')
export('WSGearPrint',(0,1,0),'Tooth face down, hub up: waist upper ramp anchored to core. Tiny openD-transition span0.27mm, less than0.4mm bead.')
export('GArmPlateR',(0,1,0),'Back face down: anchored internal taper ends in open through passage; no support.')
export('GWSRetainerClip',(0,1,0),'Flat openC profile: no support.')
export('GWSMotorKeeper',(0,1,0),'Broad flatYface down: every leaf/root starts on bed; no support.')
for side,sign in [('R',1),('L',-1)]:
 export('GArm'+side,(-sign,0,0),'Outer flat arm face down; keyed hub and ribs grow from the plate. Inspect keyed socket; no support trapped behind retaining head.')
 export('GArmLid'+side,(0,0,-1),'Outer flange face down, skirt/12mm leaves/motor feet up; feet and locator tabs grow from flange. Exposed support under leaf spans is removable from outside through open edge before assembly.')
 export('GPoleAdapter'+side,(sign,0,0),'Broad flange face down; through bearing bore is open. Reuses exact fittedV2 interface.')
 export('GOutputSpacer'+side,(sign,0,0),'Flat annular end on bed, through bore open; no support.')
 export('GSideExt'+side,(sign,0,0),'Inboard face down, tail up; anchored waist ramp and bore roof. Tiny openD-profile span0.27mm needs no trapped support.')
 export('GArmPinion'+side,(sign,0,0),'Hub face down, teeth up; waist return grows from core, no support.')
 export('GArmRetainer'+side,(sign,0,0),'Flat openC profile: no support.')
 export('Cap'+side,(sign,0,0),'Inboard face down. Support exposed ears where above lowest central rim; remove from outer edges before assembly.')
 export('GCoinRetainer'+side,(0,1,0),'Disk down, fingers up; barb grows45degrees from existing finger wall, no support.')
 export('GArmGear'+side,(-sign,0,0),'Shaft tip down with brim; external tree supports under OUTSIDE of broad joining disc, removable from outside rather than gear cup. Inspect short tooth-to-skirt transition before printing.')
 for i in (0,1):export('GCapKey'+side+str(i),(sign,0,0),'Flat openC profile: no support.')
for name in ('R','L','Main'):
 for i in (0,1):export('GWinderKeeper'+name+str(i),(0,0,1),'Flat openC flange: no support. Mouth points into empty winding-loop interior. For service rotate mouth+X, spreadtips0.3mm, shift-X0.4mm and lift over elliptical head.')
report={'input_sha256':meta['candidate_sha256'],'generator_sha256':meta['generator_sha256'],'parts':rows};(O/'print_checks.json').write_text(json.dumps(report,indent=2));print('EXPORTED',len(rows),'parts',flush=True)
