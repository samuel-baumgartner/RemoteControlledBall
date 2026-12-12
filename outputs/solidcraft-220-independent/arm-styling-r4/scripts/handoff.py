"""Compose the matched CAD comparison and verify the exact R4 deliverables."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from PIL import Image, ImageDraw

R3_SCRIPTS = Path(__file__).resolve().parents[2] / "arm-styling-r3" / "scripts"
sys.path.insert(0, str(R3_SCRIPTS))
from compare import INK, PAPER, font, profile
from overlay import INPUT_SHA256, PARTS
from verify import (compare_documents, digest, load_cache, prior_mechanical_evidence,
                    read_json, state_payloads, verify_reopen)

R3_SHA256 = "f137a8998faf16a4ad4543507e69b457b7049a1a7f6f2f8c0a5dd46a1186ec45"


def compare_png(scratch, output):
    margin, gap = 24, 16
    panel_w, panel_h = 660, 630
    sub_w, sub_h = (panel_w - gap) // 2, 365
    canvas = Image.new("RGB", (2 * margin + 2 * panel_w + gap, 1175), PAPER)
    pen = ImageDraw.Draw(canvas)
    pen.text((margin, 19), "Ø220 arm case", font=font(40, "-Bold"), fill=INK)
    reference = read_json(scratch / "profiles-r3.json")
    for rev, label, x in (("r3", "R3 · slim", margin),
                          ("r4", "R4 · continuous rails", margin + panel_w + gap)):
        pen.text((x, 79), label, font=font(24, "-Bold"), fill=INK)
        with Image.open(scratch / f"detail-{rev}.png") as rendered:
            if rendered.size != (950, 690):
                raise ValueError(f"Unexpected source render dimensions: {rendered.size}")
            canvas.paste(rendered.convert("RGB").crop((140, 0, 800, panel_h)), (x, 113))
        profiles = read_json(scratch / f"profiles-{rev}.json")
        for j, (view, caption) in enumerate((("side", "Case 115 · side"),
                                             ("terminal", "Case 115 · terminal front"))):
            left = x + j * (sub_w + gap)
            pen.text((left, 763), caption, font=font(17, "-Bold"), fill=INK)
            canvas.paste(profile(profiles[view], reference[view], sub_w, sub_h), (left, 792))
    canvas.save(output, optimize=True)


def compare_prior_document(prior, candidate, construction):
    old = json.loads(prior.read("document.json"))
    new = json.loads(candidate.read("document.json"))
    normalized = deepcopy(new)
    normalized["name"] = old["name"]
    old_features = {row["id"]: row for row in old["features"]}
    new_features = {row["id"]: row for row in normalized["features"]}
    differences = {}
    for name, (key, _, _) in PARTS.items():
        r3, r4 = old_features[key], new_features[key]
        old_blob, new_blob = r3["step_blob"], r4["step_blob"]
        old_hash, new_hash = digest(prior.read(old_blob)), digest(candidate.read(new_blob))
        case = construction["cases"][name[-3:]]
        if old_hash != case["source_r3_step_sha256"] or new_hash != case["step_sha256"]:
            raise ValueError(f"Unexpected R3 or R4 STEP payload for {name}")
        differences[name] = {"r3_blob": old_blob, "r4_blob": new_blob,
                             "r3_sha256": old_hash, "r4_sha256": new_hash}
        r4["step_blob"] = old_blob
        r4["components"][0]["items"] = r3["components"][0]["items"]
    if old != normalized:
        raise ValueError("R3 and R4 differ beyond the internal document name and the two STEP references")
    old_blobs = {v for v in prior.namelist() if v.startswith("blobs/")}
    new_blobs = {v for v in candidate.namelist() if v.startswith("blobs/")}
    if (old_blobs - new_blobs != {row["r3_blob"] for row in differences.values()}
            or new_blobs - old_blobs != {row["r4_blob"] for row in differences.values()}
            or any(prior.read(v) != candidate.read(v) for v in old_blobs & new_blobs)):
        raise ValueError("Unexpected R3-to-R4 blob differences")
    return {"arms": differences, "material_appearance_pose_and_motion_definitions_equal": True}


def render_receipt(scratch):
    detail, orthographic = {}, {}
    for rev in ("r3", "r4"):
        row = read_json(scratch / f"detail-{rev}.json")
        resolved = row["preflight"]["resolved"]
        log = (scratch / f"render-{rev}.log").read_text()
        adapter = re.search(r"gpu-path adapter: (.+)", log)
        png = digest((scratch / f"detail-{rev}.png").read_bytes())
        if resolved["executor"] != "gpu-path" or not adapter or "(DiscreteGpu)" not in adapter[1]:
            raise ValueError(f"{rev} did not render with a discrete GPU")
        if png != row["export"]["frame"]["png_sha256"]:
            raise ValueError(f"{rev} render PNG checksum mismatch")
        detail[rev] = {**resolved, "camera": row["camera"], "adapter": adapter[1], "png_sha256": png}
        orthographic[rev] = {name: {k: p[k] for k in ("view", "scale", "status")}
                             for name, p in read_json(scratch / f"profiles-{rev}.json").items()}
    if any(detail["r3"][key] != detail["r4"][key] for key in ("width", "height", "camera")):
        raise ValueError("Rendered cameras or image scales differ")
    for view, info in orthographic["r3"].items():
        if any(info[k] != orthographic["r4"][view][k] for k in ("view", "scale")):
            raise ValueError("Orthographic scales or directions differ")
    return {"installed_arm_oblique": detail, "orthographic_profiles": orthographic}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("prior", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    r2_receipt_path = args.source.with_name("verification.json")
    r3_receipt_path = args.prior.with_name("verification.json")
    r2_receipt = read_json(r2_receipt_path)
    r3_receipt = read_json(r3_receipt_path)
    for path, receipt, expected in ((args.source, r2_receipt, INPUT_SHA256),
                                    (args.prior, r3_receipt, R3_SHA256)):
        if digest(path.read_bytes()) != expected or receipt["archive_sha256"] != expected:
            raise ValueError(f"Input differs from its published receipt: {path}")
    construction = read_json(args.scratch / "construction.json")
    for case in construction["cases"].values():
        volumes = case["volume_mm3"]
        change = case["r3_to_r4_boolean_difference"]
        net = volumes["r4"] - volumes["r3"]
        split_net = change["material_restored_vs_r3_mm3"] - change["material_removed_vs_r3_mm3"]
        change["whole_case_net_volume_change_mm3"] = net
        change["whole_vs_split_volume_integration_residual_mm3"] = net - split_net
        change["volume_basis"] = "OCCT B-rep volume estimates on trimmed spline faces"
    reopen = verify_reopen(args.scratch / "bench-open.log")
    save = read_json(args.scratch / "save.json")
    with ZipFile(args.source) as r2, ZipFile(args.prior) as r3, ZipFile(args.candidate) as r4:
        diff_r2 = compare_documents(r2, r4, args.candidate, construction)
        for values in diff_r2["arms"].values():
            for key in list(values):
                if key.endswith("_r3"):
                    values[key.replace("_r3", "_r4")] = values.pop(key)
        diff_r3 = compare_prior_document(r3, r4, construction)
        saved, payload = load_cache(r4)
        before_states = [state_payloads(*load_cache(bundle)) for bundle in (r2, r3)]
        after_states = state_payloads(saved, payload)
        if any(cache != after_states for cache in before_states):
            raise ValueError("Non-case evaluated body payloads differ")
        names = {row["name"] for row in saved["model"]["model_bodies"]}
        if names != set(r2_receipt["cache_reopen"]["cached_body_names"]) or len(names) != 21:
            raise ValueError(f"Unexpected delivered body names: {names}")
        feature_states = len(saved["model"]["states"])
        if (not saved["app"].startswith("0.51.2") or feature_states != reopen["parse"]["features"]
                or save["model"]["body_count"] != len(names)
                or save["save"]["bytes"] != args.candidate.stat().st_size):
            raise ValueError("Incomplete SolidCraft save")
        cache = {"status": "complete", "members": ["cache/model.json", "cache/bodies.bin"],
                 "app": saved["app"], "build": saved["build"], "format": saved["format"],
                 "manifest_sha256": digest(r4.read("cache/model.json")),
                 "geometry_payload_sha256": saved["payload"],
                 "geometry_payload_matches_manifest": True, "geometry_payload_bytes": len(payload),
                 "cached_body_names": sorted(names), "cached_feature_states": feature_states,
                 "non_case_states_byte_identical_to_r2_and_r3": len(after_states),
                 "save": save["save"], "reopen": reopen}
    comparison = args.candidate.with_name("before-after.png")
    render = render_receipt(args.scratch)
    compare_png(args.scratch, comparison)
    render["comparison_sha256"] = digest(comparison.read_bytes())
    render["same_original_document_materials"] = True
    report = {
        "archive_sha256": digest(args.candidate.read_bytes()), "archive_bytes": args.candidate.stat().st_size,
        "input_r2_archive_sha256": INPUT_SHA256,
        "input_r3_archive_sha256": R3_SHA256,
        "input_r2_verification_sha256": digest(r2_receipt_path.read_bytes()),
        "input_r3_verification_sha256": digest(r3_receipt_path.read_bytes()),
        "construction": construction, "cache": cache, "document_vs_r2": diff_r2, "document_vs_r3": diff_r3,
        "render": render, "mechanical_scope": prior_mechanical_evidence(args.source, r2_receipt),
    }
    args.candidate.with_name("verification.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
