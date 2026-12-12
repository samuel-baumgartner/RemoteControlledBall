"""Replace the four verified exterior imports in a separate SolidCraft archive."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
FOREARMS = ("InstalledPiece044", "InstalledPiece055")
ARM_TEAL = {"color": [110, 147, 158], "name": "Arms", "opacity": 1.0}
PARTS = {
    "InstalledPiece115": (963, "GArmR", 1, "case",
        "6a87547671db26abeb4b1a7ae614f1d394ef33a4629bf8e959523d20774241fb"),
    "InstalledPiece140": (1035, "GArmL", -1, "case",
        "71f5346dc432f0260c2509fc8a9bfce10f4e90e3533d1a00db949b1d58c74243"),
    "InstalledPiece119": (975, "GArmLinkR", 1, "link",
        "8822225f9560acef8e97ff994bde71109435802c62c09c2718e953fa156fdbe9"),
    "InstalledPiece145": (1047, "GArmLinkL", -1, "link",
        "d5ac7d2c0350de562694a9191fe49dc6508f098c4ffc29daa9382b5585fff884"),
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def import_for(document, body):
    feature_id, _, _, _, original_sha = PARTS[body]
    matches = [feature for feature in document["features"]
               if feature.get("body_names") == [body] and feature["type"] == "import"]
    if len(matches) != 1 or matches[0]["id"] != feature_id:
        raise ValueError(f"{body} does not have the expected import feature {feature_id}")
    feature = matches[0]
    if feature.get("step_blob") != f"blobs/{original_sha}.step":
        raise ValueError(f"{body} has different source geometry. Review it before applying this patch.")
    return feature


def apply(source, output, parts_dir=HERE / "parts"):
    if output.exists() or source.resolve() == output.resolve():
        raise ValueError(f"Choose a new output file: {output}")
    if not output.parent.is_dir():
        raise ValueError(f"Output directory does not exist: {output.parent}")

    new_blobs = {}
    with ZipFile(source) as base:
        document = json.loads(base.read("document.json"))
        for body, (_, label, _, _, original_sha) in PARTS.items():
            feature = import_for(document, body)
            if sha256(base.read(feature["step_blob"])) != original_sha:
                raise ValueError(f"{body} source blob checksum mismatch")
            payload = (parts_dir / f"{label}.step").read_bytes()
            manifolds = re.findall(rb"#(\d+)\s*=\s*MANIFOLD_SOLID_BREP\(", payload)
            if len(manifolds) != 1:
                raise ValueError(f"{label} STEP must contain exactly one manifold solid")
            blob = f"blobs/{sha256(payload)}.step"
            [data] = feature["components"]
            if data["bodies"] != [0] or len(data["items"]) != 1:
                raise ValueError(f"{body} has a different imported body mapping")
            feature["step_blob"] = blob
            data["items"] = [int(manifolds[0])]
            new_blobs[blob] = payload

        for forearm in FOREARMS:
            if not any(forearm in feature.get("body_names", []) for feature in document["features"]):
                raise ValueError(f"Expected compact forearm {forearm}")
            document.setdefault("appearances", {}).setdefault("bodies", {})[forearm] = ARM_TEAL.copy()

        with NamedTemporaryFile(dir=output.parent, delete=False) as handle:
            temporary = Path(handle.name)
        try:
            with ZipFile(temporary, "w", ZIP_DEFLATED, compresslevel=2) as result:
                result.writestr("document.json", json.dumps(document, ensure_ascii=False, separators=(",", ":")))
                for name in base.namelist():
                    if name == "document.json" or name.startswith(("cache/", "preview/")):
                        continue
                    with base.open(name) as original, result.open(name, "w") as copy:
                        shutil.copyfileobj(original, copy)
                for name, payload in new_blobs.items():
                    if name not in base.namelist():
                        result.writestr(name, payload)
            os.link(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    apply(args.source, args.output)


if __name__ == "__main__":
    main()
