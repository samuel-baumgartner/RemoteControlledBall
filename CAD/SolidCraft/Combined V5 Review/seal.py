"""Assemble the portable stable-ID patch and evidence index from replay receipts."""
from pathlib import Path
import shutil

from merge import CHANGED, DONOR, OWN, REVIEW, V4, WORK, WS, digest, doc, read, write
from native_proof import EXT, MODEL

RECEIPTS = (
    "frame-stack", "frame-binding", "frame-import", "document-binding", "pitch-binding", "ws-certificate-binding",
    "operating-V4", "operating-V5", "operating-transfer", "continuous-WS", "full-frame-thrust",
    "pitch-changed-peers", "fixed-wire-peers", "battery-native-interfaces", "exterior-escort-native",
    "wire-readback-installed", "wire-readback-park-20-escort", "flex-all-delta-bounds", "shield2-continuous-stow",
    "A-shell", "A-right-dogleg", "A-right-dogleg-late", "B-shield2", "B-shield2-stow",
    "D-early-shield", "D-pack-escort", "D-affected-escort", "stage-e-native", "F-steck",
    "G-tray-and-board", "G-continuous", "H-staged-native", "H-staged-native-shells", "H-continuous",
    "native-animation", "inventory-plan", "standalone-scenes", "installed-delta-parity",
)


def register_receipts():
    for name in RECEIPTS:
        source = WORK / (name + ".json")
        if source.is_file():
            shutil.copyfile(source, OWN / "receipts" / source.name)
    for prefix in ("gear-planar", "flex-changed"):
        for p in sorted(WORK.glob(f"{prefix}-*.json")):
            shutil.copyfile(p, OWN / "receipts" / p.name)
    shutil.copyfile(WORK / "closed-body-inventory.json", OWN / "closed-body-inventory.json")
    shutil.copyfile(WORK / "frame-753-after.brep", OWN / "frame-753-wired-ws.brep")


def map_output():
    plan = read(WORK / "merge-review.json")
    exterior = read(WORK / "merge-exterior.json")
    staged = read(WORK / "staged-H-archive.json")
    original = {f["id"]: f for f in doc(REVIEW)["features"]}
    merged = {f["id"]: f for f in doc(MODEL)["features"]}
    assert plan["archive_sha256"] == digest(MODEL)
    assert exterior["archive_sha256"] == digest(EXT)
    for item in plan["stable_operations"]:
        item["V4_existing_embedded_operand"] = plan["installed_imports"][item["stable_body"]]
        if item["source_object_id"] == 753:
            item["apply_command"] = "./run.sh --frame-stack CURRENT_753.brep NEXT_753.brep"
            item["preserved_battery_exit_relief_mm3"] = read(WORK / "frame-stack.json")["preserved_battery_relief_mm3"]
            item["new_full_frame_import"] = plan["exact_frame_import"]
            frame = OWN / "frame-753-wired-ws.brep"
            item["merged_exact_world_brep"] = {"path": frame.name, "sha256": digest(frame)}
            for step in item["steps"]:
                tool = step["tool"]
                tool["path"] = "../" + WS.name + "/" + tool["path"]
                assert digest(OWN / tool["path"]) == tool["sha256"]
    result = {
        "schema": "solidcraft-220-v5-wired-ws-portable-v1", "datum": "Native V4 installed world XYZ (mm)",
        "archive": {"file": MODEL.name, "sha256": digest(MODEL)},
        "base": {"file": "../" + V4.name + "/" + REVIEW.name, "sha256": digest(REVIEW)},
        "delta_source": {"file": "../" + WS.name + "/" + DONOR.name, "sha256": digest(DONOR)},
        "changed_geometry_bodies": sorted(CHANGED),
        "unchanged_baseline_body_ids": plan["unchanged_bodies"],
        "stable_operations": plan["stable_operations"],
        "native_donor_to_merged_feature_ids": plan["donor_to_merged_feature_ids"],
        "native_insertion_before_feature_id": 1495,
        "complete_added_native_feature_templates": [f for i, f in merged.items() if i not in original],
        "new_favorite_parameters": plan["extra_controls"],
        "exterior_only": {"archive_sha256": digest(EXT), "native_rigid_pack_wire_escort_move":
                          exterior["rigid_pack_wire_escort_move"]},
        "conditional_staged_H_controls": staged["pose_controls"],
        "retained_source_names": {"SideR_hard_stop": ["AxialRightBayFrame", "SideRStator", "SideRRotor"],
                                  "connector_ids": {"1097": "V78XT60Female", "1098": "V78XT60Male"}},
        "stacking": [
            "Use V5 as the next native base. Preserve its 546 live names, embedded records and existing feature order.",
            "Replace or edit only explicitly targeted stable IDs. Do not regenerate frame 753 from V3 or replace it with the WS proof window.",
            "If a later tool actually touches 753, apply it to the current V5 full world BREP and test against the two existing frame reliefs and anchor.",
            "Preserve the four signed WS transform records 1495, 1496, 1497 and 1514, and the installed signed controls for all eight drives.",
            "Native V5 features start at 20000. Allocate downstream IDs from the document next_id and preserve appearance/visibility and control defaults.",
            "Stage E changes and their proofs belong to the separate Stage E patch. Rebind later F–H staging when the Stage E support path changes.",
        ],
    }
    write(OWN / "source-id-merge-map.json", result)


def ledger():
    ws = read(WORK / "continuous-WS.json")
    h = read(WORK / "H-continuous.json")
    d = read(WORK / "D-affected-escort.json")
    g = read(WORK / "G-continuous.json")
    frames = {
        n: {"file": n, "sha256": digest(OWN / n)}
        for n in (MODEL.name, EXT.name, "Ø220-Combined-V5-EARLY.sc", "Ø220-Combined-V5-STAGED-H.sc")
    }
    gear = [read(p) for p in sorted(WORK.glob("gear-planar-*.json"))]
    flex = [read(p) for p in sorted(WORK.glob("flex-changed-*.json"))]
    assert all(r["certified"] for r in gear)
    assert all(not r["unresolved_or_positive"] for r in flex)
    ledger = {
        "classification": "Verified wired and WS integration, combined service release blocked at Stage E",
        "solidcraft": "0.51.2", "archives": frames, "source_pins": "inputs.sha256",
        "portable_merge_map": "source-id-merge-map.json", "closed_body_inventory": "closed-body-inventory.json",
        "reopen": {"closed_positive_bodies": 546, "body_identities": 546, "unchanged_geometry_pose_members": 542,
                   "method": "Source-masked standalone container parsing and fresh bounded native recomputes.",
                   "receipts": ["receipts/document-binding.json", "receipts/inventory-plan.json", "receipts/standalone-scenes.json"]},
        "operating_WS": {
            "range_deg": [-90, 90], "planet_relative_degrees_per_WS": 3.4,
            "independent_shell_roll_deg": [0, 360], "shell_halves": ["InstalledPiece291", "InstalledPiece292"],
            "prechange_positive_witnesses": 7, "postchange_common_volume_witnesses": 0,
            "continuous_rigid_pair_count": len(ws["intervals"]),
            "padded_native_wire_pairs_passed": len(ws["padded_wire_pairs"]),
            "retained_dock_pairs_passed": len(ws["retained_dock_pairs"]),
            "fixed_native_harness_pairs_passed": len(read(WORK / "fixed-wire-peers.json")),
            "bound_gear_cells": 3840, "actual_archive_gear_cells_replayed": sum(len(r["tooth_intervals"]) for r in gear),
            "gear_minimum_lower_mm": read(WORK / "ws-certificate-binding.json")["minimum_gear_bound_mm"],
            "new_exact_cradle_frame_thrust_sweeps_clear": True,
            "method": "Native SMLib sampled Booleans, exact OCCT B-reps, conservative displacement bounds and swept contact surfaces.",
            "scope_limit": "WS and independent shell roll on named stocked peers. Arbitrary simultaneous operation of eight drives remains open.",
            "right_shell_transfer_note": "OCCT exchange volume differs from SMLib for the right shell. Bounds agree, the exact geometric native operand and phase chain bind to the sealed WS certificate and V4, and native mixed samples corroborate both shell clearances.",
            "receipts": ["receipts/continuous-WS.json", "receipts/full-frame-thrust.json",
                         "receipts/ws-certificate-binding.json", "receipts/operating-V4.json", "receipts/operating-V5.json"],
        },
        "pitch": {
            "meshes": ["L1", "L2", "R1", "R2"], "eight_tooth_ids_and_phase_chains": "Identical V3, V4 and V5",
            "independent_tolerances": "Per mesh, up to 0.025 mm center offset and ±0.025° other-wheel setting error at fixed parallel axes.",
            "new_WS_interference": "All four all-phase tooth envelopes clear the named full-angle WS peers and added support stock.",
            "service_support_scope": "Cached indexed left and right tooth service certificates inherit their documented support prerequisites.",
            "receipts": ["receipts/pitch-binding.json", "receipts/pitch-changed-peers.json"],
        },
        "wired_service": {
            "native_bends_retained": 24, "nominal_pack_centerline_mm_each": 80,
            "flex": {"inherited_cells": 744, "all_spans_delta_checked": 20,
                     "replayed_changed_peer_cells": sum(len(r["accepted"]) for r in flex),
                     "replayed_changed_peer_unresolved": 0,
                     "min_added_material_Y_gap_mm": read(WORK / "flex-all-delta-bounds.json")["minimum_added_material_gap_mm"]},
            "A": "Both original shell controls replayed at named forward and reverse poses. V2 indexing and support transfer remain prerequisites.",
            "B": "Five-member stocked Shield 2 release and continuous 90 mm stow after 42 mm release. Return pack first.",
            "C": "Retained dock and original native tangents. Physical two-pole total release at the 5 mm datum remains a gate.",
            "D": {"finite_stroke_mm": 65, "wire_payload_checks": sum(k.startswith("Pack ") for k in d["escorted_payload"]),
                  "saddle_frame_exact_release_contact_clear": d["saddle_frame_release_contact"]["certified"],
                  "condition": "Remove both released battery screws to a tray. The displayed -Z25 mm backoff alone leaves them in the saddle escort sweep.",
                  "blocked_with_parked_screws_mm3": [9.144454, 5.025555]},
            "E": {"status": "BLOCKED", "last_sampled_clear_X_mm": -5.4,
                  "stator_stop": {"X_mm": -6.4, "common_mm3": 201.771, "peer": "AxialRightBayFrame"},
                  "counterfactual_drop": {"X_mm": -8, "Z_mm": -3, "rotor_common_mm3": 45.339531},
                  "receipt": "receipts/stage-e-native.json"},
            "F": "Named +Z55 mm forward and reverse stations on the separately staged E terminal, with original Steck lead handling.",
            "G": {"staged_native_reverse_restores_pose": True,
                  "board_pairs_continuous_passed": sum(r["certified"] for r in g["board_slide"].values()),
                  "dry_tray_order": ["+Z6 mm", "+Y2.2 mm", "+Z74 mm"],
                  "condition": "Supported converter board and disconnected, managed terminal guide wires. Padded guide envelopes remain unresolved if left in place.",
                  "reverse_at_seated_mounts": "Two mounted screw contacts with InstalledPiece181 are present. Exposed witness volumes 0.111301 and 0.079939 mm³."},
            "H": {"staged_native_reverse_restores_pose": True, "indexed_WS_deg": 0, "clamp_backoff_mm": 3.6,
                  "packet_withdrawal_mm": 110, "clamp_peer_pairs": len(h["clamp_backoff"]),
                  "packet_peer_pairs": len(h["packet_withdrawal"]),
                  "both_parked_shells": True,
                  "fork_bench": "Named +Z12/+Y48 controls are preserved. The combined fork-and-screws bench lift overlaps the cradle by 13.124 mm³ per screw at +Z6. Screw release and supported bench separation remain open."},
            "chain_boundary": "F through H and their reverse are independently staged beyond the Stage E stop.",
        },
        "hardware_and_release_gates": [
            "Stage E reachable traversal and end-to-end supported reverse.",
            "Physical electrical discontinuity and complete connector contact release before tilt.",
            "Converter guide-to-pad wiring, populated board datum and cut lengths.",
            "Installed and fixture mechanical load, printing, tolerances, fit, retention and fatigue.",
            "Arbitrary simultaneous drive motion and Hand belt elastic behavior.",
        ],
    }
    write(OWN / "proof-ledger.json", ledger)


if __name__ == "__main__":
    register_receipts()
    map_output()
    ledger()
