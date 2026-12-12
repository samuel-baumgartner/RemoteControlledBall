"""Assemble the result ledger and bind it to the unchanged source archive."""
from csv import DictReader
from gzip import open as gunzip
from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile
import json
import sys

OWN = Path(__file__).resolve().parent
ROOT = OWN.parent.parent
FIT = OWN.parent / "solidcraft-220-ball-installed-fit"
MERGE = OWN.parent / "solidcraft-220-v5-main-hand-side-motion/source-merge-map.json"
OLD = OWN.parent / "solidcraft-220-close-installed-peers"


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def path_info(path):
    return {"path":str(path.relative_to(ROOT)),"sha256":sha(path)}


def expected_files():
    return {"arm-neutral.json", "static-cap-bolts.json", "relief-trials.json", "native-restore.json",
            "interfaces-exact.json", "pilot-trials.json"} | {
        f"{stem}-{key.replace(':','-')}.json"
        for stem in ("motion","native-short","working-travel") for key in cases()[0]}


def cases():
    plan = read(FIT/"receipts/positive-poses-plan.json")
    inventory = read(FIT/"receipts/current-inventory.json")["bodies"]
    installed = {k:r for k,r in plan.items() if all(inventory[n]["role"]=="installed" for n in r["pair"])}
    fixtures = {k:r for k,r in plan.items() if k not in installed}
    assert len(installed)==11 and len(fixtures)==2
    return installed,fixtures


def records(folder):
    installed,fixtures = cases()
    static = read(folder/"static-cap-bolts.json")
    upstream = read(FIT/"proof-ledger.json")
    map_data = read(FIT/"source-map.json")
    inventory = read(FIT/"receipts/current-inventory.json")["bodies"]
    labels = read(MERGE)["all_body_recipes"]
    names = {n for row in static["operating"].values() for n in row["bodies"]}
    names |= {n for r in [*installed.values(),*fixtures.values()] for n in r["pair"]}
    names.update(("BatteryMountScrew","CNCShield2MountScrew","ConnectedTrialFrame",
                  "InstalledV79V78BatterySaddle","InstalledV79V78LowerShieldTray"))
    parts = {n:{"label":labels.get(n,{}).get("label",n),"role":inventory[n]["role"],
                **map_data["bodies"][n]} for n in sorted(names)}
    native_file = OWN/"internal/Ø220-Ball.sc"
    assert sha(native_file)==upstream["archive_sha256"]
    with ZipFile(native_file) as archive:
        document = json.loads(archive.read("document.json"))
    frame_timeline = [f for f in document["features"] if f.get("target")=="AxialRightBayFrame"]
    assert {f["id"] for f in frame_timeline} == {1677,1840,1844}
    frame_tools = {n for f in frame_timeline for n in f["tools"]}
    frame_definitions = [f for f in document["features"] if frame_tools & set(f.get("body_names",[]))]
    clean = read(FIT/"receipts/completed-clean-replay.json")
    assert clean["exit_status"]==0
    assert (clean["current_census_rows_matched"],clean["current_receipts_matched"],
            clean["current_exact_brep_files_matched"])==(158203,110,23)
    source_map = {"delivered_archive":"internal/Ø220-Ball.sc","archive_sha256":sha(native_file),
        "source_archive":path_info(FIT/"internal/Ø220-Ball.sc"),"source_manifest":path_info(FIT/"SHA256SUMS"),
        "inherited_clean_replay":path_info(FIT/"receipts/completed-clean-replay.json"),
        "full_native_source_map":path_info(FIT/"source-map.json"),
        "motion_catalog":path_info(OLD/"receipts/01-inventory.json"),
        "historical_geometry_sources":[path_info(OWN.parent/"spatial-elbow-cord-compact"/name)
              for name in ("build.py","verify.py","README.txt","BOM.txt","kinematics.json")],
        "transfer":"SolidCraft 0.51.2 projected native exact neutral readback and STEP transfer, bound by frozen recipes and full archive identity. GArmL uses the exact embedded STEP with archived fidelity proof.",
        "operands":parts,
        "right_frame_source_features":frame_timeline,
        "right_frame_tool_definitions":frame_definitions}
    static_ids = {b["pair_id"] for side in static["operating"].values() for b in side["bolts"]}
    ids = static_ids | set(installed) | set(fixtures)
    with gunzip(FIT/"pair-status.tsv.gz","rt") as f:
        census = {r["pair_id"]:r for r in DictReader(f,delimiter="\t") if r["pair_id"] in ids}
    assert set(census)==ids
    causes = {
        "281:756":"Forearm crosses the closed right-bay frame in combined pose. A pitch-only approach produces a second interference region farther inboard.",
        "645:963":"Right outboard bearing capstan crosses its GArm under relative root drive.",
        "654:963":"Right m-axis retainer crosses fixed GArm stock as the elbow pitches.",
        "744:963":"Right distal hinge pin crosses the GArm as the elbow pitches.",
        "756:963":"Right forearm crosses its GArm under elbow pitch and fold.",
        "759:1035":"Left p-axis wheel crosses the GArm as the elbow pitches.",
        "768:963":"Right formed distal clip crosses fixed GArm stock as the elbow pitches.",
        "789:1035":"Left forearm crosses its GArm under elbow pitch and fold.",
        "810:1035":"Left root capstan clamp screw crosses its GArm under relative root drive.",
        "879:1035":"Left p-axis pin crosses the GArm as the elbow pitches.",
        "882:1035":"Left outboard bearing capstan crosses its GArm under relative root drive.",
    }
    assert set(causes) == set(installed)
    poses = {}
    for key,r in installed.items():
        stem=key.replace(":","-")
        motion = read(folder/f"motion-{stem}.json")
        trav = read(folder/f"working-travel-{stem}.json")
        native = read(folder/f"native-short-{stem}.json")
        assert native["native_exact_operating_neutral_return"]
        assert motion["archived"]["normalized_exact_witness"]["overlap_mm3"]>0
        arc=motion["archived"]
        approach=motion["approach_certificates"][0]
        poses[key] = {
            "operand_labels":[parts[n]["label"] for n in r["pair"]],
            "historical_census":census[key],
            "cause":causes[key],
            "archived_exact_common_bounds_mm":arc["normalized_exact_witness"]["bounds_mm"],
            "relative_factor_feature_ids":[[m[0] for m in rows] for rows in arc["pair_relative_features"]],
            "normalized_archived_joint_deg":arc["normalized_joint_deg"],
            "archived_exact_overlap_mm3":arc["archived_overlap_mm3"],
            "nearest_sampled_overlap_joint_deg":motion["ray_first_positive_samples"][0]["joint_deg"],
            "tested_ray_threshold_joint_deg":approach["positive_joint_deg"],
            "tested_ray_guarded_prefix_t":approach["certified_clear_prefix_t"],
            "tested_ray_first_positive_interval_t":approach["first_positive_interval_t"],
            "linked_positive_window_at_archived_witness":motion["archived_witness_unsafe_window"]["qualified"],
            "historical_working_travel_cells":trav["counts"],
            "historical_working_travel_positive_sample_count":len(motion["historical_travel_positive_samples"]),
            "historical_working_travel_all_cells_clear":trav["all_cells_guarded_clear"],
            "receipts":[f"receipts/{name}-{stem}.json" for name in ("motion","native-short","working-travel")],
            "disposition":"Verified exact installed collision outside or beyond proven scope. Actual reachable limits and architecture remain open."}
    interface = read(folder/"pilot-trials.json")
    pilots = {}
    for row in interface["pilot_trials"]:
        assert row["scratch_pilot_core_common_mm3"]<2e-6 and row["bad_depth_control"]["pilot_core_common_mm3"]>2e-6
        assert any(not width["complete"] for width in row["retained_radial_wall_probes"])
        pilots[row["screw"]] = {
            "disposition":"Scratch diameter clears the approach core. Support wall, real engagement, and seating remain open.",
            "removed_mm3":row["scratch_true_removed_mm3"],
            "retained_engagement_interval_z_mm":row["retained_engagement_interval_z_mm"],
            "bad_depth_core_mm3":row["bad_depth_control"]["pilot_core_common_mm3"],
            "underhead_nearest_mm":{p["peer"]:p["underhead_minimum_distance_mm"] for p in row["nominal_underhead_support"]},
            "receipts":["receipts/interfaces-exact.json","receipts/pilot-trials.json"]}
    ledger = {
        "archive_sha256":sha(native_file),
        "geometry_disposition":"One unchanged archive. All body, feature, tool, configuration, service and parameter definitions are byte-for-byte identical to the installed-fit input.",
        "source_census_and_unchanged_gates":path_info(FIT/"proof-ledger.json"),
        "pair_table_reused_by_exact_archive_parity":path_info(FIT/"pair-status.tsv.gz"),
        "nominal_cap_screw_thread_envelopes":{
            key:{"archived_census":census[key],"disposition":"Source-allowlisted major/minor thread annulus common. Pilot floor touches the modeled tip. Usable hardware engagement still open."}
            for key in sorted(static_ids)},
        "installed_pose_collisions":poses,
        "excluded_service_fixture_controls":{
            k:{"archived_census":census[k],"disposition":"Retained positive service-fixture witness, excluded from installed material scope."} for k in fixtures},
        "cad_travel":"Inherited eight signed inputs. WS ±90 degrees. Seven other saved commands have no hard bounds in the canonical Motion metadata. Source pitch 0..50 and fold ±35 describe archived design travel, with no enforced firmware or current hard-stop evidence in checked sources.",
        "stock_trials":"See receipts/relief-trials.json. No frame, arm, pin, clip, screw or lead is changed.",
        "all_other_pairs":"See unmodified upstream pair table. Other mixed, invariant, shell and hardware dispositions carry forward by exact archive parity.",
        "pilot_trials":pilots,
        "explicit_unresolved_prerequisites":["HandL journal and indexed-belt teardown","Connected 33 × 18 mm Mini560 lead crossover"],
        "unchanged_service_proofs":[path_info(FIT/"receipts"/f) for f in
            ("service-B.json","service-D.json","service-exact.json","baseline-replay-exit.json")]}
    return {"source-map.json":source_map,"proof-ledger.json":ledger}


if __name__=="__main__":
    folder=Path(sys.argv[1])
    destination=Path(sys.argv[2])
    assert expected_files() <= {p.name for p in folder.glob("*.json")}
    for name,data in records(folder).items():
        (destination/name).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
