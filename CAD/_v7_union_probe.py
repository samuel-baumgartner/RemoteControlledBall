"""Check final cap-boss union against saved V7 BREP without rebuilding its frame."""
import os,json,time,zipfile,types
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
out=Path(os.environ['REMOTE_OUTPUT_DIR']);root=Path(__file__).resolve().parent
with zipfile.ZipFile(root/'Ball_v7.FCStd') as z:
 path=out/'baseline-frame.brep';path.write_bytes(z.read('PendulumFrame.Shape.brp'))
 base=Part.Shape();base.importBrep(str(path))
d=App.openDocument(str(root/'Ball_v7.FCStd'));p=d.getObject('Params')
mounts=bg.cap_frame_mounts(bg.P(p));report={'base_valid':base.isValid(),'mounts_valid':mounts.isValid()}
start=time.monotonic();shape=base.fuse(mounts);report['union_seconds']=time.monotonic()-start
report['union_valid']=shape.isValid();report['union_solids']=len(shape.Solids)
print('raw',report,flush=True)
(out/'v7_union_probe.json').write_text(json.dumps(report,indent=2))
start=time.monotonic();refined=shape.removeSplitter();report['refine_seconds']=time.monotonic()-start;report['refined_valid']=refined.isValid()
(out/'v7_union_probe.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
shape.exportBrep(str(out/'union-unrefined.brep'));refined.exportBrep(str(out/'union-refined.brep'))

# Exercise production union on freshly reloaded, independent BREP inputs.
fixed=Part.makeBox(1,1,1);fixed.fix(1e-7,1e-7,1e-5)
assert fixed.isValid()
base2=Part.Shape();base2.importBrep(str(out/'baseline-frame.brep'))
mounts2=bg.cap_frame_mounts(bg.P(p))
obj=types.SimpleNamespace(Shapes=[types.SimpleNamespace(Name='baseline',Shape=base2,State=[]),types.SimpleNamespace(Name='mounts',Shape=mounts2,State=[])],Refine=True)
bg.FrameUnion.__new__(bg.FrameUnion).execute(obj)
print('checked',obj.Shape.isValid(),obj.UnionDiagnostics,flush=True)
assert obj.Shape.isValid()
report['checked_union_valid']=obj.Shape.isValid()
report['checked_union_notes']=obj.UnionDiagnostics
(out/'v7_union_probe.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
