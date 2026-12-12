"""Repair BallGen proxies blocked in a FreeCAD session started before installation.

Only explicitly named classes from this installed add-on can be restored. State
is JSON from the document's native serialization; no pickle or document code is
executed. Geometry is neither rebuilt nor saved by this operation.
"""
import base64
import hashlib
import importlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile


MODULES = frozenset(
    "ballgen" + str(version) + suffix
    for version in (7, 8)
    for suffix in ("_functional", "_screwfree", "_simple", "_layout", "_integral", "_practical")
)
CLASSES = frozenset(("Gen", "FrameUnion", "ConnectedFrame"))


def installed_module(name, installed):
    """Explicitly register only a known module from this installed add-on.

    A session can predate both the module and its import registration. Python's
    cached helper/implementation must not leave that session on older code.
    """
    source = installed / (name + '.py')
    if name not in MODULES or not source.is_file():
        raise ValueError('Install the matching BallGen generator first: ' + name)
    importlib.invalidate_caches()
    module = importlib.import_module(name)
    if Path(module.__file__).resolve().parent != installed:
        raise ValueError('BallGen module did not load from the installed add-on: ' + name)
    revision = getattr(module, '_GENERATOR_REVISION', None)
    if revision is not None and revision != hashlib.sha256(source.read_bytes()).hexdigest():
        module = importlib.reload(module)
    return module


def restore_document(doc):
    """Restore missing installed BallGen proxies, preserving saved cache state.

    Existing valid proxies and all visible geometry/materials remain untouched.
    The user may then move the assembly or save normally. Changing dimensions
    still causes a normal rebuild, just as in a freshly launched application.
    """
    if not doc.FileName:
        raise ValueError("Save or reopen the native BallGen document first.")
    with zipfile.ZipFile(doc.FileName) as archive:
        root = ET.fromstring(archive.read("Document.xml"))
    repairs = []
    installed = Path(__file__).resolve().parent
    for node in root.findall("./ObjectData/Object"):
        saved = node.find("./Properties/Property[@name='Proxy']/Python")
        if saved is None or saved.get("module") not in MODULES:
            continue
        name, classname = saved.get("module"), saved.get("class")
        if classname not in CLASSES:
            raise ValueError("Unsupported BallGen proxy class: " + str(classname))
        obj = doc.getObject(node.get("name"))
        if obj is None:
            continue
        module = installed_module(name, installed)
        cls = getattr(module, classname)
        if type(obj.Proxy) is cls:
            continue
        if saved.get("file"):
            raise ValueError("External Python state is unsupported; reopen the published native model.")
        state = saved.get("value", "null")
        if saved.get("encoded") == "yes":
            state = base64.b64decode(state, validate=True).decode("utf-8")
        state = json.loads(state)
        proxy = cls.__new__(cls)
        proxy.loads(state)
        repairs.append((obj, proxy))
    # Validate all serialized state and modules before changing the document.
    for obj, proxy in repairs:
        obj.Proxy = proxy
        if hasattr(proxy, "onDocumentRestored"):
            proxy.onDocumentRestored(obj)
    return [obj.Name for obj, _ in repairs]
