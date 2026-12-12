"""Summarize witnessed gates, exact limits and unresolved coverage without upgrading any release."""
from pathlib import Path
import re
import sys

from integrate import BASE, OUT, OWN, digest, doc, read, write

RECEIPTS=OWN/"receipts"
V6=OUT/"solidcraft-220-v6-combined-service"
AUDIT=OUT/"solidcraft-220-close-installed-peers"
BAY=OUT/"solidcraft-220-close-loaded-right-bay"
MINI=OUT/"solidcraft-220-close-mini560-service"
HAND=OUT/"solidcraft-220-close-hand-operation"


def R(name):
    path=RECEIPTS/(name+".json")
    return read(path) if path.exists() else {}


def screw_names(model):
    names=set()
    for row in doc(model)["features"]:
        if row.get("suppressed"):
            continue
        names.update(row.get("body_names",[]))
        if row["type"]=="combine" and not row.get("keep_tools"):
            names.difference_update(row["tools"])
    return {n for n in names if re.search(r"(?i)(screw|bolt|M12_[12])",n)}


def make(model):
    based=digest(model)
    selection=R("selected-33-mm")
    assert selection["archive_sha256"]==based
    prior=selection["source_configured_33_mm_bytes_sha256"]
    assert R("configuration-create")["integrated_sha256"]==prior
    assert R("configuration-reopen-full")["archive_sha256"]==prior
    assert R("configuration-reopen-full")["initial_operating"]["body_count"]==563
    config=R("configuration-reopen")
    assert config["archive_sha256"]==based and config["exact_operating_return"]
    assert set(config["mode_results"])=={"Operating","Service","Service with tilted pack"}
    assert R("geometry-control-parity")["archive_sha256"]==based
    audit=read(AUDIT/"proof-ledger.json")
    modeled_fasteners=screw_names(model)
    assert modeled_fasteners==screw_names(BASE) and len(modeled_fasteners)==54
    whole=R("whole-traversal-33-mm")
    assert whole["archive_sha256"]==based and whole["native_default_restored_exactly"]
    assert whole["default_open_body_count"]==whole["service_open_body_count"]==563
    assert len(whole["forward"])==9 and all(r["exact_native_match"] for r in whole["reverse"])
    phases={}
    for stage in (*"ABCDEFGH","bay"):
        data=R(f"service-{stage}")
        assert data["archive_sha256"] in (prior,based) and data["restored_neutral_native_measurements"]
        assert stage not in "GH" or data["archive_sha256"]==based
        assert len(data["steps"])==len(data["restore"])
        phases[stage]={"steps_and_exact_native_return":len(data["steps"]),
                       "all_step_undos_equal":all(r["native_measurements_exact"] for r in data["restore"]),
                       "archive_scope":"selected native bodies and pose controls",
                       "native_readback_archive_sha256":data["archive_sha256"],
                       "bound_to_selected_bytes_via_33_mm_equivalence":data["archive_sha256"]==prior,
                       "receipt":f"receipts/service-{stage}.json"}
    shoulder = read(BAY/"receipts/qualified-shoulder.json")
    stub = shoulder["legs"]["right supported stub and captive bearing out"]
    screw_scope = [r for r in stub["tested"] if r["moving"]=="ShoulderRCouplingScrew"]
    assert len(screw_scope)==2 and all(r["start_mm"]==[.27,0,0] and r["status"]=="clear" for r in screw_scope)
    [stub_step] = [r for r in R("service-bay")["steps"] if r["label"]=="stub and captive bearing out"]
    assert abs(stub_step["source_center_residual_mm"]["ShoulderRCouplingScrew"][0]-.27)<1e-9
    hand=R("left-hand-occt")["attempts"][0]
    assert hand["body"]=="HandLPart019" and hand["offset_mm"]==[0,-2,0]
    fixed=R("native-fixed")["pairs"]
    assert len(fixed)==11
    fixpairs=[]
    for proof in fixed:
        pair=proof["pair"]
        row={"pair":pair,"previous_V6_overlap_mm3":proof["source_positive_mm3"],
              "rechecked_exact_overlaps_mm3":[o["volume_mm3"] for r in proof["candidate"].get("exact",[])
                  for o in r.get("native",{}).get("overlaps",[])],
              "classification":"unqualified local solid overlap"}
        if pair==["ConnectedTrialFrame","HandLAnchorScrew001"]:
            row["classification"]="nominal ground-thread intersection. Exact retained shank, pilot and loaded underhead witnesses. Hardware fit open."
        if proof["candidate"].get("kernel_unresolved"):
            row["kernel_unresolved"]=proof["candidate"]["kernel_unresolved"]
        fixpairs.append(row)
    ws=R("native-switch")["switches"]
    for rows in ws.values():
        assert rows[-1]["neutral_restored_exactly"] and len(rows)==17
    ws_data=R("ws-continuous-strike").get("continuous",{})
    continuous={}
    for name,row in ws_data.items():
        continuous[name]={"approach_endpoint":row.get("cradle_endpoint_contact_zone"),
              "covered":{n:len(r["certified"]) for n,r in row["continuous_cells"].items()},
              "unresolved":{n:len(r["unresolved"]) for n,r in row["continuous_cells"].items()}}
    complete_ws=all(
        len(continuous.get(n,{}).get("covered",{}))==5 and
        not any(continuous[n]["unresolved"].values()) for n in ws)
    contact_ws=all(
        len(continuous.get(n,{}).get("covered",{}))>=3 and
        all(v==0 for k,v in continuous[n]["unresolved"].items() if k.startswith("cradle vs")) for n in ws)
    peers={}
    for group in ("main-side","pitch","hand-left","hand-right","mini"):
        data=R(f"changed-peers-{group}")
        poses=data.get("poses",[])
        peers[group]={"poses":len(poses),
            "count_of_sampled_candidate_pairs":sum(r["total_pair_candidates"] for r in poses),
            "count_of_exact_pair_calls":sum(len(r["tested_exact_or_unresolved"]) for r in poses),
            "neutral_restored":data.get("neutral_restored_exactly",False),
            "receipt":f"receipts/changed-peers-{group}.json" if data else None}
    mini=R("mini560-connected-repark")
    chord_shortfall={r["housing_pose"]:{lane:v[-1]["shortfall_mm"] for lane,v in r["lanes"].items()}
                    for r in mini["results"]}
    locks=read(HAND/"receipts/indexed-service-geometry.json")["HandL"]
    package_sources={
        str(path.relative_to(OUT)):digest(path) for path in (
            V6/"Ø220-Combined-V6-REVIEW.sc",V6/"proof-ledger.json",V6/"README.md",V6/"run.sh",
            BAY/"Ø220-Loaded-Right-Bay-TRIAL.sc",BAY/"merge-recipe.json",BAY/"proof-ledger.json",BAY/"run.sh",
            HAND/"Ø220-V6-Hand-OPERATING.sc",HAND/"Ø220-V6-Hand-INDEXED.sc",
            HAND/"source-id-map.json",HAND/"proof-ledger.json",HAND/"run.sh",
            MINI/"Ø220-V6-Mini560-33-Service-SCOPE.sc",MINI/"Ø220-V6-Mini560-29-Service-SCOPE.sc",
            MINI/"source-id-patch-map.json",MINI/"proof-ledger.json",MINI/"run.sh",
            AUDIT/"proof-ledger.json",AUDIT/"receipts/10-witnesses.json",AUDIT/"receipts/13-switch-stroke.json",AUDIT/"SHA256SUMS")}
    service_controls=R("selected-service-positive-controls")
    assert service_controls["archive_sha256"]==based and service_controls["blocked_pose_inhibited"]
    premature_fork=[p["volume_mm3"] for x in service_controls["premature_fork_addition"]["exact"]
                    for p in x["native"]["overlaps"]]
    assert len(premature_fork)==1 and premature_fork[0]>390
    hand_fixed = R("left-anchor-escort")
    assert hand_fixed["stations"]
    result={
        "schema":"Ø220 Ball integrated CAD checkpoint / 1",
        "archive":str(model.relative_to(OWN)),"archive_sha256":based,"host":"pop-os",
        "solidcraft":"0.51.2","release_status":"open; internal checkpoint only",
        "33_mm_selection_receipt":"receipts/selected-33-mm.json",
        "source_pins":package_sources,
        "installed_peer_authority":{"sealed":True,"replay":"staged replays matched; combined baseline rerun was interrupted in invariant phase",
             "source_bytes_only":audit["archive_sha256"],"moving_envelope_candidates_remaining":4012,
             "invariant_pairs_awaiting_successful_exact_result":1014,
             "raw_census":"../solidcraft-220-close-installed-peers/pair-status.tsv.gz"},
        "gates":{
            "native_configuration":{"status":"nominal saved native verification complete",
                "full_archive_first_open_live_body_count":whole.get("default_open_body_count"),
                "configured_33_mm_predecessor_full_open_live_body_count":563,
                "selected_scope":"receipts/selected-33-mm.json","preview_and_activate_from_saved_projection":list(config["mode_results"]),
                "actual_belts_per_side":1,"all_signed_edit_settings_restored":True,
                "same_named_fastener_inventory_count":54,
                "full_archive_activated_service":whole.get("service_open_body_count")==563,
                "scope":"Native configuration activations, edits and measured return from final-byte standalone projections. Complete archive traversal has its own receipt."},
            "main_side_both_pitch_and_WS_gearing":{"status":"sealed per-mesh proofs rebound",
                "receipt":"receipts/geometry-control-parity.json", "changed_peers_samples":peers},
            "service_A_to_H_and_right_bay":{"status":"nominal native edit and restore checked, release prerequisites remain open",
                "phase_receipts":phases,"bay_members_source_count":108,
                "full_archive_cumulative_phases_read":len(whole.get("forward",[])),
                "full_archive_cumulative_phase_restores":len(whole.get("reverse",[])),
                "full_archive_restored":whole["native_default_restored_exactly"],
                "fresh_complete_document_receipt":"receipts/whole-traversal-33-mm.json",
                "bay_travel_mm":[[16,0,0],[0,0,-100],[0,-180,0]],
                "shaft_and_shoulder_first":True,
                "known_source_station_difference":"After +X0.27 backoff, cumulative native screw center is +0.27 mm relative to the isolated stub readback. The separate swept-clearance proof starts with that exact +X0.27 mm screw backoff.",
                "coupling_screw_sealed_sweeps":screw_scope,
                "premature_H_fork_positive_mm3":premature_fork[0],
                "fixture_notes":"The H fork and screws start hidden at park. Show them for G→H placement. Their native stage offset controls are editable.",
                "models_technically_conditional":["A shell support and arm preconditions","C XT60 full physical release",
                    "F Steck leads","G physical wire release","H fork/support after G"]},
            "left_Hand_service":{"status":"blocked","local_journal_frame_mm3":hand["peers"]["ConnectedTrialFrame"]["overlap_mm3"],
                "local_journal_indexed_belt_mm3":hand["peers"]["HandLPart010"]["overlap_mm3"],
                "lower_journal_offset_mm":[0,-2,0],"alternate_lower_and_upper_dogleg_receipt":"receipts/left-hand-occt.json",
                "short_anchor_receipt":"receipts/left-anchor-escort.json",
                "source_short_screw_overlap_at_Y0p5_mm3":locks["indexed_belt_vs_short_anchor_positive_Y_withdrawal_mm3"]["0.5"],
                "affected":["indexed HandL teardown","left carrier/journal removal","closed HandL belt exchange and reverse"],
                "load_path":"Sealed left frame relief and short head preserve existing shaft, bronze and Pitch cartridge registers. No alternate release edits were landed."},
            "Mini560_installed":{"status":"nominal indexed CAD fit; hardware check open",
                "selected_PCB_nominal_mm":[33,18],"four_original_screws":True,
                "29_mm_variant_in_model":False,
                "drawing":"Selected photograph-derived Mini560 Pro outline with its original input datum and keyed 33 mm tray.",
                "wire_centerline_mm":[161.99936985717022,155.83154143441237],"retained_battery_leads_mm":[80,80],
                "actual_PCB_outline_hole_polarity_underside_and_pin_legend_measured":False},
            "Mini560_G_connected_service":{"status":"blocked",
                "shortfall_mm_at_80_mm_park":chord_shortfall,"receipt":"receipts/mini560-connected-repark.json",
                "current_native_G_gate":"Conditional two-lead separation at one guide plane. The continuous installed geometry is unchanged.",
                "physical_release_requirements":["real current-rated two-pole disconnect plus supported housing",
                     "strain relief and independent capture","actual current/pin/polarity/insulation qualification",
                     "Steck and Mini560 output handling","board/guide print fit and service-load qualification"],
                "affected":["connected G transfer of selected 33 × 18 mm PCB","physical G→H service","all downstream supported right-bay work"]},
            "WS_switch":{"status":("nominal cradle stroke continuous; stock switch housing overlap still open"
                                  if contact_ws else "native strike samples pass; continuous closure still open"),
                "travel_signed_deg":[-90,90],"stroke_mm":[0,.39],"continuous":continuous,
                "internal_pair_continuity_complete":complete_ws,
                "stock_endpoint_plunger_housing_overlap_mm3":[3.335668582996282,3.335668582996278],
                "stock_model_provenance":"Parent source check reports generic 6 × 6 mm external-envelope construction in CAD/generator/ballgen.py lines 347–359. That file is outside this remote staged workspace. The modeled stock hull is retained and gives no measured internal guide or switch part identity. Legacy v2 endstop data do not constrain the Ø220 WS range.",
                "unlanded_guide_pocket_trial":"receipts/ws-housing-pocket-trial.json",
                "hypothesis_status":"A Ø3.34 mm trial guide pocket removed about 3.697 mm³ from each switch housing, preserved the modeled housing-to-keeper gap and gave about 0.020 mm clearance. The purchased switch cavity and loads remain unmeasured.",
                "native_stations_and_positive_controls":"receipts/native-switch.json",
                "original_free_height_controls_mm3":[.002871971417130147,3.3356645397652955],
                "physical_function":"soldered switch actuation, preload, return spring, stroke/load tolerance and electrical actuation unmeasured"},
            "fixed_peer_overlaps":{"status":"10 unqualified solid overlaps and 1 witnessed nominal thread interface", "pairs":fixpairs},
            "remaining_installed_mixed_motion":{"status":"unqualified scopes remain",
                "note":"Earlier 4,012 moving envelope crossings are candidate domains. Earlier 1,014 invariant pairs need an exact result. The candidate-specific edited scopes leave untested pairs and mixed configurations."},
            "physical_release":{"status":"open","gates":["XT60 actual continuity loss and complete 5 mm keyed disengagement",
                "strain relief and harness bend under load","board outline/pin and insulation qualification","print fit, retention, service loads and running loads"]},
        },
        "historical_work_in_progress":{"ws-occt-stations.json":"Initial OCCT bisection ended at its wall limit. Replaced by the complete two-sided continuous cradle proof and native stroke receipt.",
            "changed-peers-hand-left-first-pass.json":"Full-frame pair hit the native wall limit, followed by exact continuous cover rebinding and focused native peer queries."},
        "receipts":{str(p.relative_to(OWN)):digest(p) for p in sorted(RECEIPTS.iterdir()) if p.is_file()},
    }
    write(OWN/"proof-ledger.json",result)


if __name__=="__main__":
    make(Path(sys.argv[1]).resolve())
