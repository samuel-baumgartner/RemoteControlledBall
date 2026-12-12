"""Overlay only the two verified R3 arm STEP files on the pinned R2 preview."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import shutil
from zipfile import ZIP_DEFLATED, ZipFile


INPUT_SHA256 = "e8d5b93c77c876543c2d838efba0b03ba48c6d9e9e1a990c66bf3aba5c622137"
PARTS = {
    "InstalledPiece115": (963, "GArmR.step",
                          "c22467544f7af089d47e4436012ae026efe4acfdc77e9bcdf949f0d7d5f54b59"),
    "InstalledPiece140": (1035, "GArmL.step",
                          "056738b27c9bed83811cc428e639c66fa4c7873a075dc71acdcd78c78cdac26d"),
}
def apply(source, output, parts, expected_source_sha=INPUT_SHA256):
    with source.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != expected_source_sha:
            raise ValueError("Source assembly checksum does not match the expected SHA-256")
    replacement_blobs = {}
    with ZipFile(source) as archive:
        document = json.loads(archive.read("document.json"))
        feature_by_id = {feature["id"]: feature for feature in document["features"]}
        replaced_blobs = set()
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
            replaced_blobs.add(feature["step_blob"])
            feature["step_blob"] = blob
            component["items"] = [int(manifolds[0])]
            replacement_blobs[blob] = payload

        with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=2) as overlay:
            overlay.writestr("document.json", json.dumps(document, ensure_ascii=False, separators=(",", ":")))
            for name in archive.namelist():
                if name in replaced_blobs or name == "document.json" or name.startswith(("cache/", "preview/")):
                    continue
                with archive.open(name) as original, overlay.open(name, "w") as copy:
                    shutil.copyfileobj(original, copy)
            for name, payload in replacement_blobs.items():
                overlay.writestr(name, payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--parts", type=Path, default=Path(__file__).resolve().parents[1] / "parts")
    args = parser.parse_args()
    apply(args.source, args.output, args.parts)


if __name__ == "__main__":
    main()
