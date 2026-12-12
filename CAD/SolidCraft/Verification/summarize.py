"""Collect results from the independent native tests and the frozen-source replays."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def replay(name):
    return read("replay-proof-" + name)["checks"]


def overlaps(case):
    return case.get("overlaps", case.get("interferences", []))


def clearness(case):
    return (not any((overlaps(case), case.get("unchecked"), case.get("truncated"),
                     case.get("budget_exceeded"))) and case.get("pairs_not_checked", 0) == 0)


def main():
    mechanical = read("mechanical-controls")
    service = read("mechanical-service")
    cap_local = read("mechanical-cap-local")
    xt = read("xt60-controls")
    contacts = read("xt60-contacts")
    dock = read("dock-exclusion")
    xt_replay = read("xt60-fresh-replay")
    bay_cases = replay("bay")
    seam = next(v for k, v in replay("bay-seam").items() if k.startswith("Main drawer"))
    bay = {}
    for leg in (1, 2, 3):
        rows = bay_cases[f"Loaded bay leg {leg}"]
        unresolved = {k: v for k, v in rows["members"].items() if v["status"] != "clear"}
        seam_resolves = (
            leg == 1 and set(unresolved) == {"MainDrawer"} and seam["status"] == "clear"
            and set(seam["tested"]) == set(unresolved["MainDrawer"]["overlap_mm3"])
            and max(seam["fixed_max_X_mm"].values()) < 0
            and not (unresolved["MainDrawer"]["missing"] or unresolved["MainDrawer"]["unchecked"])
        )
        bay[str(leg)] = {
            "stroke_mm": rows["stroke_mm"],
            "members_checked": len(rows["members"]),
            "fixed_peers": rows["fixed_count"],
            "unresolved_in_broad_pass": unresolved,
            "negative_x_toe_refinement_resolves_broad_hits": seam_resolves,
            "continuous_and_reversible": rows["status"] == "clear" or seam_resolves,
        }
    shoulder = replay("shoulder")
    drops = replay("shoulder-drops")
    keeper = next(iter(replay("keeper-cover").values()))
    direct_bay = {name: {"pose_errors": row["pose_errors"],
                         "selected_exact_pairs_clear": clearness(row["scoped_exact_cross_pairs"])}
                  for name, row in service["bay"].items()}
    direct_cap = {name: {"pose_errors": row["pose_errors"],
                         "selected_exact_pairs_clear": clearness(row["cap_against_scoped_peers"])}
                  for name, row in service["native_front_service"].items()}
    front = replay("front")
    cap_key = "Upper bearing cap +Z65"
    packet = replay("packet-lift")
    radial_cap = replay("cap-lift")
    cap_transit = front[cap_key]
    slabs = cap_transit["slices"]
    cap_sweep_certified = (
        len(slabs) == 3 and not cap_transit["missing"]
        and all(v["status"] == "clear" for v in radial_cap.values())
        and all(s["containment_remainder_mm3"] <= 0.000002 for s in slabs)
        and all(row["status"] == "clear" for row in slabs[0]["coverage"])
        and all(not row["unchecked"] and "error" not in row
                and set(row["overlap_mm3"]) <= radial_cap.keys()
                for slab in slabs for row in slab["coverage"])
    )
    blocked = {
        name: {
            "fixed": entry["fixed"], "moving": entry["moving"],
            "installed_common_mm3": [x["volume_mm3"] for x in overlaps(entry["at_home"])],
            "trial_common_mm3": [x["volume_mm3"] for x in overlaps(entry["trial"])],
            "imposed_move": entry["motion"], "trial_unchecked": entry["trial"].get("unchecked"),
        } for name, entry in service["contacts"].items()
    }
    near_gap = contacts["nominal_closed_shell_gap"]["near"][0]
    published_match = "Checked replay matches published native results." in (OUT / "xt60-replay.log").read_text()
    outcome = {
        "host": mechanical["method"]["host"],
        "solidcraft_version": "0.51.2",
        "sealed_sha256": {"mechanical": mechanical["binary"]["sha256"], "xt60": xt["binary"]["sha256"]},
        "portability": {
            "mechanical": mechanical["binary"], "xt60": xt["binary"],
            "output_trees_masked_during_native_reads": True,
        },
        "mechanical": {
            "closed_brep_parity_count": sum(r["pass"] for r in mechanical["source_brep_parity"].values()),
            "visible_stock_rejections": mechanical["missing_stock_transfers"],
            "drives": {n: {"pass": r["pass"], "geometrically_moved_bodies": r["actual_centroid_moved_bodies"],
                           "max_centroid_error_mm": max(v["centroid_error_mm"] for v in r["measurements"].values()),
                           "reset_error_mm": r["reset_max_bounds_or_centroid_error_mm"]}
                       for n, r in mechanical["tests"].items()},
            "frozen_v97_bay_path": bay,
            "sealed_bay_endpoints": direct_bay,
            "native_installed_exact_drive_pairs": [clearness(r) for r in service["operating_installed_exact"]],
            "sealed_main_front_endpoints": direct_cap,
            "frozen_v97_main_cap_against_retained_pinions": {
                name: row["status"] for name, row in radial_cap.items()},
            "frozen_v97_cap_transit_against_staged_peers": cap_transit,
            "frozen_v97_cap_continuous_combined_radial_and_slab_pass": cap_sweep_certified,
            "frozen_v97_pinion_packet_continuous": {n: v["status"] for n, v in packet.items()},
            "exact_contact_probes": blocked,
            "exact_local_cap_clamp": {
                "seated_clear": clearness(cap_local["seated"]),
                "positive_press_common_mm3": [p["volume_mm3"] for p in overlaps(cap_local["pressed"])],
            },
            "continuous_keeper_status": keeper["status"],
            "keeper_strap_cover_common_mm3": keeper.get("sweep_checks", {}).get(
                "KeeperSweepStrap", {}).get("overlap_mm3", {}),
            "keeper_narrower_projection_uncovered_mm3": keeper.get("projected_strap_sweep", {}).get(
                "containment_remainder_mm3"),
            "shoulder_drop_and_terminal_transfers_clear": sum(v["status"] == "clear" for v in drops.values()),
            "right_shoulder_unresolved": {n: {
                "status": v["status"], "missing": v.get("missing", []),
                "profile_error": v.get("profile_error"),
            } for n, v in shoulder.items() if v["status"] == "open"},
            "independent_closed_shell_and_WS_pinions_present": False,
        },
        "xt60": {
            "controls": {n: r["pass"] for n, r in xt["tests"].items()},
            "replay_matches_published_comparison": published_match,
            "replayed_cases": len(xt_replay["cases"]),
            "replayed_unchecked_pairs": sum(len(v["unchecked"]) for v in xt_replay["cases"].values()),
            "stock_service": "blocked",
            "unrestrained_pair_axial_slip_mm": 0.25,
            "unrestrained_pair_axial_slip_against_dock_and_pilots_clear": clearness(
                contacts["pair_axial_follow_against_fixed_dock_and_pilots"]),
            "male_only_axial_common_mm3": [x["volume_mm3"] for x in overlaps(contacts["male_only_axial_move"])],
            "mated_drop_common_mm3": [x["volume_mm3"] for x in overlaps(contacts["mated_battery_first_drop"])],
            "held_male_housing_gap_mm": xt["held_male_gap"]["near"][0]["distance_mm"],
            "conditional_drop_65_mm_at_staged_endpoint_clear": clearness(xt["conditional_pack_at_65"]),
            "closed_shell_nominal_clearance_mm": near_gap["distance_mm"],
            "closed_shell_adverse_translation_mm": contacts["adverse_shell_allowance_probe_mm"],
            "closed_shell_adverse_common_mm3": [x["volume_mm3"] for x in overlaps(
                contacts["adverse_shell_allowance_probe"])],
            "manufacturing_and_placement_tolerance": "open",
            "moving_paired_harness": "open",
        },
        "v97_integration": {
            "scoped_dock_and_window_exclusion": "pass",
            "minimum_guarded_x_gap_named_rigid_bodies_mm": dock["stationary_physical_min_guarded_gap_mm"],
            "combined_operation": "unknown",
        },
        "reproduction_notes": [
            {"result": "recovered", "scope": "initial concurrent exact tests",
             "detail": "One kernel exited 137 and two clearance calls refused admission. Sequential exact reruns completed."},
            {"result": "unproven", "scope": "optional extended right shoulder gear +X14 mm projection",
             "detail": "The kernel exited on signal 9. The bounded right Pitch and Hand replay and the separate drop checks completed.",
             "log": "mechanical-unbounded-replay-error.log"},
        ],
        "physical_testing_performed": False,
    }
    assert outcome["mechanical"]["closed_brep_parity_count"] == 136
    assert xt["all_measured_bodies"] == 261 and not xt["bodies_not_closed_or_without_volume"]
    assert all(r["pass"] for r in mechanical["tests"].values())
    assert all(r["pass"] for r in xt["tests"].values())
    assert all(r["continuous_and_reversible"] for r in bay.values())
    assert all(not r["pose_errors"] and r["selected_exact_pairs_clear"] for r in direct_bay.values())
    assert all(not r["pose_errors"] and r["selected_exact_pairs_clear"] for r in direct_cap.values())
    assert cap_sweep_certified and len(packet) == 5 and all(r["status"] == "clear" for r in packet.values())
    assert clearness(cap_local["seated"]) and overlaps(cap_local["pressed"])
    assert not blocked["pitch relay"]["trial_unchecked"]
    assert abs(blocked["pitch relay"]["trial_common_mm3"][0] - 26.337909) < 0.00001
    assert abs(blocked["drawer into retained Hand carrier"]["trial_common_mm3"][0] - 68.721650) < 0.00001
    assert published_match and len(xt_replay["cases"]) == 105
    assert not sum(len(v["unchecked"]) for v in xt_replay["cases"].values())
    assert clearness(contacts["pair_axial_follow_against_fixed_dock_and_pilots"])
    assert abs(outcome["xt60"]["male_only_axial_common_mm3"][0] - 30.3875) < 0.00001
    assert abs(outcome["xt60"]["mated_drop_common_mm3"][0] - 0.5425) < 0.00001
    assert abs(outcome["xt60"]["held_male_housing_gap_mm"] - 12) < 0.00001
    assert 0.00383 < near_gap["distance_mm"] < 0.00385 and near_gap.get("exact", True)
    assert overlaps(contacts["adverse_shell_allowance_probe"])
    assert clearness(xt["conditional_pack_at_65"])
    (OUT / "acceptance.json").write_text(json.dumps(outcome, indent=2, ensure_ascii=False) + "\n")
    print("Wrote acceptance.json")


if __name__ == "__main__":
    main()
