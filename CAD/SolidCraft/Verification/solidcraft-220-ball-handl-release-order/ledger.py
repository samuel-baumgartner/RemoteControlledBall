"""Summarize the native-bound HandL experiment from sealed exact receipts."""
from pathlib import Path
import sys

from scope import ARCHIVE_SHA, IDENTITIES, MANIFEST_SHA, PREVIOUS
from verify import read, sha, validate


def write_ledger(dest):
    import json
    native, binding, operators, precursor, support, controls = validate(dest).values()
    older = native["historical_corridor_candidates"]["packet release"]
    newer = native["current_corridor_candidates"]["packet release"]
    source = controls["source_station"]["pairs"]
    gaps = {}
    prior_names = read(PREVIOUS)["home"].keys()
    for n in IDENTITIES:
        candidates = {pair:r for pair,r in source.items() if pair.endswith(f" | {n}")}
        gaps[n] = {"source_ids":binding["source_ids"][n],
                   "bindings":binding["transfers"][n]["embedded_world_correspondence"]["absolute_symmetric_residuals_mm3"],
                   "screened_near_pairs_at_first_station":candidates}
    release = controls["shafts_parked_cap_retained_trimmed_key_station"]
    screw_test = controls["counterfactual_8_mm_screw_park_with_retained_solids"]
    ledger = {
        "schema":"handl-release-order/1", "source_archive_sha256":ARCHIVE_SHA,
        "source_manifest_sha256":MANIFEST_SHA, "disposition":"evidence only",
        "qualified_complete_release":False,"new_native_model":False,
        "indexed_source_pose":native["mode"],"geometry_kernel":"FreeCAD 1.1.4 / OCCT 7.8.1",
        "native_tool":"SolidCraft CLI 0.51.2",
        "native_projection_home_bounds_audit":native["predecessor_audit"],
        "bounds_selected_new_packet_peers":sorted(set(newer)-set(older)),
        "additional_peers_by_corridor_vs_previous_HandL_export":{
            label:sorted(set(names)-prior_names)
            for label,names in native["current_corridor_candidates"].items()},
        "new_exact_originals":gaps,
        "exact_transfer_limitations":{n:r for n,r in binding["transfers"].items() if r.get("status")=="unresolved"},
        "prior_anchor_and_operator_gates":{
            "parked_revised_anchor_mm":[0,30,0],
            "arm_park_replay":native["arm_park"],
            "shaft_stops_with_arm_seated":operators["arm_park"]["shaft_trial_with_arm_seated"],
            "Pitch_lateral_escort":operators["Pitch_lateral_escort_between_parks"],
            "operator_readback":{r["parameter"]:{"translation_mm":r["measured_mm"],"inverse_exact":r["exact_native_inverse"]}
                                 for r in native["operator_readback"]},
            "operator_path_unresolved_or_positive":{
                r["label"]:r.get("open_peers",r.get("open_pairs"))
                for r in operators["sequence"]},
            "matched_retention_controls":operators["neutral_retention_controls"],
            "native_left_lock_parameter":native["left_hand_lock_has_native_parameter"]},
        "split_cap_screw_results":{n:{
            "observed_socket_floor_faces":row["socket_floor_faces"],
            "approach_open_peers":[p for p,r in row["driver_straight_approach_cover"].items()
                                   if r["status"] in ("positive","unresolved")],
            "sweep_open_peers":{k:[p for p,r in v.items() if r["status"] in ("positive","unresolved")]
                                for k,v in row["continuous_rotation_agnostic_covers"].items()},
            "positive_axes_probe":[r["stops"] for r in row["exact_signed_stations"]],
            "exact_nominal_release_and_reseat":precursor["split_screw_nominal_seat_release"][n]["qualified_nominal_geometry"],
        } for n,row in precursor["cap_screw_release"].items()},
        "first_leg_matched_controls":controls["source_matched_prior_stops"],
        "first_leg_after_operator_trial":{k:v for k,v in release["pairs"].items() if v["status"] in ("positive","unresolved")},
        "first_leg_with_screws_physically_parked":{k:v for k,v in screw_test["pairs"].items()
                                                  if v["status"] in ("positive","unresolved")},
        "support_tip_trim":{
            "trim_mm":support["trim_mm"],"unchanged_land_mm3":support["near_reaction_land_removed_mm3"],
            "installed_all_phase_cover":support["trimmed_key_against_all_belt_phases"],
            "positive_X_reaction":support["0p08_mm_key_shear_and_axial_retention"]["+X"],
            "full_guarded_belt_relief":support["screened_belt_relief"],
            "new_fasteners":support["new_fasteners"],"qualified_capture":support["qualified_support_capture"]},
        "remaining_geometric_constraints":[
            "Prove accessible supported release and inverse for any moved pawl, screw, timing flange or journal stack.",
            "Provide a closed-belt passage around the timing input and upper journal and clear the full first-leg frame envelope.",
            "Preserve the measured lower bearing reaction strip and add an opposed shear reaction and captive seat without a new inaccessible fastening.",
            "Prove exact continuous forward and inverse clearance with every relevant peer and signed operation for the whole saved merged native model.",
        ],
        "receipt_sha256":{p.name:sha(p) for p in sorted((dest/"receipts").glob("*.json"))},
    }
    (dest/"proof-ledger.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    write_ledger(Path(sys.argv[1]))
