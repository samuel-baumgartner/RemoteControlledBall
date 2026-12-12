"""Bed-oriented part prototypes; final document exports are still required."""
import os,json,hashlib
from pathlib import Path
import FreeCAD as App,Part,MeshPart
import ballgen8_functional
import ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);(O/'print_checks').mkdir(exist_ok=True)
s=App.openDocument(str(R/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));s.Params.ws_side_bottom=-49.5;s.Params.ws_hub_length=4.2;p=bg.P(s.Params)
cap=bg.sf_safe_union([s.CapDiscCutR.Shape,s.CapFlareR.Shape,s.AxleR.Shape,bg.cap_tabs(p,1)]).cut(bg.sf_safe_union([s.CapRecessR.Shape,s.CapBoreR.Shape,s.GExtPocketR.Shape,bg.cap_clearance(p,1)]))
main=s.MainGear.Base.Shape.cut(bg.main_bore(p))
ws=s.WSGearTeeth.Shape.fuse(bg.ws_hub(p)).cut(bg.ws_bore(p))
parts=[('GSideExtR',bg.side_ext(p,1),(1,0,0),'inboard end on bed, tail up; anchored waist ramp and tapered blind bore roof'),
 ('GArmRetainerR',bg.arm_retainer(p,1),(1,0,0),'flat openC profile, no support'),
 ('GArmPlateR',bg.fixed_gear(p),(0,1,0),'back face down, boss up; anchored internal bore taper ends in through passage'),
 ('GWSRetainerClip',bg.sf_ws_retainer(p),(0,1,0),'flat openC profile, no support'),
 ('GWSMotorKeeper',bg.sf_ws_motor_keeper(p),(0,1,0),'broadYface down; all profile starts on bed'),
 ('GCapKeyR0',bg.sf_cap_key(p,1,0),(1,0,0),'flat openC profile, no support'),
 ('GArmPinionR',bg.arm_pinion(p,1),(1,0,0),'hub face down, teeth up; waist upperlip grows45degrees from existing core'),
 ('MainGear',main,(-1,0,0),'gear face down, hub up; waist return ramp anchored to core'),
 ('WSGearPrint',ws,(0,1,0),'tooth face down, hub up; waist upperlip anchored45degree ramp'),
 ('CapR',cap,(1,0,0),'inboard face down; support only exposed ears initial2.4mm offset, fully accessible from outer edges'),
 ('GCoinRetainerR',bg.coin_retainer(p,1),(0,1,0),'cover disk down, finger ends up; exposed0.4mm snapridge, no trapped cavity')]
r={'stage':'prototype_not_final_document','generator_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'parts':[]}
for name,sh,up,notes in parts:
 assert sh.isValid()and len(sh.Solids)==1,(name,sh.isValid(),len(sh.Solids))
 m=MeshPart.meshFromShape(Shape=sh,LinearDeflection=.025,AngularDeflection=.12,Relative=False)
 m.transform(App.Placement(App.Vector(),App.Rotation(App.Vector(*up),App.Vector(0,0,1))).toMatrix());bb=m.BoundBox;m.translate(-bb.XMin,-bb.YMin,-bb.ZMin)
 path=O/'print_checks'/(name+'.stl');m.write(str(path));r['parts'].append({'part':name,'file':'print_checks/'+name+'.stl','orientation_up':up,'supportnotes':notes,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'valid':True,'solids':1,'volume':sh.Volume})
(O/'print_checks.json').write_text(json.dumps(r,indent=2));print('PRINT_PARTS',len(r['parts']),flush=True)
