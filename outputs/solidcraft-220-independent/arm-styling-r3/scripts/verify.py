"""Verify the exact delivered SolidCraft archive and assemble its receipt."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import re
from pathlib import Path
from zipfile import ZipFile

from overlay import INPUT_SHA256, PARTS

ESSENTIAL = {*PARTS, "InstalledPiece291", "InstalledPiece292",
             "ShoulderRCouplingKey", "ShoulderLCouplingKey"}


def digest(data):
    return sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def load_cache(archive):
    cache = json.loads(archive.read("cache/model.json"))
    body_bytes = archive.read("cache/bodies.bin")
    if digest(body_bytes) != cache["payload"]:
        raise ValueError("Saved geometry payload checksum differs from the cache manifest")
    return cache, body_bytes


def state_payloads(cache, payload):
    result = {}
    for row in cache["model"]["model_bodies"]:
        name = row["name"]
        if name in PARTS:
            continue
        slices = []
        for index in cache["bodies"][row["body"]]:
            start, size = cache["slices"][index]
            slices.append(digest(payload[start:start + size]))
        result[(name, row["depth"], row["feature"])] = slices
    return result


def compare_documents(old_archive, new_archive, path, construction):
    old = json.loads(old_archive.read("document.json"))
    new = json.loads(new_archive.read("document.json"))
    normalized = deepcopy(new)
    normalized["name"] = old["name"]
    new_index = {f["id"]: f for f in normalized["features"]}
    old_index = {f["id"]: f for f in old["features"]}
    changed = {}
    for body, (index, filename, original_sha) in PARTS.items():
        suffix = body[-3:]
        f, source = new_index[index], old_index[index]
        step = path.parent.joinpath("parts", filename).read_bytes()
        old_blob, new_blob = source["step_blob"], f["step_blob"]
        if (digest(old_archive.read(old_blob)) != original_sha or new_archive.read(new_blob) != step
                or construction["cases"][suffix]["step_sha256"] != digest(step)):
            raise ValueError(f"Unexpected cached/installed STEP for {body}")
        changed[body] = {"archive_blob_r2": old_blob, "sha256_r2": original_sha,
                         "archive_blob_r3": new_blob, "sha256_r3": digest(step),
                         "feature_id": index, "step_entity_r3": f["components"][0]["items"]}
        f["step_blob"] = old_blob
        f["components"][0]["items"] = source["components"][0]["items"]
    if old != normalized:
        changed_keys = [key for key in old.keys() | normalized.keys()
                        if old.get(key) != normalized.get(key)]
        raise ValueError(f"Unexpected document changes in {changed_keys}")
    old_blobs = {blob for blob in old_archive.namelist() if blob.startswith("blobs/")}
    new_blobs = {blob for blob in new_archive.namelist() if blob.startswith("blobs/")}
    if old_blobs - new_blobs != {row["archive_blob_r2"] for row in changed.values()}:
        raise ValueError("Unexpected source blob removal")
    if new_blobs - old_blobs != {row["archive_blob_r3"] for row in changed.values()}:
        raise ValueError("Unexpected replacement blob addition")
    common = sorted(old_blobs & new_blobs)
    if any(old_archive.read(blob) != new_archive.read(blob) for blob in common):
        raise ValueError("A non-case blob changed")
    return {"only_document_changes": ["name", "two case STEP references and their root entity IDs"],
            "motion_features_preserved": sum(f["type"] == "move" for f in old["features"]),
            "occurrences_parameters_import_transforms_and_appearances_exact": True,
            "non_case_import_blobs_byte_identical": common, "arms": changed}


def verify_reopen(path):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.startswith("{")]
    by_step = {r["step"]: r for r in rows}
    if not by_step["parse"]["saved_model"] or not by_step["evaluate"]["adopted"]:
        raise ValueError("SolidCraft declined the saved model cache")
    if by_step["evaluate"]["recomputed"] != 0 or by_step["mesh"]["bodies"] != 21:
        raise ValueError(f"Unexpected recompute/body count: {by_step}")
    failures = [row for row in rows if row.get("error")]
    if failures:
        raise ValueError(f"Reopen had feature errors: {failures}")
    return {k: by_step[k] for k in ("read", "parse", "evaluate", "mesh")}


def prior_mechanical_evidence(source, r2_receipt):
    evidence = source.parent.parent / "work" / "receipts"
    filename = evidence / "x13-correction-native-r2.json"
    original = read_json(filename)
    compatibility = r2_receipt["downstream_compatibility"]
    if original["candidate_sha256"] != compatibility["archive_sha256"]:
        raise ValueError("Mechanical evidence is for a different original full-ball candidate")
    if any(not row["step_bytes_identical"] or not row["import_feature_equal"]
           for row in compatibility["arms"].values()):
        raise ValueError("R2 provenance does not permit carrying forward the arm fits")
    motion = {}
    for name in ("Motion | Right Pitch", "Motion | Left Pitch"):
        result = original["operating"][name]
        motion[name] = {
            "max_rotor_or_pinion_centroid_error_mm": result["max_rotor_or_pinion_centroid_error_mm"],
            "max_stationary_body_error_mm": max(result["stationary_body_errors_mm"].values()),
            "checked_neighbor_pairs": len(result["mesh_and_neighbor_pairs"]),
            "max_checked_overlap_mm3": max(p["volume_mm3"] for p in result["mesh_and_neighbor_pairs"]),
        }
    service = {}
    for name, result in original["service"].items():
        if name.startswith("WS withdrawal ") and result.get("pairs"):
            service[name] = {"checked_pairs": len(result["pairs"]),
                             "max_checked_overlap_mm3": max(p["volume_mm3"] for p in result["pairs"])}
    return {
        "no_new_interference_from_the_two_case_changes": True,
        "basis": "Each replacement is a strict subset of its R2 case at identical inherited rigid transforms. Existing bore and pad faces were retained.",
        "source_candidate_compatibility": compatibility,
        "prior_file": filename.name, "prior_file_sha256": digest(filename.read_bytes()),
        "prior_checked_pitch_peers": motion, "prior_checked_service_peers": service,
        "full_ball_rebuilt_or_motion_reswept": False,
        "load_and_print_qualified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source_receipt = read_json(args.source.with_name("verification.json"))
    if digest(args.source.read_bytes()) != INPUT_SHA256 or source_receipt["archive_sha256"] != INPUT_SHA256:
        raise ValueError("R2 archive and R2 verification record disagree")
    construction = read_json(args.scratch / "construction.json")
    save = read_json(args.scratch / "save.json")
    reopen = verify_reopen(args.scratch / "bench-open.log")
    with ZipFile(args.source) as r2, ZipFile(args.archive) as r3:
        doc = compare_documents(r2, r3, args.archive, construction)
        before, old_bytes = load_cache(r2)
        after, new_bytes = load_cache(r3)
        old_states = state_payloads(before, old_bytes)
        new_states = state_payloads(after, new_bytes)
        if old_states != new_states:
            changed_states = [str(key) for key in old_states.keys() | new_states.keys()
                              if old_states.get(key) != new_states.get(key)]
            raise ValueError(f"Evaluated non-case body slice differs: {changed_states}")
        names = {row["name"] for row in after["model"]["model_bodies"]}
        if names != set(source_receipt["cache_reopen"]["cached_body_names"]) or len(names) != 21 or not ESSENTIAL <= names:
            raise ValueError(f"Wrong cache body set: {names}")
        cached_states = len(after["model"]["states"])
        if cached_states != reopen["parse"]["features"] or save["model"]["body_count"] != len(names):
            raise ValueError("The save is missing evaluated features or bodies")
        cache_info = {"format": after["format"], "app": after["app"], "build": after["build"],
                      "status": "complete", "cached_feature_states": cached_states,
                      "members": ["cache/model.json", "cache/bodies.bin"],
                      "manifest_sha256": digest(r3.read("cache/model.json")),
                      "geometry_payload_sha256": after["payload"],
                      "geometry_payload_matches_manifest": True, "geometry_payload_bytes": len(new_bytes),
                      "cached_body_names": sorted(names), "identical_non_case_body_states": len(old_states),
                      "save": save["save"], "reopen": reopen}
    if save["save"]["bytes"] != args.archive.stat().st_size:
        raise ValueError(f"Saved archive size differs from the native save result: {save['save']}")
    renders = {f"{view}_{rev}": read_json(args.scratch / f"{view}-{rev}.json")
               for view in ("detail", "profiles") for rev in ("r2", "r3")}
    detail = {}
    for rev in ("r2", "r3"):
        row = renders[f"detail_{rev}"]
        if row["preflight"]["resolved"]["executor"] != "gpu-path":
            raise ValueError("Detail render did not use the GPU pipeline")
        log = args.scratch.joinpath(f"render-{rev}.log").read_text()
        adapter = re.search(r"gpu-path adapter: (.+)", log)
        if not adapter or "(DiscreteGpu)" not in adapter[1]:
            raise ValueError("The renderer did not report a discrete GPU")
        detail[rev] = {**row["preflight"]["resolved"], "camera": row["camera"], "adapter": adapter[1],
                       "png_sha256": digest(args.scratch.joinpath(f"detail-{rev}.png").read_bytes())}
    if detail["r2"]["camera"] != detail["r3"]["camera"]:
        raise ValueError("Comparison cameras differ")
    orthos = {rev: {name: {k: info[k] for k in ("view", "scale", "status")}
                    for name, info in renders[f"profiles_{rev}"].items()} for rev in ("r2", "r3")}
    for name in orthos["r2"]:
        if orthos["r2"][name]["view"] != orthos["r3"][name]["view"] or orthos["r2"][name]["scale"] != orthos["r3"][name]["scale"]:
            raise ValueError("Orthographic scale or direction differs")

    report = {"source_archive_sha256": INPUT_SHA256,
              "source_r2_verification_sha256": digest(args.source.with_name("verification.json").read_bytes()),
              "archive_sha256": digest(args.archive.read_bytes()), "archive_bytes": args.archive.stat().st_size,
              "cache": cache_info, "document": doc, "construction": construction,
              "render": {"detail": detail, "orthographic_profiles": orthos,
                         "comparison_sha256": digest(args.archive.with_name("before-after.png").read_bytes())},
              "mechanical_scope": prior_mechanical_evidence(args.source, source_receipt)}
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
