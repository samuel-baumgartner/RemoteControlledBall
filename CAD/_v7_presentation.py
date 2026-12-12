"""Final outside-bounds camera and physical-only GUI persistence proof."""
import os,json,hashlib,re,math
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR'])
import sys
sys.path.insert(0,str(ROOT/'tools'))
from v7_view import reset_camera
source=json.loads((ROOT/'_v7_source_report.json').read_text());physical=set(source['checks']['parts'])
d=App.openDocument(str(ROOT/'_v7_ws_candidate.FCStd'))
def fingerprints(doc):
 rows={}
 for n in physical:
  text=doc.getObject(n).Shape.copy().exportBrepToString()
  def rounded(match):
   value=round(float(match.group()),12);return format(0. if value==0 else value,'.12f')
  canonical=re.sub(r'(?<!\w)[-+]?(?:\d+\.\d*|\.\d+)(?:[eE][-+]?\d+)?',rounded,text)
  rows[n]={'raw':hashlib.sha256(text.encode()).hexdigest(),'rounded12':hashlib.sha256(canonical.encode()).hexdigest()}
 return rows
def colors(doc):return {n:tuple(doc.getObject(n).ViewObject.ShapeAppearance[0].DiffuseColor) for n in physical}
def view_setup(doc):
 for o in doc.Objects:
  if o.TypeId=='App::Part':o.ViewObject.Visibility=True
 for o in doc.Objects:
  if o.ViewObject and o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in physical
 return reset_camera(doc,physical)
def camera_state(view,doc):
 text=view.getCamera();bounds=App.BoundBox()
 for n in physical:
  o=doc.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement();bounds.add(s.BoundBox)
 def field(name):
  match=re.search(r'(?m)^\s*'+name+r'\s+([^\n]+)',text)
  return [float(v) for v in match.group(1).split()] if match else None
 pos=field('position');focal=field('focalDistance');near=field('nearDistance');far=field('farDistance')
 if pos is None:pos=[0.,0.,1.]
 distance=(App.Vector(*pos)-bounds.Center).Length
 return {'inventor':text,'position':pos,'distance_from_center':distance,'bounds_diagonal':bounds.DiagonalLength,'focal':focal,'near':near,'far':far,'valid':bool(focal and near and far and distance>2*bounds.DiagonalLength and abs(focal[0]-distance)<.01 and near[0]>0 and near[0]<distance-bounds.DiagonalLength/2 and far[0]>distance+bounds.DiagonalLength/2)}
before=fingerprints(d);palette=colors(d);view=view_setup(d);camera_before=camera_state(view,d);candidate=OUT/'Ball_v7.FCStd';d.saveAs(str(candidate));App.closeDocument(d.Name);d=App.openDocument(str(candidate));view=Gui.activeDocument().activeView();Gui.updateGui();camera_after=camera_state(view,d)
# Capture the reopened saved camera exactly, without repairing it after the fact.
view.saveImage(str(OUT/'v7_assembly.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();view.saveImage(str(OUT/'v7_interior.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
after=fingerprints(d)
r={'ready':False,'source_geometry_job':'20261031T200843-7f18bca1a307','source_checkpoint_sha256':hashlib.sha256((ROOT/'_v7_ws_candidate.FCStd').read_bytes()).hexdigest(),'camera_before_save':camera_before,'camera_after_reopen':camera_after,'geometry_unchanged':all(before[n]['rounded12']==after[n]['rounded12'] for n in physical),'raw_changed_names':[n for n in physical if before[n]['raw']!=after[n]['raw']],'before_brep_hashes':before,'after_brep_hashes':after,'colors_unchanged':palette==colors(d),'visible_helpers':[o.Name for o in d.Objects if hasattr(o,'Shape') and o.TypeId!='App::Part' and o.ViewObject.Visibility and o.Name not in physical],'missing_visible_physical':[n for n in physical if not d.getObject(n).ViewObject.Visibility]}
r['ready']=r['geometry_unchanged'] and r['colors_unchanged'] and camera_before['valid'] and camera_after['valid'] and not r['visible_helpers'] and not r['missing_visible_physical']
(OUT/'v7_presentation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
