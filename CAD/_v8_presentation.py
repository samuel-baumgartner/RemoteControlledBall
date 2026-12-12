"""Geometry-preserving color/camera roundtrip for the V8 audit candidate."""
import os,json,hashlib,re,sys,time
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import ballgen8
import ballgen8_functional
ROOT=Path(__file__).parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0,str(ROOT/'tools'))
from v8_view import reset_camera
source=ROOT/'functional_v8'/'Ball_v8.FCStd'
if not source.exists():source=ROOT/'functional_v8'/'checkpoint.FCStd'
physical=set(json.loads((ROOT/'functional_v8'/'checkpoint_parts.json').read_text()))-{'GStriker'}
def proxy_state(doc):
 rows={}
 for o in doc.Objects:
  if hasattr(o,'Kind') and o.Kind:
   actual=(type(o.Proxy).__module__,type(o.Proxy).__name__)
   if actual!=('ballgen8_functional','Gen'):raise RuntimeError('Unrestored functional proxy '+o.Name+': '+str(actual))
   rows[o.Name]={'module':actual[0],'class':actual[1],'kind':o.Kind,'state_sha256':hashlib.sha256(json.dumps(o.Proxy.dumps(),sort_keys=True).encode()).hexdigest()}
 if len(rows)!=84:raise RuntimeError('Expected84 functional proxies, got'+str(len(rows)))
 return rows
def fingerprint(doc):
 rows={}
 for n in physical:
  o=doc.getObject(n);brep=o.Shape.exportBrepToString()
  canonical=re.sub(r'(?<!\w)[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?',lambda m:format(round(float(m.group()),12) or 0.,'.12f'),brep)
  rows[n]={'rounded12':hashlib.sha256(canonical.encode()).hexdigest(),'placement':str(o.getGlobalPlacement()),'expressions':list(o.ExpressionEngine),'diffuse':list(o.ViewObject.ShapeAppearance[0].DiffuseColor)}
 return rows
def setup(doc):
 for n in ['Pendulum','ShellAssembly']:doc.getObject(n).ViewObject.Visibility=True
 for o in doc.Objects:
  if o.TypeId!='App::Part':o.ViewObject.Visibility=o.Name in physical
 return reset_camera(doc,physical)
def draw(view,path):
 view.redraw();Gui.updateGui();time.sleep(.3);view.redraw();Gui.updateGui();view.saveImage(str(path),1600,1200,'White')
d=App.openDocument(str(source));proxies_before=proxy_state(d);before=fingerprint(d)
report={'input_path':str(source),'input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'shell_materials':{}}
for n in ['ShellRightJ','ShellLeftJ']:
 vo=d.getObject(n).ViewObject
 report['shell_materials'][n]={'view_transparency':vo.Transparency,'material_transparency':getattr(vo.ShapeAppearance[0],'Transparency',None)}
v=setup(d);report['camera_before_save']=v.getCamera();draw(v,OUT/'v8_visual_assembly.png')
path=OUT/'Ball_v8_visual.FCStd';d.saveAs(str(path));App.closeDocument(d.Name)
d=App.openDocument(str(path));v=Gui.activeDocument().activeView()
for _ in range(20):Gui.updateGui();time.sleep(.1)
report['camera_after_reopen']=v.getCamera();draw(v,OUT/'v8_visual_reopened.png')
if not re.search(r'focalDistance\s+([1-9][0-9]{2,})',report['camera_after_reopen']):raise RuntimeError('Saved camera reset on real reopen')
for n in ['ShellRightJ','ShellLeftJ']:d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();draw(v,OUT/'v8_visual_internal.png')
for n in ['ShellRightJ','ShellLeftJ']:d.getObject(n).ViewObject.Visibility=True
after=fingerprint(d)
report['fingerprint_changes']={n:{k:[before[n][k],after[n][k]] for k in before[n] if before[n][k]!=after[n][k]} for n in before if before[n]!=after[n]}
report['geometry_expressions_placements_colors_unchanged']=after==before
report['proxies_before']=proxies_before
report['proxies_after']=proxy_state(d)
report['proxies_unchanged']=report['proxies_after']==proxies_before
report['visible_helpers']=[o.Name for o in d.Objects if hasattr(o,'Shape') and o.TypeId!='App::Part' and o.ViewObject.Visibility and o.Name not in physical]
report['output_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
report['ready_for_visual_review']=report['geometry_expressions_placements_colors_unchanged'] and not report['visible_helpers'] and report['proxies_unchanged']
(OUT/'v8_presentation.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:report[k] for k in ['output_sha256','ready_for_visual_review','proxies_unchanged','visible_helpers','camera_before_save','camera_after_reopen']}),flush=True)
if not report['ready_for_visual_review']:raise RuntimeError('Presentation changed audited geometry or colors')
