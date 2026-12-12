"""Compare main module front/top entry with later axial pinion fitting."""
import os,sys,json
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
root=Path(__file__).resolve().parent;out=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'_v7_functional_candidate.FCStd'));p=bg.P(d.getObject('Params'))
rigid=d.getObject('PendulumFrame').Shape.cut(bg.rx(bg.main_latch_hooks(p),p.main_tilt))
shapes={'frame':rigid,'motor':d.getObject('MainMotor').Shape};pairs=[]
obstacles=['frame']+['SideMotor'+s for s in ('R','L')]+[stem+s for stem in ('GArmPinion','GArmGrub') for s in ('R','L')]
for n in obstacles[1:]:shapes[n]=d.getObject(n).Shape.copy()
direction=App.Rotation(App.Vector(1,0,0),p.main_tilt).multVec(App.Vector(0,-1,0))
for distance in (0.,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
 for stem in ('MainMotor','MainGear','GMainGrub'):
  key='module-'+stem+str(distance);shape=d.getObject(stem).Shape.copy();shape.translate(direction*distance);shapes[key]=shape
  for obstacle in obstacles:pairs.append((key,obstacle))
# Tighten side inputs while the main module and outputs/caps are still absent.
physical=set(json.loads((root/'_v7_source_report.json').read_text())['checks']['parts'])
removed={'MainMotor','MainGear','GMainGrub','ShellRightJ','ShellLeftJ','GArmLidR','GArmLidL','GArmGearR','GArmGearL','CapR','CapL','GArmGrubR','GArmGrubL'}
for n in physical-removed:shapes[n]=d.getObject(n).Shape.copy()
for side,sign in (('R',1),('L',-1)):
 g=bg.arm_gear_geom(p);key='tool'+side;shapes[key]=Part.makeCylinder(1.,30,App.Vector(sign*(g['xg0']-1.5),g['y'],g['z']+2.5-p.shaft_flat_depth+5.5),App.Vector(0,0,1))
 for obstacle in physical-removed:pairs.append((key,obstacle))
rs=check_pairs(shapes,pairs,workers=3)
r={'entry_from':list(direction),'insertion_toward_seat':list(-direction),'snap_lips_excluded':'Only the2 main motor snap lips; no other frame material removed. Plastic flex untested.','checks':[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,rs)]}
r['module_rigid_clear']=all(row['volume']<.05 for row in r['checks'] if row['a'].startswith('module'))
r['side_grub_tools_clear']=all(row['volume']<.05 for row in r['checks'] if row['a'].startswith('tool'))
r['ready']=r['module_rigid_clear'] and r['side_grub_tools_clear']
(out/'v7_main_entry.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
