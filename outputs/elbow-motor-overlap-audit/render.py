import FreeCAD as A, FreeCADGui as G, Part, os, json, traceback, ctypes
from pathlib import Path
O=Path(__file__).resolve().parent
try:
 d=A.newDocument('DiagnosticOnly_NoMaster')
 def add(n,file,color,tr):
  s=Part.Shape();s.importBrep(str(O/file));o=d.addObject('PartDesign::Feature',n);o.Shape=s;o.ViewObject.ShapeColor=color;o.ViewObject.LineColor=color;o.ViewObject.Transparency=tr;return o
 hand=add('HandMotor_Orange','connected-hand-motor.brep',(1.,.55,.12),75)
 gear=add('RequiredMainGear_Blue','connected-MainGear.brep',(.12,.4,1.),60)
 main=add('SeparateMainMotor_Gray','connected-MainMotor.brep',(.6,.6,.6),85)
 hit=add('RealCommon_Red','connected-intersection.brep',(1.,0.,0.),0)
 d.recompute();G.updateGui()
 from PySide import QtGui
 surface=QtGui.QOffscreenSurface();surface.create();context=QtGui.QOpenGLContext();context.create();current=context.makeCurrent(surface)
 gl=ctypes.CDLL('libGL.so.1');gl.glGetString.restype=ctypes.c_char_p
 (O/'renderer.json').write_text(json.dumps(dict(display='isolated Xvfb 1600x1200',context_current=current,renderer=(gl.glGetString(0x1F01) or b'unknown').decode(),vendor=(gl.glGetString(0x1F00) or b'unknown').decode(),scope='Actual CAD evidence only; no GPU performance claim'),indent=2));context.doneCurrent()
 v=G.activeDocument().activeView();v.setCameraType('Orthographic');v.viewAxonometric();v.fitAll();G.updateGui();v.saveImage(str(O/'interference-overview.png'),1600,1200,'White')
 # Actual planar cutaway of copies at x=45: remove right-hand axial half of motor;
 # gear/intersection remain complete so penetration under exposed casing is visible.
 hand.Shape=hand.Shape.cut(Part.makeBox(100,200,200,A.Vector(45,-100,-100)))
 hand.ViewObject.Transparency=0;gear.ViewObject.Transparency=65;main.ViewObject.Visibility=False
 d.recompute();v.viewAxonometric();v.fitAll();G.updateGui();v.saveImage(str(O/'interference-cutaway-x45.png'),1600,1200,'White')
 s=Part.Shape();s.importBrep(str(O/'connected-hand-motor.brep'));hand.Shape=s;hand.ViewObject.Transparency=75;main.ViewObject.Visibility=True;d.recompute();v.viewAxonometric();v.fitAll();v.redraw();G.updateGui();v.saveImage(str(O/'interference-overview.png'),1600,1200,'White')
 (O/'render.done').write_text('Copies only; no document saved. Cutaway hand housing removes x>=45mm. Red complete intersection and blue MainGear uncut.')
except Exception:(O/'render.error').write_text(traceback.format_exc())
os._exit(0)
