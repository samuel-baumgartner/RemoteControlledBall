"""Normal direct final-component recompute and measured initial balance."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);V=A.Vector
d=A.openDocument(str(R/'revision_practical_v8/direct_frame_proof/preflight_inputs.FCStd'));p=d.Params;source=d.GPracticalFrameSource
cutters=list(d.PendulumCutters.Shapes)
if 'CutterSet'in source.PropertiesList:source.CutterSet=None;source.removeProperty('CutterSet')
source.addProperty('App::PropertyLinkList','OriginalCutters','Construction');source.OriginalCutters=cutters
d.PendulumFrame.SourceBase=source
for name in('PendulumTrimmed','PendulumFrameCut','PendulumCutters'):
 obj=d.getObject(name)
 if obj:
  refs=[q.Name for q in obj.InList if q.TypeId!='App::Part'];assert not refs,(name,refs);d.removeObject(name)
p.side_winder_x=45.5;p.side_winder_length=16.;p.main_winder_x=0.;p.main_winder_y0=-15.7;p.main_winder_y1=-3.7
for o in(source,d.GCableRibs,d.PendulumFrame):o.Params=p;o.Proxy=b.Gen.__new__(b.Gen);o.touch()
print('FINAL_COMPONENT_RECOMPUTE_START',flush=True);d.recompute();print('FINAL_COMPONENT_RECOMPUTE_DONE',flush=True)
r={'ready':False,'source_sha256':hashlib.sha256(Path(b.__file__).read_bytes()).hexdigest(),'errors':[(o.Name,list(o.State))for o in d.Objects if any(s in o.State for s in('Invalid','Error'))],'frame_valid':d.PendulumFrame.Shape.isValid(),'frame_solids':len(d.PendulumFrame.Shape.Solids),'frame_volume_mm3':d.PendulumFrame.Shape.Volume,'construction':json.loads(source.ConstructionAudit),'spool_audit':json.loads(d.PendulumFrame.PracticalSpoolAudit)}
assert not r['errors']and r['frame_valid']and r['frame_solids']==1,r
text=(R/'_v8_practical.py').read_text();ct={}
for n in ast.parse(text).body:
 if isinstance(n,ast.Assign):
  for t in n.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(n.value))
PHYSICAL=ct['PRINTED']|ct['HARDWARE'];exec(text[text.index('def shape(n):'):text.index("report['balance_iterations']=[]")]);mom,mass,rows=moments();r.update(current_battery_x_mm=float(p.battery_x),fixed_x_kg_mm=mom['fixed'].x,recommended_battery_x_mm=float(p.battery_x)-mom['fixed'].x/.089,parts=rows,ready=True)
d.PendulumFrame.Shape.exportBrep(str(O/'direct_frame.brep'));d.GCableRibs.Shape.exportBrep(str(O/'direct_spools.brep'));d.saveAs(str(O/'preflight_inputs.FCStd'));(O/'final_components.json').write_text(json.dumps(r,indent=2));print('FINAL_COMPONENTS_PASS',r['recommended_battery_x_mm'],r['frame_volume_mm3'],flush=True)
