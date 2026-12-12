"""Restore a headless-saved FCStd's presentation without loading its geometry.

Usage: python3 CAD/tools/restore_saved_gui.py MODEL COLORED_REFERENCE
All model objects must have a reference view provider, except metadata-only
App::FeaturePython objects. The original archive is retained beside the model.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET
import zipfile


def restore(model, reference):
    model, reference = Path(model), Path(reference)
    original = model.read_bytes()
    with zipfile.ZipFile(model) as source, zipfile.ZipFile(reference) as donor:
        if "GuiDocument.xml" in source.namelist():
            raise ValueError("Model already has saved GUI data; refusing to replace it")
        document = ET.fromstring(source.read("Document.xml"))
        objects = {o.get("name"): o.get("type")
                   for o in document.findall("./Objects/Object")}
        gui = ET.fromstring(donor.read("GuiDocument.xml"))
        providers = gui.find("ViewProviderData")
        known = {v.get("name"): v for v in providers}
        missing = set(objects) - set(known)
        metadata = document.find("ObjectData")
        for name in sorted(missing):
            obj = metadata.find(f"./Object[@name='{name}']")
            if (objects[name] != "App::FeaturePython"
                    or obj.find("./Properties/Property[@name='Shape']") is not None):
                raise ValueError(f"No saved appearance for geometry object {name}")
            template = known.get("Motion")
            if template is None:
                raise ValueError("Reference has no metadata view provider template")
            view = copy.deepcopy(template)
            view.set("name", name)
            view.set("treeRank", "-1")
            # App::FeaturePython forwards visibility from the document property.
            # Copy that value instead of inheriting Motion's hidden state.
            visibility = obj.find("./Properties/Property[@name='Visibility']/Bool")
            if visibility is not None:
                view.find("./Properties/Property[@name='Visibility']/Bool").set(
                    "value", visibility.get("value"))
            providers.append(view)
        for view in list(providers):
            if view.get("name") not in objects:
                providers.remove(view)
        providers.set("Count", str(len(providers)))
        gui_bytes = ET.tostring(gui, encoding="utf-8", xml_declaration=True)
        refs = re.findall(r'file="([^"]+)"', gui_bytes.decode())
        dependencies = list(dict.fromkeys(refs))
        overlap = set(dependencies) & set(source.namelist())
        if overlap:
            raise ValueError(f"GUI filenames overlap model data: {sorted(overlap)}")
        additions = {"GuiDocument.xml": gui_bytes}
        additions.update({name: donor.read(name) for name in dependencies})
        original_entries = {n: source.read(n) for n in source.namelist()}
        backup = model.with_name(model.name + ".bak-before-display-restore")
        if backup.exists():
            raise FileExistsError(backup)
        # Exclusive backup and atomic replacement protect against partial writes.
        with backup.open("xb") as stream:
            stream.write(original)
        fd, temporary = tempfile.mkstemp(prefix=model.name + ".", dir=model.parent)
        os.close(fd)
        try:
            with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as out:
                out.comment = source.comment
                for info in source.infolist():
                    out.writestr(info, original_entries[info.filename])
                # FreeCAD restores ZIP entries forwards: GUI before its materials.
                for name, data in additions.items():
                    out.writestr(name, data)
            with zipfile.ZipFile(temporary) as check:
                assert check.testzip() is None
                assert all(check.read(n) == b for n, b in original_entries.items())
                assert set(objects) == {v.get("name") for v in providers}
                expected = (re.findall(r'file="([^"]+)"',
                                       check.read("Document.xml").decode())
                            + ["GuiDocument.xml"] + refs)
                positions = {n: i for i, n in enumerate(check.namelist())}
                order = [positions[n] for n in dict.fromkeys(expected)]
                assert order == sorted(order), "Archive restore order is invalid"
            assert model.read_bytes() == original, "Model changed during restoration"
            os.chmod(temporary, model.stat().st_mode & 0o777)
            os.replace(temporary, model)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    return {
        "model": str(model.resolve()), "reference": str(reference.resolve()),
        "backup": str(backup.resolve()),
        "before_sha256": hashlib.sha256(original).hexdigest(),
        "after_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
        "original_entries_byte_identical": len(original_entries),
        "view_providers": len(providers), "gui_dependencies": len(dependencies),
        "added_metadata_views": sorted(missing),
        "geometry_and_document_unchanged": True,
        "archive_restore_order_valid": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    print(json.dumps(restore(args.model, args.reference), indent=2))
