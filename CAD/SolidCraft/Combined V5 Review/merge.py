"""Transplant the sealed WS operation records onto the wired V4 world operands."""
from copy import deepcopy
from pathlib import Path
import re
import sys

OWN = Path(__file__).resolve().parent
OUT = OWN.parent
V4 = OUT / "solidcraft-220-v4-combined-service"
WS = OUT / "solidcraft-220-v4-ws-clearance"
DONOR = WS / "Ø220-V4-WS-CLEARANCE-SCOPE.sc"
REVIEW = V4 / "Ø220-Combined-V4-REVIEW.sc"
EXTERIOR = V4 / "Ø220-Combined-V4-EXTERIOR.sc"
sys.path.insert(0, str(V4))
from assembly import FRAME, WORK, add_move, digest, doc, imports, live_names, pack, read, write

TARGETS = {
    753: (FRAME, 290, 288),
    641: ("InstalledPiece327", 254, 252),
    1090: ("InstalledV79V78BatterySaddle", 1269, 1267),
    901: ("BatteryMountScrew", 486, 484),
}
CHANGED = {row[0] for row in TARGETS.values()}
SOURCE_IDS = range(1693, 1722)
PARAMETERS = ("WSFrameReliefFloor", "WSBatteryScrewY", "WSBatteryScrewZ")
FIRST_ID = 20000
MOVES = (1495, 1496, 1497, 1514)


def build(source, target, pose, stage=None, frame_archive=None):
    d, donor = doc(source), doc(DONOR)
    original = doc(source)
    recipe = read(WS / "source-id-merge-map.json")
    assert digest(DONOR) == recipe["native_scope"]["sha256"]
    edits = imports(d)
    donor_features = {f["id"]: f for f in donor["features"]}
    base_features = {f["id"]: f for f in d["features"]}
    for object_id, (name, fid, cid) in TARGETS.items():
        map_row, = (r for r in recipe["operations"] if r["source_object_id"] == object_id)
        assert (name, fid, cid) == (map_row["stable_body"], map_row["native_feature_id"],
                                   map_row["native_component_id"])
        assert (edits[name]["id"], edits[name]["component"]) == (fid, cid)
        occurrence, = (r for r in d["occurrences"] if r["component"] == cid)
        ws_occurrence, = (r for r in donor["occurrences"] if r["component"] == cid)
        assert occurrence == ws_occurrence
    for fid in MOVES:
        assert donor_features[fid] == base_features[fid]
    assert d["next_id"] < FIRST_ID
    first_dim = max(int(m.group(1)) for p in d["params"]
                    if (m := re.fullmatch(r"d(\d+)", p["name"]))) + FIRST_ID
    mapping = {}
    added = []
    dim = first_dim
    imported_frame = None
    if frame_archive:
        # Preserve the native identity across the exact OCCT transfer. SMLib's
        # full-body Boolean rejects three pre-existing edge coincidences.
        carrier = imports(doc(frame_archive))[FRAME]
        original_frame = edits[FRAME]
        imported_frame = {**carrier, "id": original_frame["id"], "component": original_frame["component"]}
        d["features"][d["features"].index(original_frame)] = imported_frame
    for source_id in SOURCE_IDS:
        if imported_frame and source_id <= 1704:
            continue
        feature = deepcopy(donor_features[source_id])
        feature["id"] = FIRST_ID + len(added)
        mapping[source_id] = feature["id"]
        if "param_names" in feature:
            size = len(feature["param_names"])
            feature["param_names"] = [f"d{j}" for j in range(dim, dim + size)]
            dim += size
        added.append(feature)
    # The installed V4 frame, saddle and screw are the machining stock.
    # Donor features 1691/1692 crop the V3 frame for proof and are excluded.
    start = next(i for i, feature in enumerate(d["features"]) if feature["id"] == min(MOVES))
    d["features"][start:start] = added
    d["next_id"] = FIRST_ID + len(added)
    controls = {p["name"]: p for p in donor["params"]}
    for name in PARAMETERS[1:] if imported_frame else PARAMETERS:
        assert name not in {p["name"] for p in d["params"]}
        d["params"].append(controls[name])
        d["favorites"].append(name)
    escort_feature = None
    if source == EXTERIOR:
        # The V4 external route was generated at the 65 mm station. Bind its
        # rigid jacket parts to the same editable travel as the pack and holder.
        members = {n for n in live_names(d) if n.startswith(("Pack A ", "Pack B "))}
        assert len(members) == 26
        add_move(d, members, "D | escort the disconnected native pack jackets and sleeves",
                 (0, 0, "65 mm - PackEscort"))
        escort_feature = d["features"][-1]
    if stage:
        for name, expression in stage.items():
            next(p for p in d["params"] if p["name"] == name)["expr"] = expression
    d["name"] = "Ø220 Combined V5 — wired and WS (" + pose + ")"
    d["metadata"]["com.rcball.combined.v5"] = {
        "status": "Stage E input stop remains. See proof ledger for covered operating and staged service scope.",
        "wired_parent_sha256": digest(source), "WS_scope_sha256": digest(DONOR),
        "pose": pose, "proof": "proof-ledger.json", "merge": "source-id-merge-map.json",
    }
    assert live_names(d) == live_names(original) and len(live_names(d)) == 546
    assert len({f["id"] for f in d["features"]}) == len(d["features"])
    assert d["appearances"] == original["appearances"] and d["visibility"] == original["visibility"]
    assert d["components"] == original["components"] and d["occurrences"] == original["occurrences"]
    assert len([f for f in d["features"] if f["type"] == "revolve"
                and f["name"].startswith(("Pack ", "Converter "))]) == 24
    pack(target, d, [source, DONOR] + ([frame_archive] if frame_archive else []))
    return {
        "archive_sha256": digest(target), "original_sha256": digest(source),
        "stable_operations": recipe["operations"], "donor_to_merged_feature_ids": mapping,
        "changed_bodies": sorted(CHANGED), "unchanged_bodies": sorted(live_names(original) - CHANGED),
        "installed_imports": {name: edits[name] for name in sorted(CHANGED)},
        "preserved_original_features": len(original["features"]), "added_features": len(added),
        "exact_frame_import": imported_frame,
        "extra_controls": {k: controls[k]["expr"] for k in PARAMETERS if k != "WSFrameReliefFloor" or not imported_frame},
        "pose_controls": stage or {}, "rigid_pack_wire_escort_move": escort_feature,
    }


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    frame = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    for pose, source in (("review", REVIEW), ("exterior", EXTERIOR)):
        path = dest / f"Ø220-Combined-V5-{pose.upper()}.sc"
        write(WORK / f"merge-{pose}.json", build(source, path, pose, frame_archive=frame))
