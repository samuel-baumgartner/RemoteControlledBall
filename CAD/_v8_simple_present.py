"""Presentation-only save of exact frozen-source V8 candidate; no geometry edit."""
import os,json,hashlib
from pathlib import Path
import FreeCAD as A,FreeCADGui as G
import ballgen8_simple as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);src=R/'revision_simple_v8/candidate/Ball_v8.FCStd';m=json.loads(src.with_name('simple_build.json').read_text());assert hashlib.sha256(src.read_bytes()).hexdigest()==m['candidate_sha256'];assert bg._GENERATOR_REVISION==m['generator_sha256']
d=A.openDocument(str(src));before={o.Name:o.Shape.exportBrepToString()for o in d.Objects if hasattr(o,'Shape')}
labels={'GSideExtR':'Right extension with exposed integral split head','GSideExtL':'Left extension with exposed integral split head','GArmR':'Right keyed arm retained by integral extension head','GArmL':'Left keyed arm retained by integral extension head','CapR':'Right cap with two integral outside-release catches','CapL':'Left cap with two integral outside-release catches','GWSRetainerClip':'Fixed sun retainer with broad finger loop','GBalancePod':'Fixed trim pod:38x10Rp; two broad linked release pads','GBalanceCover':'Large removable balance-pod cover','GTrimCoins':'38fixed10Rp coins:114g nominal','GCoins':'32lower moving10Rp coins','GCableRibs':'Integral broad stadium cable winders'}
for name,label in labels.items():d.getObject(name).Label=label
for group in('Pendulum','ShellAssembly'):
 vo=d.getObject(group).ViewObject;vo.Visibility=True
 if hasattr(vo,'OverrideMaterial'):vo.OverrideMaterial=False
assert before=={o.Name:o.Shape.exportBrepToString()for o in d.Objects if hasattr(o,'Shape')}
file=O/'Ball_v8.FCStd';d.saveAs(str(file));m.update(candidate_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),presentation_input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),presentation_geometry_unchanged=True)
(O/'simple_build.json').write_text(json.dumps(m,indent=2));print('PRESENTED_EXACT_UNCHANGED_GEOMETRY',flush=True)
