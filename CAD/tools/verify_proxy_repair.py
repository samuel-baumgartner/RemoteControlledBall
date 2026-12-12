"""Exercise lost-proxy repair in a private shared-runner FreeCAD profile."""
import json
import os
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ["REMOTE_OUTPUT_DIR"])
startup = runpy.run_path(str(ROOT / "tools/verify_addon_startup.py"))
code = "ROOT=" + repr(str(ROOT)) + "\n" + '''
import FreeCAD as App, json, hashlib
from ballgen_restore import restore_document
records=[]
for version in (7, 8):
    doc=App.openDocument(ROOT+'/Ball_v'+str(version)+'.FCStd')
    def snapshot():
        return {o.Name:(hashlib.sha256(o.Shape.exportBrepToString().encode()).hexdigest(),
                        str(o.Placement)) for o in doc.Objects if hasattr(o,'Shape')}
    before=snapshot()
    affected=[]
    for obj in doc.Objects:
        if hasattr(obj,'Proxy') and type(obj.Proxy).__module__.startswith('ballgen'):
            affected.append((obj.Name,type(obj.Proxy).__module__,type(obj.Proxy).__name__))
            obj.Proxy=None
    assert affected
    names=restore_document(doc)
    assert set(names)=={name for name,_,_ in affected}
    for name,module,cls in affected:
        obj=doc.getObject(name)
        assert (type(obj.Proxy).__module__,type(obj.Proxy).__name__)==(module,cls)
        if cls=='Gen':
            assert obj.Proxy._geometry_signature is not None
    assert snapshot()==before
    assert restore_document(doc)==[], 'Repair should be idempotent'
    records.append({'version':version,'repaired':len(names),'all_geometry_and_placements_preserved':True,
                    'saved_geometry_signatures_restored':True,'idempotent':True})
    App.closeDocument(doc.Name)
print('BALLGEN_TEST='+json.dumps(records),flush=True)
'''
records, diagnostics = startup["console"](code)
(OUT / "proxy_repair_report.json").write_text(json.dumps({"ready": True, "models": records}, indent=2)+"\n")
(OUT / "proxy_repair.log").write_text(diagnostics)
print(json.dumps(records, indent=2), flush=True)
