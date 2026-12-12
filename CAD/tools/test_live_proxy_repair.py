"""Repair a stale-session proxy state on the shared isolated FreeCAD display."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile
import FreeCAD as App
import FreeCADGui as Gui

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ['REMOTE_OUTPUT_DIR'])
profile = Path(App.getUserAppDataDir())
assert profile.resolve().is_relative_to(Path(os.environ['HOME']).resolve())
addon = profile/'Mod/BallGen'
addon.parent.mkdir(parents=True, exist_ok=True)
if not addon.exists():
    addon.symlink_to(ROOT/'generator', target_is_directory=True)
assert addon.resolve() == (ROOT/'generator').resolve()
sys.path.insert(0, str(addon))
helper = importlib.import_module('ballgen_restore')
records = []
for version in (7, 8):
    model = ROOT/f'Ball_v{version}.FCStd'
    doc = App.openDocument(str(model))
    with zipfile.ZipFile(model) as z:
        xml = ET.fromstring(z.read('Document.xml'))
    targets = {}
    for node in xml.findall('./ObjectData/Object'):
        p = node.find("./Properties/Property[@name='Proxy']/Python")
        if p is not None and p.get('module') in helper.MODULES:
            targets[node.get('name')] = (p.get('module'), p.get('class'))
    assert targets
    def shapes():
        return {o.Name: hashlib.sha256(o.Shape.exportBrepToString().encode()).hexdigest()
                for o in doc.Objects if hasattr(o, 'Shape') and not o.Shape.isNull()}
    def colors():
        return {o.Name: tuple(tuple(float(c) for c in m.DiffuseColor[:3]) for m in o.ViewObject.ShapeAppearance)
                for o in doc.Objects if o.ViewObject and hasattr(o.ViewObject, 'ShapeAppearance')}
    before_shapes, before_colors = shapes(), colors()
    for name in targets:
        doc.getObject(name).Proxy = None
    # An already-running session can retain the helper from before these
    # modules were installed. The macro must refresh that cached whitelist.
    helper.MODULES = frozenset()
    for module, _ in set(targets.values()):
        sys.modules.pop(module, None)
    exec(compile((ROOT/'macros/restore_ball_proxies.FCMacro').read_text(), 'restore_ball_proxies.FCMacro', 'exec'), {})
    for name, expected in targets.items():
        proxy = doc.getObject(name).Proxy
        assert (type(proxy).__module__, type(proxy).__name__) == expected, name
    assert before_shapes == shapes(), 'Repair changed cached geometry'
    assert before_colors == colors(), 'Repair changed component colors'
    assert not getattr(doc, 'RecomputesFrozen', False)
    records.append({'version': version, 'restored_proxies': len(targets), 'geometry_unchanged': True,
                    'colors_unchanged': True, 'cached_helper_refreshed': True})
    App.closeDocument(doc.Name)
(OUT/'live_proxy_repair.json').write_text(json.dumps({'ready': True, 'models': records}, indent=2)+'\n')
print('Stale-session proxy repair and cached-helper refresh passed.', flush=True)
