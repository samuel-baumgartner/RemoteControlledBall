import json,os,sys,time
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import ballgen8_functional as bg
r=Path(__file__).parent
sys.path.insert(0,str(r/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));m=d.Motion
physical={'PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','GStriker','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GArmRetainerR','GArmRetainerL','GOutputSpacerR','GOutputSpacerL','GArmPinionScrewR','GArmPinionScrewL','GMainGrub','GWSGrub','GWSFixedRetainer','GCapScrewR0','GCapScrewR1','GCapScrewL0','GCapScrewL1','SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins','GCoinRetainerR','GCoinRetainerL'}
for n in ['Pendulum','ShellAssembly']:d.getObject(n).ViewObject.Visibility=True
for o in d.Objects:
 if hasattr(o,'ViewObject') and o.Name not in ['Pendulum','ShellAssembly']:o.ViewObject.Visibility=o.Name in physical
view=Gui.activeDocument().activeView();view.setCameraType('Orthographic');view.viewAxonometric();Gui.updateGui();view.fitAll();Gui.updateGui();view.fitAll();view.saveImage(str(Path(os.environ['REMOTE_OUTPUT_DIR'],'visibility_ortho.png')),1600,1200,'White')
print('VISIBLE',[o.Name for o in d.Objects if getattr(o,'Visibility',False)],flush=True)
def world(o):
 sh=o.Shape.copy();sh.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(sh.Placement);return sh
def shaft(motor,raw):
 sh=d.getObject(raw).Shape.copy();sh.Placement=d.getObject(motor).getGlobalPlacement().multiply(sh.Placement);return sh
rows=[]
for angle in [-82,-30,-12,0,12,30,82]:
 m.swing=angle;start=time.monotonic();d.recompute();elapsed=time.monotonic()-start
 sh={'gear':world(d.WSGearPrint),'motor':world(d.WSMotor),'shaft':shaft('WSMotor','WSMotorShaftD'),'grub':world(d.GWSGrub)}
 rr=check_pairs(sh,[('gear','motor'),('grub','shaft')],workers=2)
 row={'swing':angle,'seconds':elapsed,'gear_motor_overlap':rr[0].volume,'grub_shaft_gap':sh['grub'].distToShape(sh['shaft'])[0],'grub_shaft_overlap':rr[1].volume};rows.append(row);print('WS_MATCH',json.dumps(row),flush=True)
m.swing=0;d.recompute()
for angle in [0,1,2,3,7.5]:
 m.shell_angle=angle;d.recompute()
 sh={'gear':world(d.MainGear),'motor':world(d.MainMotor),'shaft':shaft('MainMotor','MainMotorShaftD'),'grub':world(d.GMainGrub)}
 rr=check_pairs(sh,[('gear','motor'),('grub','shaft')],workers=2)
 row={'shell':angle,'gear_motor_overlap':rr[0].volume,'grub_shaft_gap':sh['grub'].distToShape(sh['shaft'])[0],'grub_shaft_overlap':rr[1].volume};rows.append(row);print('MAIN_MATCH',json.dumps(row),flush=True)
m.shell_angle=0;d.recompute()
for side,sign in [('R',1),('L',-1)]:
 for angle in [1,7.5,15,30]:
  setattr(m,'arm_angle_'+side.lower(),sign*angle);start=time.monotonic();d.recompute();elapsed=time.monotonic()-start
  sh={'gear':world(d.getObject('GArmPinion'+side)),'motor':world(d.getObject('SideMotor'+side)),'shaft':shaft('SideMotor'+side,'SideMotor'+side+'ShaftD'),'grub':world(d.getObject('GArmPinionScrew'+side))}
  rr=check_pairs(sh,[('gear','motor'),('grub','shaft')],workers=2)
  row={'side':side,'arm_angle':sign*angle,'seconds':elapsed,'gear_motor_overlap':rr[0].volume,'grub_shaft_gap':sh['grub'].distToShape(sh['shaft'])[0],'grub_shaft_overlap':rr[1].volume};rows.append(row);print('SIDE_MATCH',json.dumps(row),flush=True)
 setattr(m,'arm_angle_'+side.lower(),0);d.recompute()
Path(os.environ['REMOTE_OUTPUT_DIR'],'shaft_match.json').write_text(json.dumps(rows,indent=2))
