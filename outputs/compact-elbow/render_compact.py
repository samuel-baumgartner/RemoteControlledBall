import os,sys,json,time,traceback,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from build_compact_elbow import *
import FreeCADGui as G

def frame(view):
 view.setCameraType('Orthographic'); view.fitAll();G.updateGui()
 cam=view.getCamera();cam=re.sub(r'(?m)^(\s*nearDistance)\s+[^\n]+',r'\g<1> 0.1',cam);cam=re.sub(r'(?m)^(\s*farDistance)\s+[^\n]+',r'\g<1> 5000',cam)
 view.setCamera(cam);view.redraw();G.updateGui()
def main():
 src=A.openDocument(str(ROOT/'input/Ball_v8_practical_elbows.FCStd'))
 visible=[o.Name for o in src.Objects if hasattr(o,'Shape') and o.Shape.Solids and o.TypeId!='App::Part' and o.ViewObject.Visibility]
 (ROOT/'visible.json').write_text(json.dumps(visible,indent=2))
 looks={o.Name:(o.ViewObject.ShapeColor,o.ViewObject.Transparency,o.ViewObject.Visibility) for o in src.Objects if hasattr(o,'Shape') and hasattr(o.ViewObject,'ShapeColor')}
 A.closeDocument(src.Name)
 d=A.openDocument(str(ROOT/'Ball_v8_compact_elbows.FCStd'));m=d.getObject('Motion')
 names=json.loads((ROOT/'metrics.json').read_text())['names']
 for o in d.Objects:
  if o.TypeId=='App::Part':o.ViewObject.Visibility=True
 for o in d.Objects:
  if o.Name in looks:
   color,tr,vis=looks[o.Name];o.ViewObject.ShapeColor=color;o.ViewObject.Transparency=tr;o.ViewObject.Visibility=vis
  if o.Name.startswith('Compact_'):
   o.ViewObject.Visibility=True
   o.ViewObject.ShapeColor=(.20,.48,.62) if any(s in o.Name for s in ['fore','idler']) else (.18,.18,.20) if any(s in o.Name for s in ['pitch','incoming','outgoing','clip']) else (.85,.65,.25)
  if o.Name in ['ShellRightJ','ShellLeftJ']:o.ViewObject.Transparency=80;o.ViewObject.Visibility=True
  if o.Name in ['GArmR','GArmL','GArmLinkR','GArmLinkL']:o.ViewObject.Visibility=True
 d.recompute(); G.activeDocument().activeView().viewAxonometric();G.activeDocument().activeView().fitAll();G.updateGui()
 d.save()
 view=G.activeDocument().activeView()
 frame(view);view.saveImage(str(ROOT/'assembly.png'),1400,1100,'White')
 # Right components only, no overlapping left arm. Keep drive's outboard pulley as context, cropped via view.
 for o in d.Objects:
  if hasattr(o,'ViewObject'):
   o.ViewObject.Visibility=o.Name in names['R'].values() or o.TypeId=='App::Part'
 view.setCameraOrientation(0,0,0,1) if False else None
 # look along axle, with slight oblique view to show the short stack.
 view.viewAxonometric();frame(view);view.saveImage(str(ROOT/'closeup.png'),1200,1050,'White')
 # fixed camera across poses; fit all union represented by neutral framing with extra zoom out.
 for i,(p,f) in enumerate([(0,0),(0,35),(40,-35),(40,35)]):
  m.elbow_pitch_r=p;m.elbow_fold_r=f;d.recompute();G.updateGui();frame(view);view.saveImage(str(ROOT/f'pose{i}.png'),800,800,'White')
 m.elbow_pitch_r=0;m.elbow_fold_r=0;d.recompute()
 # restore assembly appearance and save.
 for o in d.Objects:
  if o.Name in looks:o.ViewObject.Visibility=looks[o.Name][2]
  if o.Name.startswith('Compact_') or o.Name in ['GArmR','GArmL','GArmLinkR','GArmLinkL','ShellRightJ','ShellLeftJ']:o.ViewObject.Visibility=True
 view.viewAxonometric();view.fitAll();G.updateGui();d.save()
 (ROOT/'render.done').write_text('isolated Xvfb render completed')
try:main()
except Exception:(ROOT/'render.error').write_text(traceback.format_exc())
os._exit(0)
