from build import *
import FreeCADGui as G,re,traceback

def fit(v):
 v.setCameraType('Orthographic');v.fitAll();G.updateGui();cam=v.getCamera();cam=re.sub(r'(?m)^(\s*nearDistance)\s+[^\n]+',r'\g<1> 0.1',cam);cam=re.sub(r'(?m)^(\s*farDistance)\s+[^\n]+',r'\g<1> 5000',cam);v.setCamera(cam);v.redraw();G.updateGui()
try:
 src=A.openDocument(str(SOURCE));looks={o.Name:(o.ViewObject.ShapeColor,o.ViewObject.Transparency,o.ViewObject.Visibility) for o in src.Objects if hasattr(o,'Shape') and hasattr(o.ViewObject,'ShapeColor')};A.closeDocument(src.Name)
 d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));d.saveAs(str(ROOT/'render-copy.FCStd'));m=d.Motion;k=json.loads((ROOT/'kinematics.json').read_text())
 for o in d.Objects:
  if o.TypeId=='App::Part':o.ViewObject.Visibility=True
  if o.Name in looks:
   co,tr,vis=looks[o.Name];o.ViewObject.ShapeColor=co;o.ViewObject.Transparency=tr;o.ViewObject.Visibility=vis
  if o.Name.startswith('Cord_'):
   o.ViewObject.Visibility=True;role=o.DriveRole
   o.ViewObject.ShapeColor=(.9,.64,.25) if role in ['coupler','printed','pulley'] else (.8,.18,.12) if role in ['cord','envelope'] else (.67,.69,.73)
   if role=='envelope':o.ViewObject.Transparency=45
 for side in ['R','L']:
  for n in ['GArm'+side,'GArmLink'+side,'Compact_fore_'+side]:d.getObject(n).ViewObject.ShapeColor=(.9,.64,.25) if side=='R' else (.2,.65,.76)
 for side in ['R','L']:
  for prefix in ['Compact_pin1_','Compact_pin2_','Compact_retainer1_','Compact_clip2_','Compact_clamp_']:d.getObject(prefix+side).ViewObject.ShapeColor=(.67,.69,.73)
 for n in ['ShellRightJ','ShellLeftJ']:d.getObject(n).ViewObject.Transparency=85
 try:
  from PySide6 import QtGui
 except ImportError:from PySide2 import QtGui
 surface=QtGui.QOffscreenSurface();surface.create();context=QtGui.QOpenGLContext();context.create();current=context.makeCurrent(surface)
 import ctypes
 gl=ctypes.CDLL('libGL.so.1');gl.glGetString.restype=ctypes.c_char_p
 renderer=(gl.glGetString(0x1F01) or b'unknown').decode();vendor=(gl.glGetString(0x1F00) or b'unknown').decode();context.doneCurrent()
 (ROOT/'renderer.json').write_text(json.dumps({'hardware':'AMD Ellesmere Radeon RX470/480/570/580 family; /dev/dri/card1, renderD128','display':'isolated Xvfb1600x1200','context_current':current,'renderer':renderer,'vendor':vendor,'scope':'actual CAD appearance only; software rendering does not establish GPU performance'},indent=2))
 v=G.activeDocument().activeView();v.viewAxonometric();fit(v);d.recompute();d.save();v.saveImage(str(ROOT/'overview.png'),1600,1200,'White')
 for lo in ['r','l']:
  m.setExpression('elbow_pitch_'+lo,None);setattr(m,'arm_angle_'+lo,60);setattr(m,'elbow_pitch_'+lo,50);setattr(m,'elbow_fold_'+lo,0)
 d.recompute();G.updateGui();v.viewAxonometric();fit(v);v.saveImage(str(ROOT/'inward_pose.png'),1600,1200,'White')
 for lo in ['r','l']:
  for p in ['arm_angle','elbow_pitch','elbow_fold']:setattr(m,p+'_'+lo,0)
 d.recompute();v.viewAxonometric();fit(v);d.save();(ROOT/'render.done').write_text('Isolated Xvfb, llvmpipe appearance only; saved neutral.')
except Exception:(ROOT/'render.error').write_text(traceback.format_exc())
os._exit(0)
