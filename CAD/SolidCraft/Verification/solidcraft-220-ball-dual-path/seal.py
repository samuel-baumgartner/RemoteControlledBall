"""Create the proof ledger and maps from inspected final and source archives."""
from hashlib import file_digest
import json
from pathlib import Path
from shutil import copy2
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"solidcraft-220-ball-service-closure"
ROOT=HERE.parents[1]
RECEIPTS = ("reserve-native", "reserve-exact", "reserve-cover", "native-modes", "full-standalone",
            "service-G", "service-H")
HAND = ("HandL-complete-span", "HandL-after-complete-cut", "HandL-staged-sheet-trials")
WIRE = ("Mini560-joint-stations", "Mini560-park-reactions")
PRIOR_RECEIPTS = (
    "HandL-grounding-topology", "HandL-keyed-bridge-trial", "HandL-supported-packet",
    "HandL-anchor-clearance", "native-anchor-exact", "Mini560-B-reserve-installed",
    "Mini560-B-reserve-trial", "Mini560-short-exits", "WS-switch-guides", "stage-controls",
    "source-stage-entry-inventory", "selected-service-positive-controls")
PRIOR_GEOMETRY = (
    "HandLFrameLinkingCurve.brep", "HandLAlternateLinkAfterTrialPocket.brep",
    "HandLKeyedWebInsertTrial.brep", "HandLKeyedWebPocketTrial.brep",
    "Mini560-B-R8-StowTrial.brep", "Mini560-B-R8-TerminalTrial.brep")
ARTIFACTS = (
    "HandLExactSpan.brep", "HandLGuardedSpan.brep", "HandLCompleteGuardedFrameOccupancy.brep",
    "HandLCompleteCutMinusY2JournalStop.brep", "HandLJoinedPanelPositiveXStop.brep",
    "Mini560-rigid-park-support-pads.brep")


def digest(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def doc(p):
    with ZipFile(p) as z:
        return json.loads(z.read("document.json"))


def read(p):
    return json.loads(p.read_text())


def write(p,o):
    p.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")


def copy_receipts(work, names):
    for name in names:
        copy2(work/f"{name}.json", HERE/"receipts"/f"{name}.json")


def seal(work):
    candidate=HERE/"internal/Ø220-Ball.sc"
    source=BASE/"internal/Ø220-Ball.sc"
    archive_sha=digest(candidate)
    base_sha=digest(source)
    old,new=doc(source),doc(candidate)
    before={f["id"]:f for f in old["features"]}
    after={f["id"]:f for f in new["features"]}
    modified={fid for fid in before if before[fid]!=after[fid]}
    added=sorted(after.keys()-before.keys())
    assert modified=={1826}
    assert all(after[fid]["type"] in {"cylinder","sketch","revolve","combine"} for fid in added)
    assert old["configs"]==new["configs"]
    assert old["occurrences"]==new["occurrences"] and old["components"]==new["components"]
    assert all(next(p for p in new["params"] if p["name"]==q["name"])==q for q in old["params"])
    assert read(work/"reserve-native.json")["candidate_sha256"]==archive_sha
    assert read(work/"reserve-exact.json")["archive_sha256"]==archive_sha
    assert read(work/"native-modes.json")["exact_default_return"]
    full=read(work/"full-standalone.json")
    assert full["archive_sha256"]==archive_sha and full["live_bodies"]==563
    for phase in ("service-G","service-H"):
        stage=read(work/f"{phase}.json")
        assert stage["archive_sha256"]==archive_sha
        assert stage["restored_neutral_native_measurements"]
        assert all(row["native_measurements_exact"] for row in stage["restore"])
        assert not any(r.get("overlaps") for row in stage["steps"]
                       for r in row["exact_near_endpoints"].values() if isinstance(r,dict))
    for folder,names in ((work,RECEIPTS),(work/"hand",HAND),(work/"wire",WIRE)):
        copy_receipts(folder,names)
    for p in (*(work/"hand").glob("*.brep"),*(work/"wire").glob("*.brep")):
        if p.name in ARTIFACTS or p.name.endswith("-tray-stop.brep"):
            copy2(p,HERE/"geometry"/p.name)
    inputs = (BASE/"internal/Ø220-Ball.sc",BASE/"SHA256SUMS",BASE/"README.md",
             BASE/"source-map.json",BASE/"proof-ledger.json",
             *(BASE/"geometry"/x for x in PRIOR_GEOMETRY),
             *(BASE/"receipts"/f"{x}.json" for x in PRIOR_RECEIPTS),
             HERE.parent/"solidcraft-220-close-mini560-service/continuous-replay.json",
             HERE.parent/"solidcraft-220-v6-combined-service/receipts/H-all-peer.json")
    input_hashes={p.relative_to(ROOT).as_posix():digest(p) for p in inputs}
    (HERE/"inputs.sha256").write_text("".join(f"{h}  {p}\n" for p,h in sorted(input_hashes.items())))

    fmap={"source_sha256":base_sha,"archive_sha256":archive_sha,
          "changed":{str(fid):{"registered_body":after[fid]["name"],"before":before[fid],"after":after[fid]}
                     for fid in sorted(modified)},
          "inserted_features":{str(fid):{"name":after[fid]["name"],"type":after[fid]["type"]}
                               for fid in added},
          "net_live_body_change":0,"all_other_source_feature_rows_byte_equivalent":True,
          "source_feature_count":len(before),"configuration_table_exact":True,
          "hand_clearance_trials_installed":False,"rigid_park_trials_installed":False}
    write(HERE/"feature-map.json",fmap)
    smap=read(BASE/"source-map.json")
    smap["predecessor_selected_sha256"]=smap["selected_candidate_sha256"]
    smap["selected_candidate_sha256"]=archive_sha
    smap["dual_path"]={"candidate": "internal/Ø220-Ball.sc","model_feature_map":"feature-map.json",
                       "source_inputs_sha256":input_hashes,
                       "B_total_centerline_mm":161.83154143441237,
                       "HandL_web_panel_released":False,"connected_Mini560_released":False}
    write(HERE/"source-map.json",smap)

    hand=read(work/"hand/HandL-complete-span.json")
    latest=read(work/"hand/HandL-staged-sheet-trials.json")
    stow=read(work/"reserve-native.json")
    wire=read(work/"wire/Mini560-joint-stations.json")
    park=read(work/"wire/Mini560-park-reactions.json")
    closures=read(BASE/"proof-ledger.json")
    ledger={
        "schema":"rcball/solidcraft-dual-path/1",
        "native_archive":"internal/Ø220-Ball.sc","native_archive_sha256":archive_sha,
        "source_archive_sha256":base_sha,"host":"pop-os","solidcraft_cli":"0.51.2",
        "disposition":"Internal checkpoint. The B stow reserve is installed. Both complete service changes remain open.",
        "configuration":{**closures["configuration"],
            "named_source_control_bindings":"../solidcraft-220-ball-service-closure/receipts/stage-controls.json"},
        "HandL":{"status":"Exact complete frame-only opening verified. Supported extraction and panel retention remain open.",
            "guard_X_and_radial_mm":hand["guard_mm"],
            "frame_cut_regions":len(hand["guarded_occupied"]["ConnectedTrialFrame"]),
            "frame_cut_mm3":sum(row["volume_mm3"] for row in hand["guarded_occupied"]["ConnectedTrialFrame"]),
            "uncut_frame_sections_mm2":hand["original_exact_span"]["ConnectedTrialFrame"]["area_mm2"],
            "center_sheet_has_no_frame_common_after_cut":True,
            "direct_joined_panel":latest["direct_joined_panel"],
            "source_anchor":closures["HandL"]["anchor"],
            "evidence":[f"receipts/{n}.json" for n in HAND]},
        "Mini560":{"status":"B constant-length stow reserve installed. Connected service remains open.",
            "nominal_PCB_mm":[33,18],"route_mm":[6,2.2,4,48],
            "min_rigid_side_exit_clearance_mm":closures["Mini560"]["rigid_side_leg_inventory_bound_mm"],
            "min_rigid_H_clearance_mm":closures["Mini560"]["rigid_stage_H_minimum_clearance_mm"],
            "selected_lengths_mm":wire["selected_lengths_mm"],
            "B_stow_extra_mm":stow["length_added_mm"],
            "B_minimum_signed_WS_stow_bound_mm":stow["full_signed_WS_minimum_stow_bound_mm"],
            "all_tray_side_jackets_held_shortfall_mm":{
                n:wire["fixed_tray_side_jackets"][n][0]["shortfall_mm"] for n in "AB"},
            "park_geometric_reactions":park["reactions"],
            "fallback_hardware_conditions":closures["Mini560"]["optional_real_electrical_release_requirements"],
            "evidence":[f"receipts/{n}.json" for n in (*WIRE,*RECEIPTS[:3])]},
        "WS_switch":closures["WS_switch"],
        "remaining_peer_census":closures["remaining_peer_census"],
        "hardware_unresolved":closures["hardware_unresolved"]+[
            "HandL reversible keyed panel, seat contacts, driver and supported closed-loop/journal extraction.",
            "Both soldered leads, park restraint and service fixture stability, guide wall print and material strength."],
    }
    ledger["remaining_peer_census"]["candidate_scopes_advanced"] += [
        "Complete exact opening of the indexed HandL frame link in a trial subtraction",
        "Native B stow reserve and checked conditional service corridor",
        "Rigid external park underside support and discrete two-lead station separation"]
    ledger["HandL"]["source_anchor"]["geometry"]="../solidcraft-220-ball-service-closure/geometry/HandLAnchorScrew001.step"
    ledger["HandL"]["source_anchor"]["evidence"]=[
        "../solidcraft-220-ball-service-closure/"+p for p in ledger["HandL"]["source_anchor"]["evidence"]]
    ledger["WS_switch"]["evidence"]="../solidcraft-220-ball-service-closure/"+ledger["WS_switch"]["evidence"]
    write(HERE/"proof-ledger.json",ledger)
    paths=sorted(p for p in HERE.rglob("*") if p.is_file() and p.name!="SHA256SUMS")
    (HERE/"SHA256SUMS").write_text("".join(f"{digest(p)}  {p.relative_to(HERE).as_posix()}\n" for p in paths))


if __name__=="__main__":
    seal(Path(sys.argv[1]))
