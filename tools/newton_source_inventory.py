#!/usr/bin/env python3
"""Fingerprint saved FreeCAD metadata without loading/recomputing the document.

This is a lightweight local preflight, not a geometry or physics validation.
Run geometry extraction and simulation on the remote host per project policy.
"""

import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile


def node_data(node):
    result = dict(node.attrib)
    if node.text and node.text.strip():
        result["text"] = node.text.strip()
    for child in node:
        result.setdefault(child.tag, []).append(node_data(child))
    return result


def inventory(path):
    path = path.resolve()
    # Read the archive once so metadata and hash describe the same input bytes.
    import io

    saved = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(saved)) as archive:
        root = ET.fromstring(archive.read("Document.xml"))
        breps = sorted(n for n in archive.namelist() if n.lower().endswith(".brp"))

    types = {obj.get("name"): obj.get("type") for obj in root.findall("./Objects/Object")}
    objects = {}
    for obj in root.findall("./ObjectData/Object"):
        name = obj.get("name")
        properties = {}
        for prop in obj.findall("./Properties/Property"):
            properties[prop.get("name")] = {
                "type": prop.get("type"),
                "value": {child.tag: node_data(child) for child in prop},
            }
        objects[name] = {"type": types.get(name), "properties": properties}

    parents = {name: [] for name in objects}
    for parent, obj in objects.items():
        group = obj["properties"].get("Group", {}).get("value", {})
        for child in group.get("LinkList", {}).get("Link", []):
            target = child.get("value")
            if target in parents:
                parents[target].append(parent)

    motion = {}
    for name, obj in objects.items():
        prop = obj["properties"].get("ExpressionEngine", {}).get("value", {})
        expressions = prop.get("ExpressionEngine", {}).get("Expression", [])
        dependent = [x for x in expressions if "Motion." in x.get("expression", "")]
        if dependent:
            motion[name] = {"parents": parents[name], "expressions": dependent}

    return {
        "schema": "freecad-saved-source-inventory-v1",
        "source": str(path),
        "sha256": hashlib.sha256(saved).hexdigest(),
        "size_bytes": len(saved),
        "object_count": len(objects),
        "brep_entries": breps,
        "motion_dependencies": motion,
        "objects": objects,
        "limitations": [
            "Reads saved metadata only; no recompute, BREP geometry, or CAD proxy execution.",
            "Container membership does not prove correct physical attachment.",
            "Mass, inertia, joint frames and collision geometry need remote geometry extraction.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cad", type=Path)
    parser.add_argument("--output", type=Path, help="Write the complete JSON inventory here.")
    args = parser.parse_args()
    report = inventory(args.cad)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({key: report[key] for key in ("source", "sha256", "object_count")}))
        print(f"Motion-dependent objects: {len(report['motion_dependencies'])}; inventory: {args.output}")
    else:
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
