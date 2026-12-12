"""Rebind archived motions, tooth geometry and untouched V4 members to V5."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import sys

from merge import CHANGED, DONOR, OUT, V4, WORK, digest, doc, live_names, read, write
from native_proof import EXTERIOR, EXT, MODEL, REVIEW, PACKET
from native_checks import DRIVES, change, grouped, open_measure
from assembly import metric, limit

PITCH = OUT / "solidcraft-220-v4-pitch-motion"
PAIRS = {"L1": ("PitchLPart009", "PitchLPart010"),
         "L2": ("PitchLPart011", "PitchLPart012"),
         "R1": ("PitchRPart009", "PitchRPart010"),
         "R2": ("PitchRPart011", "PitchRPart012")}
GEARS = tuple(n for pair in PAIRS.values() for n in pair)
PIN = read(PITCH / "merge-source-map.json")


def document_binding(source, merged):
    a, b = doc(source), doc(merged)
    old = {f["id"]: f for f in a["features"]}
    new = {f["id"]: f for f in b["features"]}
    assert [f["id"] for f in b["features"] if f["id"] in old] == list(old)
    assert [i for i in old if old[i] != new[i]] == [290]
    assert all(a[k] == b[k] for k in ("components", "occurrences", "appearances", "visibility"))
    assert a["params"] == b["params"][:len(a["params"])]
    assert a["favorites"] == b["favorites"][:len(a["favorites"])]
    assert live_names(a) == live_names(b) and len(live_names(a)) == 546
    with ZipFile(source) as src, ZipFile(merged) as dst:
        names = {v for i, f in old.items() if i != 290 for k, v in f.items() if k.endswith("_blob") and v}
        assert all(src.read(n) == dst.read(n) for n in names)
    if source == EXTERIOR:
        escort, = [f for f in b["features"] if f["name"] == "D | escort the disconnected native pack jackets and sleeves"]
        assert escort["translate"] == ["0", "0", "65 mm - PackEscort"]
        assert set(escort["bodies"]) == {n for n in live_names(a) if n.startswith(("Pack A ", "Pack B "))}
        assert next(p["expr"] for p in b["params"] if p["name"] == "PackEscort") == "65 mm"
    drive = {p["name"]: p["expr"] for p in b["params"] if p["name"] in DRIVES}
    assert len(drive) == 8
    bends = [f["id"] for f in b["features"] if f["type"] == "revolve"
             and f["name"].startswith(("Pack ", "Converter "))]
    assert len(bends) == 24
    return {"source_sha256": digest(source), "candidate_sha256": digest(merged),
            "preserved_original_features": len(old) - 1, "preserved_embedded_payloads": len(names),
            "same_body_ids": 546, "unchanged_geometry_and_pose_bodies": 546 - len(CHANGED),
            "change_targets": sorted(CHANGED), "default_drive_controls": drive,
            "preserved_corrected_wire_revolves": bends,
            "retained_visibility_and_colors": True}


def pitch_binding(model, label):
    sys.path.insert(0, str(PITCH))
    from binding import signatures
    d = doc(model)
    features = {n: f for f in d["features"] for n in f.get("body_names", [])}
    observed = signatures(model, GEARS)
    expected = PIN["body_signatures"]
    assert all(observed[n] == expected[n] for n in GEARS)
    reports = {}
    for group, names in PIN["body_dependencies_by_scope"].items():
        changed = []
        for n in names:
            if n in CHANGED and label == "V5":
                changed.append(n)
                continue
            signature = signatures(model, [n]).get(n)
            if signature != expected[n]:
                changed.append(n)
        reports[group] = changed
    assert not reports["engaged_gears"]
    return {"archive_sha256": digest(model),
            "embedded_gear_map": {k: {n: {"feature": features[n]["id"],
                                          "component": features[n]["component"],
                                          **observed[n]} for n in pair} for k, pair in PAIRS.items()},
            "changed_support_or_WS_fingerprints_vs_V3": reports}


def native_pitch():
    motion = read(PITCH / "motion.json")["pairs"]
    conclusions = {}
    from native_check import classifications
    from motion import Pair
    with ZipFile(MODEL) as archive:
        for key, names in PAIRS.items():
            pair = Pair(key, PIN["engaged_operands"], archive)
            source = read(PITCH / f"native-{key}.json")
            with grouped(MODEL, "pitch-" + key, names) as sc:
                initial = open_measure(sc, names)
                assert initial == source["neutral"]["metrics"]
                checks = []
                controls = set()
                for ws in ("mixed_WS_-90", "mixed_WS_+90"):
                    state = source[ws]["controls"]
                    values = {k: f"{v:.15g} deg" for k, v in state.items()}
                    controls.update(values)
                    change(sc, values)
                    got = metric(sc, names)
                    assert got == source[ws]["metrics"]
                    phase = state[f"Pitch{key[0]}Input"]
                    classes = classifications(sc, names, pair.pose(phase))
                    checks.append({"controls": values, "point_checks": classes, "native_metrics": got})
                change(sc, {k: "0 deg" for k in controls})
                assert metric(sc, names) == initial
            conclusions[key] = {"limits": motion[key]["modeled_tolerance"], "mixed_readback": checks,
                                "return_restored": True}
    return conclusions


def ws_certificates():
    from binding import signatures
    meshes = ("InstalledPiece181", "InstalledPiece326")
    shells = ("InstalledPiece291", "InstalledPiece292")
    full = signatures(MODEL, (*meshes, *shells))
    donor = signatures(DONOR, (*meshes, *shells))
    assert all(full[n] == donor[n] for n in (*meshes, *shells))
    rows = []
    for i in range(30):
        path = DONOR.parent / "receipts" / f"gear-planar-{i:02}.json"
        r = read(path)
        assert r["certified"] and not r["unresolved_intervals"]
        rows.append({"sector": i, "input_sha256": digest(path), "cells": len(r["tooth_intervals"]),
                     "span_deg": r["world_span_deg"], "minimum_lower_mm": r["lower_mm"]})
    assert sum(r["cells"] for r in rows) == 3840
    write(WORK / "ws-certificate-binding.json", {
        "candidate_sha256": digest(MODEL), "donor_sha256": digest(DONOR),
        "identical_signature_by_body": full, "gear_sectors": rows,
        "minimum_gear_bound_mm": min(r["minimum_lower_mm"] for r in rows),
    })


if __name__ == "__main__":
    limit(2350)
    doc_report = {"review": document_binding(REVIEW, MODEL), "exterior": document_binding(EXTERIOR, EXT)}
    write(WORK / "document-binding.json", doc_report)
    bindings = {label: pitch_binding(model, label) for label, model in (("V4", REVIEW), ("V5", MODEL))}
    write(WORK / "pitch-binding.json", bindings)
    ws_certificates()
    bindings["native_mixed_witnesses"] = native_pitch()
    write(WORK / "pitch-binding.json", bindings)
