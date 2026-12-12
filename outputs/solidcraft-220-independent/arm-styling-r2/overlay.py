"""Overlay the verified arm cases and satin finishes on the pinned preview."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import shutil
from zipfile import ZIP_DEFLATED, ZipFile


INPUT_SHA256 = "e57f4a61471cd811c220e6d747abd44565ea58f25bba3189e4f20e5c0e2c911d"
PARTS = {
    "InstalledPiece115": (963, "GArmR.step",
                          "c082f02d2bc8e67a8b6126ef8c9a5e022198295f7995c87472d698ef3c6d0ecc"),
    "InstalledPiece140": (1035, "GArmL.step",
                          "bf1904a25d6b4c986a391f45a08e82d290f5984c2790d12c8cec2a8851d624e9"),
}
FINISHES = (
    ("Satin petrol", [32, 98, 108], 0.40, 0.12, ("115", "140")),
    ("Graphite", [56, 62, 67], 0.49, 0.06, ("044", "055", "119", "145", "054", "091")),
    ("Satin nickel", [142, 145, 145], 0.36, 0.32, ("001", "039", "082", "169", "201")),
    ("Dark gunmetal", [85, 92, 96], 0.45, 0.22, ("048", "116", "118", "147")),
)


def apply(source, output, parts, expected_source_sha=INPUT_SHA256):
    with source.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != expected_source_sha:
            raise ValueError("Source assembly checksum does not match the expected SHA-256")
    replacement_blobs = {}
    with ZipFile(source) as archive:
        document = json.loads(archive.read("document.json"))
        feature_by_id = {feature["id"]: feature for feature in document["features"]}
        for body, (index, filename, original_sha) in PARTS.items():
            feature = feature_by_id[index]
            if feature["type"] != "import" or feature["body_names"] != [body]:
                raise ValueError(f"Unexpected import mapping for {body}")
            if sha256(archive.read(feature["step_blob"])).hexdigest() != original_sha:
                raise ValueError(f"Original STEP for {body} does not match the audited arm")
            payload = (parts / filename).read_bytes()
            manifolds = re.findall(rb"#(\d+)\s*=\s*MANIFOLD_SOLID_BREP\(", payload)
            [component] = feature["components"]
            if len(manifolds) != 1 or component["bodies"] != [0] or len(component["items"]) != 1:
                raise ValueError(f"Expected one manifold solid and one import item for {filename}")
            blob = f"blobs/{sha256(payload).hexdigest()}.step"
            feature["step_blob"] = blob
            component["items"] = [int(manifolds[0])]
            replacement_blobs[blob] = payload

        appearances = document["appearances"]["bodies"]
        for name, color, roughness, metallic, suffixes in FINISHES:
            for suffix in suffixes:
                body = "InstalledPiece" + suffix
                if body not in appearances:
                    raise ValueError(f"Missing appearance for {body}")
                appearances[body] = dict(name=name, color=color, opacity=1,
                                         pbr=dict(roughness=roughness, metallic=metallic, dielectric_ior=1.5))
        for body in ("ShoulderRCouplingKey", "ShoulderLCouplingKey"):
            appearances[body] = dict(name="Dark gunmetal", color=[85, 92, 96], opacity=1,
                                     pbr=dict(roughness=0.45, metallic=0.22, dielectric_ior=1.5))

        with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=2) as overlay:
            overlay.writestr("document.json", json.dumps(document, ensure_ascii=False, separators=(",", ":")))
            for name in archive.namelist():
                if name == "document.json" or name.startswith(("cache/", "preview/")):
                    continue
                with archive.open(name) as original, overlay.open(name, "w") as copy:
                    shutil.copyfileobj(original, copy)
            for name, payload in replacement_blobs.items():
                overlay.writestr(name, payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--parts", type=Path, default=Path(__file__).resolve().parent / "parts")
    parser.add_argument("--source-sha256", default=INPUT_SHA256,
                        help="Confirm a separate source archive with the two audited arm inputs")
    args = parser.parse_args()
    apply(args.source, args.output, args.parts, args.source_sha256)


if __name__ == "__main__":
    main()
