from build_spatial import *
import FreeCADGui as G,time,traceback,re

def frame(v):
 v.setCameraType('Orthographic');v.fitAll();G.updateGui()
 c=v.getCamera();c=re.sub(r'(?m)^(\s*nearDistance)\s+[^\n]+',r'\g<1> 0.1',c);c=re.sub(r'(?m)^(\s*farDistance)\s+[^\n]+',r'\g<1> 5000',c);v.setCamera(c);v.redraw();G.updateGui()
def main():
 src=A.openDocument(str(SOURCE));looks={o.Name:(o.ViewObject.ShapeColor,o.ViewObject.Transparency,o.ViewObject.Visibility) for o in src.Objects if hasattr(o,'Shape') and hasattr(o.ViewObject,'ShapeColor')};A.closeDocument(src.Name)
 d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows.FCStd'));m=d.getObject('Motion');names=json.loads((ROOT/'kinematics.json').read_text())['names']
 for o in d.Objects:
  if o.TypeId=='App::Part':o.ViewObject.Visibility=True
  if o.Name in looks:
   color,tr,vis=looks[o.Name];o.ViewObject.ShapeColor=color;o.ViewObject.Transparency=tr;o.ViewObject.Visibility=vis
 for side in names.values():
  for key,n in side.items():
   o=d.getObject(n);o.ViewObject.Visibility=True
   if n not in looks:o.ViewObject.ShapeColor=(.73,.75,.78)
 for n in ['ShellRightJ','ShellLeftJ']:d.getObject(n).ViewObject.Transparency=80
 # Save only neutral pose with source hardware/appearance.
 d.recompute();v=G.activeDocument().activeView();v.viewAxonometric();frame(v);d.save();v.saveImage(str(ROOT/'overview.png'),1600,1200,'White')
 for side in ['r','l']:setattr(m,'arm_angle_'+side,60);setattr(m,'elbow_pitch_'+side,50);setattr(m,'elbow_fold_'+side,0)
 d.recompute();G.updateGui();v.viewAxonometric();frame(v);v.saveImage(str(ROOT/'inward_pose.png'),1600,1200,'White')
 v.viewFront();frame(v);v.saveImage(str(ROOT/'front.png'),1600,1200,'White')
 v.viewTop();frame(v);v.saveImage(str(ROOT/'top.png'),1600,1200,'White')
 # Orthographic along +Z; top view demonstrates +/-X closure in front (+Y).
 for side in ['r','l']:setattr(m,'arm_angle_'+side,0);setattr(m,'elbow_pitch_'+side,0);setattr(m,'elbow_fold_'+side,0)
 d.recompute();v.viewAxonometric();frame(v);d.save();(ROOT/'render.done').write_text('Xvfb only. Demo shoulder60, elbow50, forearm0; saved neutral.')
try:main()
except Exception:(ROOT/'render.error').write_text(traceback.format_exc())
os._exit(0)
