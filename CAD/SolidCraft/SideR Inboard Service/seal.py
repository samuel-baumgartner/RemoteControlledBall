"""Assemble the evidence index from completed native and OCCT receipts."""
from pathlib import Path
import hashlib
import json

OWN = Path(__file__).resolve().parent
RECEIPTS = OWN / "receipts"


def read(name):
    return json.loads((RECEIPTS / (name + ".json")).read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, data):
    (OWN / name).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n")


def main():
    native=read("standalone")
    ids=read("feature-ids")
    web=read("upper-web-probe")
    qualified=read("qualification")
    ops=read("edit-reopen-restore")
    binding=read("annotation-binding")
    assert ops["archive"]==native["final"]==binding["final"]
    model=OWN/"Ø220-Combined-V5-SideR-REVIEW.sc"
    assert digest(model)==native["final"]
    inputs=OWN/"inputs.sha256"
    pinion=read("pinion-staging")
    motor=read("motor-sweep")
    keeper=read("keeper-staging")
    conditions=read("shoulder-prep")
    shallow_cases={}
    for name in ("F-v5-steck","G-v5-converter","H-v5-WS"):
        receipt=read(name)
        poses=receipt["evaluated_poses"]
        assert len(poses)==9 and receipt["fully_restored_neutral_pose"]
        assert not any(any(p["exact_contacts"].get(k) for k in ("overlaps","error","truncated","unchecked")) for p in poses)
        shallow_cases[name]={"landmarks":len(poses),"tested_body_members":receipt["members"],
                             "all_evaluated_pairs_clear":True,"restored":True,"receipt":"receipts/"+name+".json"}
    assert len(motor["members"])==13 and all(m["guaranteed_complete"] for m in motor["members"][:-1])
    assert len(pinion["members"])==8 and all(m["guaranteed_complete"] for m in pinion["members"])
    assert len(keeper["members"])==10 and all(m["guaranteed_complete"] and
            m.get("external_cradle",{}).get("status","clear")=="clear" for m in keeper["members"])
    failed={}
    for row in conditions["hand_jaw"]:
        hits={}
        for peer,detail in row["bound_results"].items():
            if detail["status"]!="clear":
                hits[peer]=detail
        if hits:
            failed.setdefault(row["stage"],{})[row["body"]]=hits
    service={
        "classification":"Scoped V5 E candidate. Outboard preparation is blocked in the integrated right Hand stack.",
        "native_model_sha256":native["final"],
        "v4_baseline":{"review_sha256":native["base"],"verify":"Exact delivery manifest passes. Original runner fails on four files superseded by the independently verified W/S seal.",
                       "expected_original_runner_output":"receipts/v4-verify-expected.txt","manifest":"v4-baseline.sha256",
                       "original_stage_E_controls":"receipts/v4-side-e-witness.json"},
        "route_selection":{
            "early_loaded_bay":"Failed at +X1 mm against one supported keeper, then reproduces the 201.771 mm³ lobe contact by +X8.2 mm even with the keeper staged.",
            "parallel_and_pitch":"−X5.4 mm preserves the lobe and straight stator-only travel. The intact rotor hits the original ledge at −Z1 mm. Both tilt senses hit original stock in tested post-release poses.",
            "axial_split":"Shaft-only +X clears the OEM housing surrogate after the pinion leaves. Inboard shaft-only at −X0.1 already enters the case by 1.963495 mm³. An accessible stock motor split, retention and loaded reaction have no hardware evidence.",
            "reroute":"Join a new upper U-web to two stock roots, then machine the lower shaft slot. Intact case lobe stays present. Outboard pinion with fork and original D mandrel precedes the intact case-and-shaft stroke.",
            "samples":["receipts/probe-bay.json","receipts/probe-case.json","receipts/first-0-1-2-9.json",
                       "receipts/first-4-5-6.json","receipts/probe-separate.json"],
        },
        "frame":{
            "valid_single_solid":qualified["connected_right_frame"],
            "removed_mm3":web["relief"]["volume_mm3"],"added_mm3":web["added"]["volume_mm3"],
            "root_overlaps_mm3":web["reactions_mm3"],"member_sections_mm2":qualified["plate_sections_mm2"],
            "native_portable_difference_mm3":qualified["native_frame_comparison_mm3"],
            "affected_embedded_source_id":ids["base"],"positive_register_regions":qualified["protected_mesh_register_and_support_regions"],
            "original_lobe_retained_witness_mm3":qualified["stator_lobe_failure_control_preserved_mm3"],
            "new_fasteners_on_robot":0,"physical_strength_retention":"open",
        },
        "continuous_checked_after_shoulder_preset":{
            "pinion_and_tools": len(pinion["members"]),"keeper_and_tools":len(keeper["members"]),
            "intact_motor_and_cradle":len(motor["members"])-1,
            "coverage":"Actual V4/V5 stage D scoped exports, exact shaft and printed solids, conservative box and boundary sweep checks. Both directions use the same swept configuration set.",
            "stock_socket_driver_receipt":"receipts/stock-tools.json",
            "straight_drop_failure":{n:r for n,r in motor["members"][-1]["bound_results"].items() if r["status"]!="clear"},
            "native_edited_scope_saved_reopened_and_restored":ops["restored_exact_native_metrics"],
            "complete_combined_forward_and_reverse":False,
        },
        "integrated_preparation_open":{
            "stage":"E0 right Hand upper jaw must leave before the right concentric shafts can be escorted.",
            "exact_failure_witnesses":failed,
            "cap_screws_park":"Installed lower screw at +X12/−Z120 contacts CapR by 2.121417 mm³ at its −Z114 mm lowering pose. An extra +Y55 mm screw park clears the nominal screw trajectory in the tested scope.",
            "cap_and_rotor":{"cap_axial_vs_retained_rotor_mm3":qualified["cap_axial_release_vs_retained_rotor_cylinder_mm3"],
                             "gear_axial_vs_retained_rotor_mm3":qualified["gear_axial_release_vs_retained_rotor_cylinder_mm3"]},
            "file":"receipts/shoulder-prep.json"
        },
        "A_to_H":{
            "A":"V4 screwless shells with original parking; added web clears the V2 continuous seam keep-out.",
            "B":"V4 Shield 2 + stock hardware travels −Z42 then −Z90 on support, unchanged native stage.",
            "C":"V4 exact detachable geometry and pinched-wire escrow. Electrical release of both actual contacts remains open before −20° tilt.",
            "D":"V4 −Y56/−Z56 Shield 1 and −Z65 pack/saddle/female/sleeves/80 mm leads. Added web clears the Shield 1 sweep. V5 turns around the parked battery.",
            "E":"Motor, keeper and pinion subroutes have full bound checks on their documented parked prerequisites. Shoulder preparation still hits the right Hand stack. See exact peer and pose.",
            "F":"−Y11 installed Steck offset and +Z55 rigid lift retained. Fresh saved V5 landmark sequence after staged E.",
            "G":"Conditional +Y60 board and +Z6/+Y2.2/+Z74 tray after physical guide and populated termination release.",
            "H":"Conditional WS 3.6 mm clamp and +Y110 pull. V4 operating W/S common at +33.75° remains unless independent W/S integration and mixed drive qualification are done.",
            "downstream_reopened_conditionally":shallow_cases,
        },
        "registered_stock":{
            "native_eight_signed_laws_unchanged":native["eight_independent_parameters"],
            "Pitch_R1_R2_L1_L2":"All eight exact embedded imports, drive/service timeline IDs and ancestors equal the published certified mesh map. New web starts at X54.0, at least 0.30 mm outboard of the closest right relay tooth band, and the left meshes lie in negative X.",
            "Pitch_gear_fingerprints":native["pitch_gear_dependencies"],
            "detached_bench":"Pinned V119/Main-Hand installed geometry, drive components and bench controls retain original imports. Reordered right shoulder preparation and moved service fixture access remain the transfer gate.",
            "same_frame_753_relief":"Native feature 290 identity and evaluated body retained. W/S sealing separately stacks on the actual V4 753 BREP.",
            "physical":"Printed and metal minimum sections, fit and wearing load, cradle strength, tip capture, tool accessibility on hardware, operator supports, connector release and guide-to-pad route remain open.",
        },
        "portable_stacking":{"stacked_V4_753":read("ws-stack"),"W_S_packaged_manifest":"ws-seal.sha256",
            "basis":"V5 changes X48.045–58.5 at Y−32 to −16.5, Z−36.3 to −16.4 on right frame ID 281. W/S frame and added saddle material are in negative X. Its mirrored right saddle relief is lower, farther +Y, and subtractive."},
        "inputs_sha256":digest(inputs),
        "receipts":{str(p.relative_to(OWN)):digest(p) for p in sorted(RECEIPTS.glob("*")) if p.is_file()},
    }
    inboard=read("inboard-native-readback")
    inboard_ids=read("inboard-native-feature-ids")
    inboard_service=read("inboard-service")
    geometry=read("inboard-frame")
    integration=read("inboard-qualification")
    final=OWN/"Ø220-Combined-V5-SideR-INBOARD.sc"
    assert digest(final)==inboard["model"]==inboard_service["source_scope"]
    assert inboard["body_count"]==546 and inboard["restored_exact_native_metrics"]
    assert inboard_service["operand_export_archives"]==[inboard["model"]]
    assert len(inboard_service["legs"])==26 and all(row["guaranteed_complete"] for row in inboard_service["legs"])
    assert all(row["status"]=="clear" for row in inboard_service["relative_axial_socket_clearance"].values())
    assert inboard_service["same_reverse_configuration_set"]
    assert integration["bench_unchanged_drive_peers"]["all_axis_separated"]
    assert max(integration["native_portable_common_difference_mm3"])<.003
    references={}
    for tag in ("F-v5-steck","G-v5-converter","H-v5-WS"):
        name="inboard-"+tag
        scope=read(name)
        assert scope["native_model_sha256"]==inboard["model"],name
        assert len(scope["evaluated_poses"])==9 and scope["fully_restored_neutral_pose"],name
        assert not any(p["exact_contacts"].get(k) for p in scope["evaluated_poses"]
                       for k in ("overlaps","unchecked","error","truncated")),name
        references[tag]={"landmarks":9,"tested_body_members":scope["members"],
                         "all_evaluated_pairs_clear":True,"restored":True,"receipt":"receipts/"+name+".json"}
    outboard={
        "archive":native["final"],
        "relative_motor_subroute":service.pop("continuous_checked_after_shoulder_preset"),
        "blocked_shoulder_preparation":service.pop("integrated_preparation_open"),
        "geometry":service.pop("frame"),
    }
    service.update({
        "classification":"Combined V5 inboard SideR candidate. Continuous nominal E service and reverse established with the shoulder and output stacks seated.",
        "native_model_sha256":inboard["model"],
        "outboard_alternative_diagnostic":outboard,
        "frame":{
            "valid_single_solid":geometry["new"],"removed_mm3":geometry["removed"]["volume_mm3"],
            "added_mm3":geometry["added"]["volume_mm3"],"root_overlaps_mm3":geometry["root_overlap_mm3"],
            "member_sections_mm2":geometry["member_sections_mm2"],
            "native_portable_difference_mm3":integration["native_portable_common_difference_mm3"],
            "protected_regions":integration["protected_region_added_removed_mm3"],"new_fasteners_on_robot":0,
            "root_strength_and_printed_loads":"physical gate",
        },
        "continuous_primary_service":{
            "staged_world_placement_operands":145,
            "full_bound_legs_including_operator_tool_covers":26,
            "same_forward_and_reverse_configuration_sets":True,
            "relative_inboard_pinion_unmesh":integration["v95_relative_gear_unmesh"],
            "model_service_edit_reopen_restore":True,
            "original_keeper_screws_and_cradle_checks":"receipts/inboard-keeper-staging.json",
            "original_keeper_access":"receipts/inboard-stock-tools.json",
            "first_inboard_upright_rejected":"receipts/rejected-straight-right-upright.json",
            "drives_held_at_their_indexes":True,
        },
        "downstream_reopened_conditionally":references,
    })
    service["route_selection"]["reroute"]=(
        "Keep shoulders seated, use the indexed −X8.2 mm stock pinion disengagement, and carry the pinion "
        "with the intact SideR packet. The connected stepped web bridges its wider shaft/fork corridor. "
        "The original stator-side lobe stays intact.")
    drive_metrics={}
    for tag in ("Main","WS","SideL","SideR","PitchL","PitchR","HandL","HandR"):
        drive=read("proof-drive-"+tag)
        assert drive["native_model_sha256"]==inboard["model"],tag
        assert len(drive["cases"])==(4 if tag=="WS" else 3),tag
        results=list(drive["cases"].values())
        assert "return to installed index" in drive["cases"],tag
        rows=[p for v in results for p in v.get("frozen_source_transform_parity",{}).values()]
        assert rows and max(p["centroid_error_mm"] for p in rows) < .003,tag
        drive_metrics[tag]={"signed_cases":len(results)-1,"centroid_max_error_mm":max(
            p["centroid_error_mm"] for p in rows), "receipt":"receipts/proof-drive-"+tag+".json"}
    service["registered_stock"]["independent_signed_readbacks"]=drive_metrics
    delta=read("downstream-V5-delta-bounds")
    service["continuous_V5_delta_vs_F_G_H"]={
        stage:{"body_legs":len(case["entries"]),"minimum_separation_mm":case["minimum_cover_gap_mm"]}
        for stage,case in delta["stages"].items()
    }
    service["A_to_H"]["E"]=(
        "Complete nominal rigid E and reverse against the staged saved V5 bodies, including the keeper, "
        "both original screws, socket driver, fork, both case cradle sections and optional bench escort.")
    service["A_to_H"]["H"]=(
        "Conditional +Y3.6 mm clamp and +Y110 mm WS service. The retained V4 running W/S interference "
        "at +33.75 degrees is 55.089815 mm³ against ConnectedTrialFrame, 6.539092 against the saddle "
        "and 0.066614 against BatteryMountScrew. Mixed-drive integration remains open.")
    service["registered_stock"]["Pitch_R1_R2_L1_L2"]=(
        "Exact embedded imports, drive/service timeline IDs and ancestors equal the four-pair certified mesh map. "
        "The new stepped positive-Y leg has conservative continuous radial gaps to PitchRPart010 and PitchRPart011, "
        "and the other web portions stay axially outside the gear bands.")
    bay=read("inboard-loaded-bay-native")
    assert bay["native_model_sha256"]==inboard["model"]
    assert len(bay["poses"])==8
    assert not any(r["frame_to_bridge"].get(k) for r in bay["poses"].values()
                   for k in ("overlaps","unchecked","truncated","error"))
    service["registered_stock"]["loaded_bay_native_landmarks"]={
        "count":len(bay["poses"]),
        "scoped_only":True,
        "receipt":"receipts/inboard-loaded-bay-native.json",
    }
    service["registered_stock"]["detached_bench"]=(
        "All 93 merged bay-local bench body legs have an axial, Cartesian or cylindrical separation bound to the "
        "new web. The pinion remains world-stationary during bay motion when the independently stowed hold is active. "
        "The independent shoulder/jaw preparation remains an operator gate to loaded bay transfer.")
    service["portable_stacking"]["basis"]=(
        "V5 adds stock only in the positive-X right frame. W/S frame 753 and the added saddle pad lie in negative X. "
        "The same sealed W/S applied to the actual V4 753 battery-relieved world BREP produces one valid left frame solid.")
    write("proof-ledger.json",service)
    tools={"inboard-web.step":"union","inboard-cutter.step":"subtract"}
    source_map={
        "world_datum":"V4 indexed world XYZ in mm",
        "base_V4_review_sha256":native["base"],"combined_candidate_sha256":inboard["model"],
        "target":{"name":"AxialRightBayFrame","feature":281,"component":279,"parent_transport_component":1,
                  "apply_after_keeper_relief_feature":1677,"policy":"Preserve body identity and all existing nominal native constraints."},
        "operations":[{"op":op,"portable_asset":filename,"sha256":digest(OWN/filename)}
                      for filename,op in tools.items()],
        "right_frame_native_feature_ids":inboard_ids["tools"],
        "edited_service_feature_ids":[1683,1684],
        "additional_service_features":inboard_ids["additional_motion_feature_ids"],
        "left_frame_753":{"feature":290,"component":288,"rule":"Keep V4 battery-exit relief and overlay independent W/S on current valid world geometry."},
        "left_and_right_Pitch_mesh_body_ids":native["pitch_gear_dependencies"],
        "external_service_tool_assets":{
            p.name:{"sha256":digest(p),"use":"outboard diagnostic only" if "mandrel" in p.name else "primary inboard service"}
            for p in sorted(OWN.glob("SideR*.step"))},
    }
    write("source-id-merge-map.json",source_map)


if __name__=="__main__":
    main()
