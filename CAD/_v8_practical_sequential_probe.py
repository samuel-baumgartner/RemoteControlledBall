"""Normal recompute of new source/final frame from actual validated operands."""
import os,json,sys,time,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=A.openDocument(str(R/'revision_practical_v8/debug_invalid_180702/Ball_v8.FCStd'));p=d.Params
p.side_winder_x=45.5;p.main_winder_x=53.5;p.main_winder_y0=-15.7;p.main_winder_y1=-3.7
d.GCableRibs.Proxy=b.Gen.__new__(b.Gen);d.GCableRibs.touch()
d.PendulumFrame.addProperty('App::PropertyString','PracticalSpoolAudit','Construction')
source=b.make(d,'GPracticalFrameSource','PracticalFrameSource',p)
for key,target in(('BaseSolids',d.PendulumSolids),('CutterSet',d.PendulumCutters),('BallSpace',d.PendulumBallSpace)):
 source.addProperty('App::PropertyLinkGlobal',key,'Construction');setattr(source,key,target)
source.addProperty('App::PropertyString','ConstructionAudit','Construction');d.Pendulum.addObject(source);d.PendulumFrame.SourceBase=source;d.PendulumFrame.Proxy=b.Gen.__new__(b.Gen);d.PendulumFrame.touch();d.recompute()
r={'ready':False,'errors':[(o.Name,list(o.State))for o in d.Objects if any(s in o.State for s in('Invalid','Error'))],'construction':json.loads(source.ConstructionAudit),'source_sha256':hashlib.sha256(Path(b.__file__).read_bytes()).hexdigest(),'source_valid':source.Shape.isValid(),'source_solids':len(source.Shape.Solids),'source_volume_mm3':source.Shape.Volume,'frame_valid':d.PendulumFrame.Shape.isValid(),'frame_solids':len(d.PendulumFrame.Shape.Solids),'frame_volume_mm3':d.PendulumFrame.Shape.Volume,'keepouts':[]}
(O/'sequential_probe.json').write_text(json.dumps(r,indent=2))
for c in d.PendulumCutters.Shapes:
 v=source.Shape.common(c.Shape,1e-8).Volume;r['keepouts'].append({'cutter':c.Name,'source_remaining_mm3':v});(O/'sequential_probe.json').write_text(json.dumps(r,indent=2))
r['complete_spool_restoration']=json.loads(d.PendulumFrame.PracticalSpoolAudit)
r['ready']=not r['errors']and r['source_valid']and r['source_solids']>=1 and r['frame_valid']and r['frame_solids']==1 and all(-1e-6<=q['source_remaining_mm3']<=.02 for q in r['keepouts']);(O/'sequential_probe.json').write_text(json.dumps(r,indent=2));d.PendulumFrame.Shape.exportBrep(str(O/'direct_frame.brep'));d.GCableRibs.Shape.exportBrep(str(O/'direct_spools.brep'));d.saveAs(str(O/'preflight_inputs.FCStd'));print('SEQUENTIAL_NORMAL_FRAME_READY',r['ready'],r['frame_solids'],r['frame_volume_mm3'],r['errors'],flush=True)
