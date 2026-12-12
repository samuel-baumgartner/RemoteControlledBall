"""Isolated rendered inspection of the actual integral cradle and top release."""
import os,sys,time
from pathlib import Path
import FreeCAD as A,FreeCADGui as G
import ballgen8_integral
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from v8_view import reset_camera
def settle_gui(seconds):
 end=time.monotonic()+seconds
 while time.monotonic()<end:G.updateGui();time.sleep(.05)
d=A.openDocument(str(R/'revision_integral_v8/candidate/Ball_v8.FCStd'))
names={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL'}
for obj in d.Objects:
 if obj.ViewObject and obj.TypeId!='App::Part':obj.ViewObject.Visibility=obj.Name in names
reset_camera(d,names);G.activeDocument().activeView().saveImage(str(O/'WS_integral_axon.png'),1600,1200,'White')
G.activeDocument().activeView().viewRear();G.activeDocument().activeView().fitAll();settle_gui(1.);G.activeDocument().activeView().saveImage(str(O/'WS_integral_rear.png'),1600,1200,'White')
A.closeDocument(d.Name)
