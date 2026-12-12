"""Bind unchanged A–H and bay stage recipes to the candidate and its source receipts."""
from hashlib import sha256
from pathlib import Path
import json
import sys
from zipfile import ZipFile

from native_geometry import HERE, staged_plan
from integrate import digest, doc, read, write

BASE = HERE.parent / "solidcraft-220-ball-integrated"
MINI = HERE.parent / "solidcraft-220-close-mini560-service"
FILES = ("left-hand-occt", "left-anchor-escort", "mini560-connected-repark",
         "ws-housing-pocket-trial", "whole-traversal-33-mm", "selected-service-positive-controls")


def key(data):
    return sha256(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode()).hexdigest()


def bind(candidate, destination):
    baseline = BASE / "internal/Ø220-Ball.sc"
    before, after = doc(baseline), doc(candidate)
    sources = {f["id"]:f for f in before["features"]}
    features = {f["id"]:f for f in after["features"]}
    assert all(features.get(k) == v for k,v in sources.items())
    prior_params = {r["name"]:r for r in before["params"]}
    current_params = {r["name"]:r for r in after["params"]}
    assert prior_params == {n:current_params[n] for n in prior_params}
    assert before["components"] == after["components"]
    assert before["occurrences"] == after["occurrences"]
    assert before["visibility"] == after["visibility"]
    assert before["appearances"] == after["appearances"]
    with ZipFile(baseline) as old, ZipFile(candidate) as current:
        blobs = {v for f in sources.values() for k,v in f.items() if k.endswith("_blob") and v}
        for name in blobs:
            assert sha256(old.read(name)).hexdigest() == sha256(current.read(name)).hexdigest() == Path(name).stem
    table = before["configs"]
    table_now = after["configs"]
    assert table_now["columns"][:len(table["columns"])] == table["columns"]
    assert all({**n,"cells":n["cells"][:len(table["columns"])]}==p for p,n in zip(
        table["rows"],table_now["rows"],strict=True))
    assert [r["name"] for r in table_now["rows"]] == ["Operating","Service","Service with tilted pack"]
    assert "Mini560PCBLength" not in current_params
    assert (features[1446]["length"],features[1446]["width"]) == ("33","18")
    assert features[31801]["length"] == "33"
    assert not any("29 mm captive spacer" in str(r) for r in features.values())
    src33 = MINI/"Ø220-V6-Mini560-33-Service-SCOPE.sc"
    mini_map = read(MINI/"source-id-patch-map.json")["33"]
    assert digest(src33) == mini_map["scope_sha256"]
    assert all(features[f["id"]]==f for f in mini_map["append_features_in_order"] if 29001<=f["id"]<=29022)
    parity = read(BASE/"receipts/geometry-control-parity.json")
    lengths = parity["wire_rebound"]["upstream_battery_centerline_mm"]
    assert all(abs(v-80.)<1e-8 for row in lengths.values() for v in row.values())
    assert parity["wire_rebound"]["correction_arcs"] == 24

    stage_rows = {}
    pinned = read(BASE/"receipts/whole-traversal-33-mm.json")
    for letter,(entry,steps,mode) in staged_plan().items():
        source_receipt = BASE/"receipts"/f"service-{letter}.json"
        sealed = read(source_receipt)
        stage_rows[letter] = {
            "configuration":mode,"entry_settings":entry,
            "ordered_steps":[{"label":row["label"],"settings":row["controls"],
                              "moving_bodies":row["moving"]} for row in steps],
            "expected_inverse_settings":[row["controls"] for row in sealed["restore"]],
            "sealed_native_return":sealed["restored_neutral_native_measurements"],
            "source_receipt_sha256":digest(source_receipt),
            "binding":"Complete source placement recipes and dependencies are unchanged. The anchor move is zero or suppressed. Static local hardware edits remove material only and cannot reduce existing rigid-body clearances.",
        }
    assert all(r["sealed_native_return"] for r in stage_rows.values())
    assert all(s["exact_native_match"] for s in pinned["reverse"])
    assert pinned["native_default_restored_exactly"]
    write(destination,{
        "archive_sha256":digest(candidate),"base_sha256":digest(baseline),
        "base_source_feature_count":len(sources),"embedded_blob_count":len(blobs),
        "source_feature_and_motion_fingerprint":key(list(sources.values())),
        "source_parameter_fingerprint":key(before["params"]),
        "source_configs_fingerprint":key(table),
        "source_component_and_occurrence_fingerprint":key([before["components"],before["occurrences"]]),
        "33_mm_source_sha256":digest(src33),"battery_centerlines_mm":lengths,
        "pinned_native_wire_bends":24,"stages":stage_rows,
        "complete_source_traversal_and_reverse_receipt_sha256":digest(BASE/"receipts/whole-traversal-33-mm.json"),
        "other_bindings":{x:digest(BASE/"receipts"/f"{x}.json") for x in FILES},
    })


if __name__=="__main__":
    bind(*(Path(s) for s in sys.argv[1:]))
