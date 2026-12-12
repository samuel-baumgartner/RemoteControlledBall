"""Verify proxy registration in a second fresh FreeCAD process on AWS.

Run with remote-work exec python3 CAD/tools/verify_addon_startup.py. The test
installs the same repository add-on link only into the job's private profile.
"""
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ["REMOTE_OUTPUT_DIR"])
VERSIONS = tuple(int(value) for value in os.environ.get("CAD_VERIFY_VERSIONS", "7,8").split(","))
if not VERSIONS or not set(VERSIONS).issubset({7, 8}):
    raise RuntimeError("CAD_VERIFY_VERSIONS must select V7 or V8")


def console(code):
    command = ["flatpak", "run", "--filesystem=host", "--command=FreeCADCmd", "org.freecad.FreeCAD"]
    block = "import os, sys\n" + code + "\nsys.stdout.flush(); sys.stderr.flush(); os._exit(0)\n"
    result = subprocess.run(command, input="exec(" + repr(block) + ")\n", text=True,
                            capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    lines = [line.split("BALLGEN_TEST=", 1)[1] for line in result.stdout.splitlines() if "BALLGEN_TEST=" in line]
    if not lines:
        raise RuntimeError("Fresh FreeCAD did not produce the test result:\n" + result.stdout + result.stderr)
    return json.loads(lines[-1]), result.stdout + result.stderr


profile, diagnostics = console("import FreeCAD as App, json\nprint('BALLGEN_TEST='+json.dumps({'data':App.getUserAppDataDir()}),flush=True)")
data = Path(profile["data"])
private_roots = [Path(os.environ[name]).resolve() for name in ("HOME", "XDG_DATA_HOME") if name in os.environ]
if not any(data.resolve().is_relative_to(path) for path in private_roots):
    raise RuntimeError("Refusing to install into a non-private remote profile: " + str(data))
addon = data / "Mod/BallGen"
addon.parent.mkdir(parents=True, exist_ok=True)
if addon.exists() or addon.is_symlink():
    if addon.resolve() != (ROOT / "generator").resolve():
        raise RuntimeError("Existing add-on points elsewhere: " + str(addon))
else:
    addon.symlink_to(ROOT / "generator", target_is_directory=True)

# This process starts after installation. It deliberately does not import any
# BallGen module before opening the models: normal add-on startup must do that.
check = '''import FreeCAD as App, json, sys, zipfile, base64, hashlib, xml.etree.ElementTree as ET
from pathlib import Path
required = ['ballgen7_functional','ballgen8_functional']
assert all(name in sys.modules for name in required), 'BallGen startup hook did not register all proxy modules'
records=[]
for version in VERSIONS:
    doc=App.openDocument(ROOT + '/Ball_v'+str(version)+'.FCStd')
    assert not getattr(doc,'RecomputesFrozen',False), 'The delivered model freezes recomputes'
    proxy=doc.getObject('GArmR').Proxy
    assert type(proxy).__name__=='Gen', 'Saved proxy failed to restore'
    if EXPECTED_MODULE:
        assert type(proxy).__module__==EXPECTED_MODULE, 'Unexpected generator module'
    if REQUIRE_FUNCTIONAL:
        accepted={'ballgen'+str(version)+'_functional','ballgen'+str(version)+'_screwfree',
                  'ballgen'+str(version)+'_simple','ballgen'+str(version)+'_layout',
                  'ballgen'+str(version)+'_stable','ballgen'+str(version)+'_integral',
                  'ballgen'+str(version)+'_practical'}
        assert type(proxy).__module__ in accepted, 'The final model still references the original generator'
        if REQUIRE_SCREWFREE:
            assert type(proxy).__module__ in accepted-{'ballgen'+str(version)+'_functional'}, 'Expected the screw-free revision'
        params=doc.getObject('Params'); motion=doc.getObject('Motion')
        assert motion is not None, 'The final model lacks isolated motion controls'
        assert motion not in params.OutList, 'Geometry Params depends on Motion and would rebuild during movement'
        for group in doc.Objects:
            if group.TypeId=='App::Part':
                assert params not in group.Group and motion not in group.Group, 'A shared variable set was claimed into an assembly'
    with zipfile.ZipFile(ROOT + '/Ball_v'+str(version)+'.FCStd') as archive:
        xml=ET.fromstring(archive.read('Document.xml'))
    restored=0
    for node in xml.findall('./ObjectData/Object'):
        prop=node.find("./Properties/Property[@name='Proxy']/Python")
        if prop is None:
            continue
        assert prop.get('module') and prop.get('class'), 'A saved Python proxy was stripped: '+node.get('name')
        obj=doc.getObject(node.get('name'))
        assert type(obj.Proxy).__module__==prop.get('module'), 'Proxy restoration failed: '+obj.Name
        assert type(obj.Proxy).__name__==prop.get('class'), 'Proxy class restoration failed: '+obj.Name
        if REQUIRE_FUNCTIONAL and hasattr(obj,'Kind'):
            state=json.loads(base64.b64decode(prop.get('value')))
            source=Path(ROOT)/'generator'/(prop.get('module')+'.py')
            revision=hashlib.sha256(source.read_bytes()).hexdigest()
            assert state.get('revision')==revision, 'Saved geometry references another generator revision: '+obj.Name
            assert state.get('geometry_signature') is not None, 'Saved geometry has no rebuilt signature: '+obj.Name
        restored+=1
    assert restored>0, 'No serialized proxy modules were checked'
    records.append({'version':version,'proxy_module':type(proxy).__module__,'proxy_class':type(proxy).__name__,'restored_proxies':restored})
    App.closeDocument(doc.Name)
print('BALLGEN_TEST='+json.dumps({'startup_modules':required,'models':records}),flush=True)
'''
check = ("ROOT=" + repr(str(ROOT)) + "\nVERSIONS=" + repr(VERSIONS) + "\nREQUIRE_FUNCTIONAL="
         + repr(os.environ.get("CAD_REQUIRE_FUNCTIONAL_PROXY") == "1")
         + "\nEXPECTED_MODULE=" + repr(os.environ.get("CAD_EXPECT_GENERATOR_MODULE"))
         + "\nREQUIRE_SCREWFREE=" + repr(os.environ.get("CAD_REQUIRE_SCREWFREE_PROXY") == "1") + "\n" + check)
result, diagnostics = console(check)
(OUT / "addon_startup_report.json").write_text(json.dumps(result, indent=2))
(OUT / "addon_startup.log").write_text(diagnostics)
print(json.dumps(result, indent=2), flush=True)
print("Fresh-process add-on registration and saved proxy restoration passed.", flush=True)
