"""Summarize exact receipts and source limitations without extending their scope."""
from pathlib import Path
import sys

from native_geometry import HERE
from integrate import digest, read, write

BASE = HERE.parent/"solidcraft-220-ball-integrated"


def seal(destination):
    receipts = HERE/"receipts"
    archive = HERE/"internal/Ø220-Ball.sc"
    def proof(name):
        return read(receipts/name)
    candidate_sha = digest(archive)
    baseline = BASE/"internal/Ø220-Ball.sc"
    installed_source = read(BASE/"proof-ledger.json")
    anchor = proof("HandL-anchor-clearance.json")
    linked = proof("HandL-grounding-topology.json")["fixed_frame_linking_curve"]
    packet = proof("HandL-supported-packet.json")
    bridge = proof("HandL-keyed-bridge-trial.json")
    mini = proof("Mini560-short-exits.json")
    reserve = proof("Mini560-B-reserve-trial.json")
    shorter = next(r for r in mini["parks"] if r["park_xyz_mm"]==[0,50.2,10])
    switches = proof("WS-switch-guides.json")
    full = proof("full-standalone.json")
    assert switches["archive_sha256"] == full["archive_sha256"] == candidate_sha
    assert linked["absolute_linking_number"]==1
    assert not packet["qualified_complete_release"]
    assert anchor["reversible_local_release_pass"]
    assert bridge["alternate_fixed_frame_link"]["absolute_linking_number"]==1
    assert reserve["stow_shell_cover_pass"] and len(reserve["bounded_G_escorts"])==7
    first_flex,terminal_flex=reserve["bounded_G_escorts"][0],reserve["bounded_G_escorts"][-1]
    cross_lane=first_flex["lane_A_stock_length_study"]["cross_lane_positive_witnesses"]
    assert cross_lane
    assert not shorter["H_unqualified_pairs"]
    assert not mini["side_exit_at_Z10"]["near_pair_results"]
    assert shorter["wires"]["B"]["R8_signed_jacket_deficit_mm"] > 3.48
    assert proof("native-modes.json")["exact_default_return"]
    assert all(proof(f"service-{phase}.json")["restored_neutral_native_measurements"] for phase in ("G","H"))
    prior_configuration = installed_source["gates"]["native_configuration"]
    write(destination,{
        "schema":"rcball/solidcraft-service-closure/1",
        "native_archive":"internal/Ø220-Ball.sc","native_archive_sha256":candidate_sha,
        "source_archive_sha256":digest(baseline),"host":"pop-os","solidcraft_cli":"0.51.2",
        "disposition":"Internal CAD checkpoint. Complete belt and connected converter service remain open.",
        "configuration":{
            "rows":["Operating","Service","Service with tilted pack"],
            "active_hand_belts_per_side":1,"whole_native_default_live_bodies":full["live_bodies"],
            "signed_drives":read(HERE/"source-map.json")["drives"],"Mini560_nominal_dimensions_mm":[33,18],
            "installed_fastener_inventory_preserved":prior_configuration["same_named_fastener_inventory_count"],
            "battery_centerline_each_mm":80,"wire_bends_preserved":24,
            "all_rows_reopened_edited_and_restored":"receipts/native-modes.json",
            "whole_saved_default":"receipts/full-standalone.json",
            "named_source_control_bindings":"receipts/stage-controls.json",
            "final_native_replays":["receipts/service-G.json","receipts/service-H.json"],
        },
        "HandL":{
            "anchor":{
                "status":"Reversible local indexed nominal CAD withdrawal qualified",
                "positive_Y_withdrawal_mm":anchor["withdrawal_mm"],
                "head_diameter_mm":anchor["head_diameter_mm"],
                "bearing_annulus_mm2":anchor["peers"]["HandLPart031"]["bearing_annulus_mm2"],
                "carrier_underhead_reaction_mm2":anchor["peers"]["HandLPart031"]["trial_carrier_reaction_mm2_at_0p01_mm"],
                "guarded_head_corridor_mm":anchor["minimum_guarded_head_corridor_mm"],
                "belt_axis_clearance_mm":anchor["peers"]["HandLPart010"]["head_sweep"]["gap_lower_mm"],
                "old_positive_belt_overlap_mm3":anchor["source_stock_at_Y_plus_0p5_against_belt"]["overlap_mm3"],
                "geometry":"geometry/HandLAnchorScrew001.step",
                "evidence":["receipts/HandL-anchor-clearance.json","receipts/native-anchor-exact.json"],
            },
            "closed_belt":{
                "status":"Open. A permanent connected-frame loop links the closed belt.",
                "absolute_linking_number":linked["absolute_linking_number"],
                "exact_fixed_curve_minimum_belt_distance_mm":linked["minimum_exact_belt_distance_mm"],
                "co_moved_packet_exact_frame_stop_mm3":packet["trials"][0]["positive_witnesses"]["HandLPart018 | ConnectedTrialFrame"]["overlap_mm3"],
                "minimum_next_CAD_work":"Identify a complete cut set for the linked frame region and design a keyed, retained web closure with bilateral structural reactions. Preserve bearing, flange and timed gear datums and prove supported forward and reverse.",
                "witness":"geometry/HandLFrameLinkingCurve.brep",
                "keyed_insert_trial":{
                    "removed_ground_mm3":bridge["removed_ground_volume_mm3"],
                    "insert_material_mm3":bridge["replaced_web_stock_mm3"],
                    "positive_seating_and_bilateral_shear_witnesses":all(
                        r["overlap_mm3"]>0 for r in bridge["seating_and_shear_reactions"].values()),
                    "retained_frame_withdrawal_cover_common_mm3":bridge["release_cover_against_fixed_operands"]["retained frame"]["overlap_mm3"],
                    "alternate_frame_linking_number":bridge["alternate_fixed_frame_link"]["absolute_linking_number"],
                    "alternate_material_curve_length_mm":bridge["alternate_fixed_frame_link"]["wire_length_mm"],
                    "exact_second_witness":"geometry/HandLAlternateLinkAfterTrialPocket.brep",
                    "captivity":"The existing anchor sits outside the stepped key. A qualified reaction lug and access would be required.",
                },
                "evidence":["receipts/HandL-grounding-topology.json","receipts/HandL-supported-packet.json",
                            "receipts/HandL-keyed-bridge-trial.json"],
            },
        },
        "Mini560":{
            "status":"Continuous connected service open. The source conditional separated operation is retained.",
            "fixed_male_full_Z80_minimum_free_chord_shortfall_mm":{"A":30.084767830274842,"B":37.03860063669157},
            "alternative_terminal_xyz_delta_mm":shorter["park_xyz_mm"],
            "minimum_radius_lower_bound_mm":shorter["radial_lower_from_YZ_bounds_mm"],
            "rigid_side_leg_inventory_bound_mm":mini["side_exit_at_Z10"]["cartesian_exclusions_minimum_mm"],
            "rigid_stage_H_minimum_clearance_mm":shorter["H_minimum_clear_lower_mm"],
            "rigid_stage_H_pairs_checked":shorter["H_pairs"],
            "R8_fixed_male_B_minimum_extra_flexible_mm":shorter["wires"]["B"]["R8_signed_jacket_deficit_mm"],
            "constant_stock_reserve_trial":{
                "B_extra_mm":reserve["B_additional_installed_reserve_mm"],
                "B_total_centerline_mm":reserve["B_total_centerline_mm"],
                "minimum_WS_stow_bound_mm":reserve["full_signed_WS_stow_clearance_lower_mm"],
                "physical_shell_stow_cover":reserve["stow_shell_cover_pass"],
                "G_checked_stations":len(reserve["bounded_G_escorts"]),
                "first_lift_cross_lane_padded_common_mm3":max(x["overlap_mm3"] for x in cross_lane.values()),
                "terminal_B05_held_minimum_shortfall_mm":terminal_flex["retained_upstream_endpoint_budgets"]["5"]["signed_shortfall_mm"],
                "terminal_H_wire_stops":len(terminal_flex["Stage_H_wire_stops"]),
                "stow_geometry":"geometry/Mini560-B-R8-StowTrial.brep",
                "evidence":["receipts/Mini560-B-reserve-installed.json","receipts/Mini560-B-reserve-trial.json"],
            },
            "minimum_next_CAD_work":"Support the tray at the shorter external park and model fixed-guide release and two constant-length R8+ service loops. Verify the closed shell, WS stow, and forward and reverse with soldered leads.",
            "optional_real_electrical_release_requirements":[
                "Keyed two-pole polarized hardware rated for input continuous and peak current at enclosed temperature.",
                "Independently restrained fixed and moving halves, strain relief for both leads and an accessible de-energized disconnect.",
                "Place the hardware envelope and supports outside the two Ø3.90 mm wire channels and all tray and Stage H swept interference. Verify actual current, contact isolation, clearances and reaction.",
            ],
            "evidence":["receipts/Mini560-short-exits.json","receipts/selected-service-positive-controls.json"],
        },
        "WS_switch":{
            "status":"Generic 6 mm housing's nominal CAD travel pocket is landed for both switches.",
            "stroke_mm":switches["plunger_stroke_mm"],
            "signed_domain_deg":switches["full_signed_domain_deg"],
            "pocket_diameter_mm":3.34,
            "minimum_guarded_stroke_clearance_mm":min(r["full_linear_stroke_and_reverse_guard_mm"] for r in switches["pairs"].values()),
            "housing_keeper_clearance_mm":.25,"nominal_cradle_endpoint_contact":True,
            "evidence":"receipts/WS-switch-guides.json",
        },
        "remaining_peer_census":{
            "source_unresolved_moving_envelopes":4012,"source_unresolved_invariant_pairs":1014,
            "candidate_scopes_advanced":["HandL local removable anchor","Two WS modeled housing-to-plunger paths","Rigid scoped alternative Mini560 and Stage H corridor"],
            "fully_qualified_combined_operation":False,
        },
        "hardware_unresolved":[
            "XD60/XT60 electrical release, downstream Steck and Mini560 output handling, solder and strain relief",
            "PCB outline, pin/polarity, print and bearing fit, thread access and retention",
            "Generic switch actual compression force, switching repeatability and loads",
            "Chassis and fixture loads, fastening torque, deflection and fatigue",
        ],
    })


if __name__=="__main__":
    seal(Path(sys.argv[1]))
