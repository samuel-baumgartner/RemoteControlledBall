"""Direct feature fits/printing witnesses before any full V7 screwfree rebuild."""
import os,sys,json,math,itertools
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part,MeshPart
import ballgen7_functional as old
import ballgen7_screwfree as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
from v7_view import reset_camera
(OUT/'print_checks').mkdir(exist_ok=True)
d=App.openDocument(str(ROOT/'Ball_v7.FCStd'));v=d.getObject('Params');old_gap=v.arm_gear_gap.Value;v.arm_gear_gap=old_gap+1.;p=bg.P(v)
shapes={n:d.getObject(n).Shape.copy() for n in ('PendulumFrame','ShellRightJ','ShellLeftJ','MainGear','MainMotor','SideMotorR','SideMotorL','GBoard_cnc','GBoard_steck','GBoard_stepdown','PoleBearingR','PoleBearingL','GArmR','GArmL','GArmSpacerR','GArmSpacerL')}
fixed=list(shapes);new=[];manifest=[]
for side,sign in (('R',1),('L',-1)):
 for stem,fn in [('GArmPinion',bg.arm_pinion),('GArmGear',bg.arm_gear),('GArmLid',bg.arm_lid),('GSideExt',bg.side_ext),('GArmKeeper',bg.arm_retainer)]:
  name=stem+side;shapes[name]=fn(p,sign);new.append(name)
 pieces=[o.Shape for o in d.getObject('CapBody'+side).Shapes if o.Name!='GCapLugs'+side]
 shapes['Cap'+side]=bg.fuse(pieces+[bg.cap_clip(p,sign)]).cut(d.getObject('CapHoles'+side).Shape);new.append('Cap'+side)
shapes['new_cap_mounts']=bg.cap_frame_mounts(p);shapes['new_winders']=bg.cable_winders(p)
oldp=old.P(v)
old_winders=old.cable_winders(oldp)
shapes['frame_minus_old_winders']=shapes['PendulumFrame'].cut(old_winders)
shapes['PendulumFrame']=shapes['frame_minus_old_winders'].cut(old.cap_frame_mounts(oldp)).fuse(shapes['new_cap_mounts']).fuse(shapes['new_winders']).cut(bg.side_fork_entry_clearance(p))
for side,sign in (('R',1),('L',-1)):shapes['new_winder'+side]=bg.top_winder(p,sign)
shapes['new_winderMain']=shapes['new_winders'].cut(shapes['new_winderR']).cut(shapes['new_winderL'])
for name in ('R','L','Main'):
 key='GWinderKeeper'+name;shapes[key]=bg.winder_keeper(p,name);new.append(key)
r={'ready':False,'diagnostic_only':True,'sequence_note':'Side motors, pinions and lids install before main motor+pinion module.', 'arm_gear_gap_old':old_gap,'arm_gear_gap_new':v.arm_gear_gap.Value,'parts':{},'hits':[]}
for name in new+['new_cap_mounts','new_winders']:
 s=shapes[name];s.exportBrep(str(OUT/(name+'.brep')));r['parts'][name]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]}
pairs=[]
for name in new:
 for obstacle in fixed:
  if name.startswith('GArmKeeper') and obstacle in ('GArmR','GArmL'):continue
  pairs.append((name,obstacle))
for side in ('R','L'):
 for a,b in itertools.combinations([n+side for n in ('GArmPinion','GArmGear','GArmLid','GSideExt','GArmKeeper','Cap')],2):pairs.append((a,b))
for key in ('new_winders','new_cap_mounts'):
 for obstacle in fixed:
  if obstacle=='PendulumFrame':continue
  pairs.append((key,obstacle))
values=check_pairs(shapes,pairs,workers=4);r['static_pairs']=len(pairs);r['hits']=[{'a':a,'b':b,'volume':q.volume,'bounds':q.bounds} for (a,b),q in zip(pairs,values) if q.volume>.05]
# New winder roots and top-entry corridors, keeper removed for cable loading.
rootpairs=[('new_winder'+n,'frame_minus_old_winders') for n in ('R','L','Main')];rootvalues=check_pairs(shapes,rootpairs,workers=2);r['new_winder_root_common']={a:q.volume for (a,b),q in zip(rootpairs,rootvalues)}
corridors=[];cp=[]
shapes['new_winder_frame']=shapes['PendulumFrame']
for name,g in bg.winder_records(p).items():
 x=g['x'];ya,yb=g['ys'];wire=g['wire'];radius=p.winder_radius+wire/2+.5;z=g['z1']-4.5
 points=[(x-radius,ya),(x+radius,ya),(x-radius,yb),(x+radius,yb),(x-radius,(ya+yb)/2),(x+radius,(ya+yb)/2),(x,ya-radius),(x,yb+radius)]
 for i,(xx,yy) in enumerate(points):
  key='entry'+name+str(i);shapes[key]=Part.makeCylinder(wire/2+.3,80.,App.Vector(xx,yy,z),App.Vector(0,0,1));corridors.append({'name':key,'wire_diameter':wire,'corridor_diameter':wire+.6,'point':[xx,yy,z]})
  for obstacle in ('new_winder_frame','MainMotor','MainGear','GBoard_cnc','GBoard_steck','GBoard_stepdown'):cp.append((key,obstacle))
values=check_pairs(shapes,cp,workers=4);r['wire_top_entry']=corridors;r['wire_top_entry_hits']=[{'a':a,'b':b,'volume':q.volume,'bounds':q.bounds} for (a,b),q in zip(cp,values) if q.volume>.05]
# Demonstrate fork/lid insertion and positive axial capture, without flexing steel.
mp=[]
for side,sign in (('R',1),('L',-1)):
 for lift in (0.,2.,5.,10.,20.,35.):
  key='lid-entry'+side+str(lift);s=shapes['GArmLid'+side].copy();s.translate(App.Vector(0,0,lift));shapes[key]=s
  for obstacle in ('GArmPinion'+side,'GArmGear'+side,'SideMotor'+side,'PendulumFrame'):mp.append((key,obstacle))
values=check_pairs(shapes,mp,workers=4);r['lid_entry_hits']=[{'a':a,'b':b,'volume':q.volume,'bounds':q.bounds} for (a,b),q in zip(mp,values) if q.volume>.05]
cap_pairs=[]
for side,sign in (('R',1),('L',-1)):
 for dx in (-1.,.5,1.,2.):
  key='pinion-withdraw'+side+str(dx);s=shapes['GArmPinion'+side].copy();s.translate(App.Vector(sign*dx,0,0));shapes[key]=s;cap_pairs.append((key,'GArmLid'+side))
values=check_pairs(shapes,cap_pairs,workers=4);r['side_pinion_axial_capture']=[{'a':a,'volume':q.volume} for (a,b),q in zip(cap_pairs,values)]
r['left_lid_35_fragments']=[{'volume':s.Volume,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]} for s in shapes['lid-entryL35.0'].common(shapes['PendulumFrame']).Solids]
# Export actual bed-oriented individual parts, never a compound pair print target.
for name in new:
 s=shapes[name].copy();orientation='Z-up flat';notes=''
 if name.startswith('GArmPinion'):rot=App.Rotation(App.Vector(0,1,0),90);orientation='gear outer face down, -X up';notes='45degree inboard collar grows from existing waist core.'
 elif name.startswith('GArmGear'):rot=App.Rotation(App.Vector(0,1,0),-90);orientation='inboard gear face down,+X up'
 elif name.startswith('GSideExt'):rot=App.Rotation(App.Vector(0,1,0),90);orientation='headless tail down,-X up';notes='External bearing shoulder needs exposed removable supports; vertical blind D socket opens upwards.'
 elif name.startswith('GArmKeeper'):rot=App.Rotation(App.Vector(0,1,0),-90);orientation='flat keeper,+X up'
 elif name.startswith('Cap'):rot=App.Rotation(App.Vector(0,1,0),90);orientation='outer latch roots down,-X up';notes='Supports beneath broad external cap face; all faces and external latch notches accessible before assembly.'
 elif name.startswith('GArmLid'):rot=App.Rotation(App.Vector(1,0,0),180);orientation='outer flange down,-Z up';notes='Open fork roof may need supports removable through full9.6mm mouth; brace anchored to lid.'
 else:rot=App.Rotation()
 if name.endswith('L') and name.startswith(('GArmPinion','GArmGear','GSideExt','GArmKeeper','Cap')):rot=rot.multiply(App.Rotation(App.Vector(0,1,0),180))
 s.Placement=App.Placement(App.Vector(),rot).multiply(s.Placement);s.translate(App.Vector(0,0,-s.BoundBox.ZMin))
 path=OUT/'print_checks'/(name+'.stl');MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False).write(str(path));manifest.append({'name':name,'file':path.name,'orientation':orientation,'support_notes':notes,'bed_z':s.BoundBox.ZMin})
(OUT/'print_checks/manifest.json').write_text(json.dumps(manifest,indent=2));(OUT/'v7_screwfree_feature_probe.json').write_text(json.dumps(r,indent=2))
# Isolated, colored diagnostic scene. No baseline document is saved.
scene=App.newDocument('V7_screwfree_feature_probe')
visible=['SideMotorR','MainGear','GArmGearR','GArmPinionR','GArmLidR','CapR','GSideExtR','GArmKeeperR']
for name in visible:
 o=scene.addObject('Part::Feature',name);o.Shape=shapes[name];o.ViewObject.ShapeColor=(1.,.75,.05) if 'Keeper' in name else ((.85,.1,.15) if 'Pinion' in name or 'Gear' in name else (.3,.55,.9));o.ViewObject.DisplayMode='Flat Lines'
scene.recompute();reset_camera(scene,visible);Gui.activeDocument().activeView().saveImage(str(OUT/'v7_screwfree_features.png'),1600,1200,'White');scene.saveAs(str(OUT/'V7_screwfree_features_diagnostic.FCStd'));print(json.dumps(r),flush=True)
