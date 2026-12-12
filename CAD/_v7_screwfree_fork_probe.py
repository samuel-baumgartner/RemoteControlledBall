"""Small direct main/WS module insertion and open-fork retention proof."""
import os,sys,json,itertools
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part,MeshPart
import ballgen7_functional
import ballgen7_screwfree as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
from v7_view import reset_camera
d=App.openDocument(str(ROOT/'Ball_v7.FCStd'));v=d.getObject('Params');p=bg.P(v)
sh={n:d.getObject(n).Shape.copy() for n in ('PendulumFrame','MainMotor','WSMotor','GArmPlateR','GBoard_cnc','GBoard_steck','GBoard_stepdown','SideMotorR','SideMotorL','ShellRightJ','ShellLeftJ','Battery','GXT60')}
sh['MainFork']=bg.sf_main_fork(p)
sh['MainGear']=bg.rx(d.getObject('MainGearBody').Shape.copy().cut(bg.main_bore(p)),p.main_tilt)
sh['WSGearPrint']=d.getObject('WSGearTeeth').Shape.copy().fuse(bg.ws_hub(p)).cut(bg.ws_bore(p))
sh['WSFork']=bg.sf_ws_fork(p)
sh['Cradle']=bg.case_outer(p).cut(bg.case_cavity(p)).fuse(bg.case_snap(p))
sh['CradleRigid']=sh['Cradle'].cut(bg.case_snap(p))
sh['CradleWithoutFork']=bg._sf_arm_outer_base(p).cut(bg.case_cavity(p)).fuse(bg.case_snap(p))
sh['FrameWithFork']=sh['PendulumFrame'].fuse(sh['MainFork'])
sh['MainRigid']=sh['FrameWithFork'].cut(bg.rx(bg.main_latch_hooks(p),p.main_tilt))
r={'ready':False,'diagnostic_only':True,'parts':{},'checks':{},'limitations':['Only the named motor retaining hooks are excluded in insertion checks; material flex and durability require physical fit testing.']}
for n in ('MainFork','MainGear','WSGearPrint','WSFork','Cradle'):
 s=sh[n];s.exportBrep(str(OUT/(n+'.brep')));r['parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]}
pairs=[('MainFork','PendulumFrame'),('WSFork','CradleWithoutFork')]
values=check_pairs(sh,pairs,workers=2);r['checks']['roots']=[{'a':a,'b':b,'common':q.volume} for (a,b),q in zip(pairs,values)]
pairs=[]
for n in ('MainFork','MainGear','WSGearPrint','Cradle'):
 for ob in ('MainMotor','WSMotor','GArmPlateR','GBoard_cnc','GBoard_steck','GBoard_stepdown','SideMotorR','SideMotorL','ShellRightJ','ShellLeftJ','Battery','GXT60'):
  if n=='MainGear' and ob=='MainMotor':pass
  pairs.append((n,ob))
pairs += [('MainFork','MainGear'),('Cradle','WSGearPrint')]
values=check_pairs(sh,pairs,workers=4);r['checks']['static']=[{'a':a,'b':b,'common':q.volume,'bounds':q.bounds} for (a,b),q in zip(pairs,values)]
# Modules enter with their pinions already slid over the stock shafts.
pairs=[]
md=App.Rotation(App.Vector(1,0,0),p.main_tilt).multVec(App.Vector(0,-1,0))
for group,parts,direction,rigid in [('main',('MainMotor','MainGear'),md,'MainRigid'),('ws',('WSMotor','WSGearPrint'),App.Vector(0,0,-1),'CradleRigid')]:
 for distance in (0.,.5,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
  key=group+'-entry'+str(distance);s=Part.makeCompound([sh[n] for n in parts]);s.translate(direction*distance);sh[key]=s;pairs.append((key,rigid))
values=check_pairs(sh,pairs,workers=4);r['checks']['insertion']=[{'a':a,'b':b,'common':q.volume,'bounds':q.bounds} for (a,b),q in zip(pairs,values)]
r['main_outward_direction']=list(md);r['ws_outward_direction']=[0,0,-1]
# Axial slip both ways must hit the fixed forks; seated pinions remain clear.
pairs=[]
mainaxis=App.Rotation(App.Vector(1,0,0),p.main_tilt).multVec(App.Vector(1,0,0))
for tag,pinion,fork,axis in [('main','MainGear','MainFork',mainaxis),('ws','WSGearPrint','WSFork',App.Vector(0,1,0))]:
 for distance in (-2.,-1.,-.5,0.,.5,1.,2.):
  key=tag+'-slip'+str(distance);s=sh[pinion].copy();s.translate(axis*distance);sh[key]=s;pairs.append((key,fork))
values=check_pairs(sh,pairs,workers=4);r['checks']['axial_capture']=[{'a':a,'b':b,'common':q.volume} for (a,b),q in zip(pairs,values)]
(OUT/'v7_screwfree_fork_probe.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
scene=App.newDocument('V7_screwfree_forks');vis=('MainFork','MainGear','MainMotor','WSGearPrint','WSMotor','Cradle')
for n in vis:
 o=scene.addObject('Part::Feature',n);o.Shape=sh[n];o.ViewObject.ShapeColor=(1.,.6,.05) if 'Fork' in n else ((.8,.15,.15) if 'Gear' in n else (.2,.55,.85));o.ViewObject.DisplayMode='Flat Lines'
scene.recompute();App.setActiveDocument(scene.Name);reset_camera(scene,vis);Gui.activeDocument().activeView().saveImage(str(OUT/'v7_screwfree_forks.png'),1600,1200,'White');scene.saveAs(str(OUT/'V7_screwfree_forks_diagnostic.FCStd'))
