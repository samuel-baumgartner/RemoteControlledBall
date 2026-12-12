"""Isolated rendered inspection of exact saved practical V8 parts."""
import os,sys,json,hashlib,time,re
from pathlib import Path
import FreeCAD as A,FreeCADGui as G
import ballgen8_practical
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from v8_view import reset_camera
src=R/'revision_practical_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));images=[]
for tag,names in[('cap_catches',{'CapR'}),('sun_snap',{'GArmPlateR'}),('smooth_spools',{'PendulumFrame'}),('WS_cradle',{'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL'})]:
 for o in d.Objects:
  if o.ViewObject and o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in names
 for n in('Pendulum','ShellAssembly'):
  if d.getObject(n):d.getObject(n).ViewObject.Visibility=True
 view=G.activeDocument().activeView();view.setCameraType('Orthographic');view.viewAxonometric();G.updateGui();view.fitAll();G.updateGui();time.sleep(2.);G.updateGui();camera=view.getCamera();camera=re.sub(r'(?m)^(\s*nearDistance)\s+[^\n]+',r'\g<1> 0.1',camera);camera=re.sub(r'(?m)^(\s*farDistance)\s+[^\n]+',r'\g<1> 5000',camera);view.setCamera(camera);view.redraw();G.updateGui();view.saveImage(str(O/(tag+'_axon.png')),1600,1200,'White');images.append(tag+'_axon.png')
 if tag in('sun_snap','cap_catches'):
  view.viewRear();view.fitAll();G.updateGui();time.sleep(2.);G.updateGui();camera=view.getCamera();camera=re.sub(r'(?m)^(\s*nearDistance)\s+[^\n]+',r'\g<1> 0.1',camera);camera=re.sub(r'(?m)^(\s*farDistance)\s+[^\n]+',r'\g<1> 5000',camera);view.setCamera(camera);view.redraw();G.updateGui();view.saveImage(str(O/(tag+'_rear.png')),1600,1200,'White');images.append(tag+'_rear.png')
report={'ready':True,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':hashlib.sha256(Path(ballgen8_practical.__file__).read_bytes()).hexdigest(),'images':images,'scope':'Actual saved printed parts and original hardware only, isolated server software-rendered display; no candidate geometry changed or saved.'};(O/'views.json').write_text(json.dumps(report,indent=2)+'\n')
