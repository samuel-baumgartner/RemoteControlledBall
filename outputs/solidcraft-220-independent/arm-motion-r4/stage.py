"""Build the private full x13 verification input and prove the two-case delta."""
from copy import deepcopy
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent
INDEPENDENT = OUT.parent
R4 = INDEPENDENT / "arm-styling-r4"
BASE = Path(os.environ.get("RCBALL_MOTION_BASE",
    INDEPENDENT / "work/staging/Ø220-Ball.x13-repacked-sculpted-r5.sc")).resolve()
BASE_SHA = "007b2cc4285d3c40ad3285cc1f8765b468482d9c884ff3dc4610a00e063170e4"
PREVIEW_SHA = "87cb9ebcbaa3578e2210e9b773673413b1fc6b509305188d97d632347dc865cd"
sys.dont_write_bytecode = True
sys.path.insert(0, str(INDEPENDENT / "arm-styling-r3/scripts"))
from overlay import PARTS, apply


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def document(archive):
    return json.loads(archive.read("document.json"))


def write(path, data):
    temporary = path.with_suffix(".writing")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    temporary.replace(path)


def stage(scratch):
    preview = R4 / "Ø220-Arm-clean.cached.sc"
    published_path = R4 / "verification.json"
    published = json.loads(published_path.read_text())
    assert digest(preview) == PREVIEW_SHA == published["archive_sha256"]
    full = scratch / "arm-r4-full.sc"
    if not full.exists():
        apply(BASE, full, R4 / "parts", BASE_SHA)
    report = {"base": {"path": str(BASE), "sha256": BASE_SHA,
                      "selection": "Newest readable full checkpoint in the independent staging tree at input lock."},
              "r4_preview": {"sha256": PREVIEW_SHA, "receipt_sha256": digest(published_path)},
              "candidate": {"scratch_path": str(full), "sha256": digest(full)}, "cases": {}}
    with ZipFile(BASE) as base, ZipFile(full) as candidate, ZipFile(preview) as handoff:
        manifest = json.loads(handoff.read("cache/model.json"))
        payload_sha = sha256(handoff.read("cache/bodies.bin")).hexdigest()
        assert payload_sha == manifest["payload"] == published["cache"]["geometry_payload_sha256"]
        assert len({row["name"] for row in manifest["model"]["model_bodies"]}) == 21
        report["r4_preview"].update(cache_bodies=21, cache_payload_sha256=payload_sha)
        source, overlaid, partial = map(document, (base, candidate, handoff))
        normalized = deepcopy(overlaid)
        old, new, hand = ({f["id"]: f for f in doc["features"]} for doc in (source, normalized, partial))
        removed, added = set(), set()
        for name, (fid, filename, r2sha) in PARTS.items():
            original, replacement, delivered = old[fid], new[fid], hand[fid]
            before, after = original["step_blob"], replacement["step_blob"]
            public_case = published["construction"]["cases"][name[-3:]]
            assert original["component"] == delivered["component"]
            assert original["components"][0]["transform"] == delivered["components"][0]["transform"]
            assert sha256(base.read(before)).hexdigest() == r2sha == public_case["source_r2_step_sha256"]
            payload = candidate.read(after)
            assert payload == handoff.read(delivered["step_blob"]) == (R4 / "parts" / filename).read_bytes()
            assert sha256(payload).hexdigest() == public_case["step_sha256"]
            assert replacement["components"][0]["items"] == delivered["components"][0]["items"]
            assert public_case["step_outward_volume_mm3"] == 0
            report["cases"][name] = {"feature": fid, "base_sha256": r2sha,
                                     "r4_sha256": public_case["step_sha256"],
                                     "outward_volume_vs_r2_mm3": public_case["step_outward_volume_mm3"]}
            replacement["step_blob"] = before
            replacement["components"][0]["items"] = original["components"][0]["items"]
            removed.add(before)
            added.add(after)
        assert source == normalized
        original_members, resulting_members = set(base.namelist()), set(candidate.namelist())
        disposable = {n for n in original_members if n.startswith(("cache/", "preview/"))}
        assert original_members - resulting_members == removed | disposable
        assert resulting_members - original_members == added
        unchanged = original_members & resulting_members - {"document.json"}
        assert all(base.read(n) == candidate.read(n) for n in unchanged)
        assert all(not n.startswith(("cache/", "preview/")) for n in resulting_members)
        report["archive_guard"] = {"unchanged_member_count": len(unchanged),
                                   "features": len(source["features"]), "discarded_cache_members": sorted(disposable),
                                   "document_equal_after_reverting_two_payload_references": True}
    write(OUT / "archive.json", report)
    return full


if __name__ == "__main__":
    print(stage(Path(sys.argv[1])))
