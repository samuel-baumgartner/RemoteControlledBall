"""Rebind reusable proofs to the saved candidate and retain unresolved scopes."""
from pathlib import Path
import sys

from integrate import BASE, BAY, DRIVES, HAND, INDEX, MINI, OPER, OUT, digest, doc, index, read, write

MAIN = OUT/"solidcraft-220-v6-main-side-continuous"
PITCH = OUT/"solidcraft-220-v4-pitch-motion"
WS = OUT/"solidcraft-220-v5-wired-ws-integrated"
AUDIT = OUT/"solidcraft-220-close-installed-peers"


def main(source, destination, source_map):
    d,b,o,i=map(doc,(source,BASE,OPER,INDEX))
    ids, base, belt, indexed = (index(r,"features") for r in (d,b,o,i))
    params, base_params = (index(r,"params","name") for r in (d,b))
    assert all(params[n]["expr"] == base_params[n]["expr"] == "0 deg" for n in DRIVES)
    assert [r for r in d["features"] if r["name"].startswith("Source pose tier")] == [
        r for r in b["features"] if r["name"].startswith("Source pose tier")]
    native_refs=[r for r in b["features"] if r["name"].startswith(("Pack ","Converter ")) and r["type"]=="revolve"]
    assert len(native_refs)==24 and all(ids[r["id"]]==r for r in native_refs)
    for tag,r in source_map["hand_belts"].items():
        stock=ids[r["indexed_feature"]]
        assert {**stock,"suppressed":False}==indexed[r["indexed_feature"]]
        sketch,extrude = ids[r["operating_sketch"]], ids[r["operating_feature"]]
        assert {**sketch,"id":r["operating_source_sketch"]}==belt[r["operating_source_sketch"]]
        assert {**extrude,"id":r["operating_source_feature"],"sketch":r["operating_source_sketch"],
                "body_names":[r["indexed_body"]]}==belt[r["operating_source_feature"]]
    assert ids[290]==indexed[290]
    assert all(ids[n]==index(doc(BAY),"features")[n] for n in (206,20023,20024,1673))
    d_components,d_occurrences=(index(d,k) for k in ("components","occurrences"))
    pitch_refs=read(PITCH/"merge-source-map.json")["engaged_operands"]
    for n,r in pitch_refs.items():
        f=r["import"]
        assert ids[f["id"]]==f,n
        for old in r["timeline"]:
            new = ids[old["id"]]
            if new != old:
                assert old["id"] == 1673
                assert new["bodies"] == [*old["bodies"],"HandRUpperJaw","HandRUpperJawM12_1","HandRUpperJawM12_2"] or set(new["bodies"]) == set(old["bodies"]) | {"HandRUpperJaw","HandRUpperJawM12_1","HandRUpperJawM12_2"}
                assert {**new,"bodies":old["bodies"]} == old

        for anc in r["ancestry"]:
            assert d_components[anc["component"]["id"]]==anc["component"]
            assert d_occurrences[anc["occurrence"]["id"]]==anc["occurrence"]
    main_ledger=read(MAIN/"proof-ledger.json")
    main_names={n for row in main_ledger["main_side_meshes"].values() for n in row["pair"]}
    main_sources={n:f for f in b["features"] for n in f.get("body_names",[]) if n in main_names}
    assert len(main_sources)==6 and all(ids[r["id"]]==r for r in main_sources.values())
    ws=read(WS/"receipts/ws-certificate-binding.json")
    w_core=list(ws["identical_signature_by_body"])
    w_sources={n:f for f in b["features"] for n in f.get("body_names",[]) if n in w_core}
    assert set(w_core)==set(w_sources) and all(ids[r["id"]]==r for r in w_sources.values())
    assert sum(r["cells"] for r in ws["gear_sectors"])==3840
    mini_delta=read(MINI/"source-id-patch-map.json")["33"]
    assert all(ids[r["id"]]==r for r in mini_delta["append_features_in_order"] if 29001<=r["id"]<=29022)
    wire=read(V6_PARITY)
    physical_wires=wire["native_pack_lengths_mm"]
    assert all(abs(n-80)<1e-8 for row in physical_wires.values() for n in row.values())
    audit=read(AUDIT/"proof-ledger.json")
    counts=audit["installed_material_status_counts"]
    # Operating geometry and reposed fixture deltas are deliberately listed
    # individually. The earlier graph remains input evidence where both
    # operands and their motion are unchanged.
    changed_current={n:r for n,r in ids.items() if n not in base or r!=base[n]}
    rows={r["name"]:r for r in d["features"]}
    installed_fixed=[]
    original_witnesses=read(AUDIT/"receipts/10-witnesses.json")
    anchor=read(HAND/"receipts/interfaces.json")["screw"]
    for w in original_witnesses["witnesses"]:
        a,c=w["pair"]
        if "SwitchPlunger" in a+c:
            continue
        classification="unqualified local overlap pending interface witness"
        if {a,c}=={"HandLAnchorScrew001","ConnectedTrialFrame"}:
            classification="nominal ground-thread overlap, shank and underhead bearing verified, hardware fit pending"
        installed_fixed.append({"pair":w["pair"],"V6_overlap_mm3":w["overlap_mm3"],
            "classification":classification,"local_source_window_mm":w["local_inspection_window_mm"],
            "stable_source_operands":w["operands"]})
    write(destination,{"archive_sha256":digest(source),"unchanged_drive_records":list(DRIVES),
        "main_side_mesh_source_feature_ids":{n:r["id"] for n,r in main_sources.items()},
        "main_side_status":"sealed mesh operands and signed operating timelines rebound. Mixed peer qualifications remain scoped.",
        "pitch_gear_feature_ids":{n:r["import"]["id"] for n,r in pitch_refs.items()},
        "pitch_status":"all four sealed pitch mesh authorities rebound with exact import, placed timeline and ancestry",
        "ws_gear_feature_ids":{n:r["id"] for n,r in w_sources.items()},"ws_gear_sectors":30,"ws_gear_cells":3840,
        "ws_status":"sealed gear evidence rebound. Plunger stroke and replacement wire peer pairs remain separately scoped.",
        "hand_rebound":{"circulating_operands":"exact stock profiles and widths, independent and signed mixed proof scopes",
                        "indexed_operands":"exact stock import and right-bench placement",
                        "left_frame_and_anchor":"exact landed relief and head trim",
                        "open_external_pairs":{k:{field:v for field,v in r.items() if field == "all-rotary-operands"}
                                               for k,r in read(HAND/"receipts/peer-narrow.json").items()}},
        "wire_rebound":{"correction_arcs":24,"upstream_battery_centerline_mm":physical_wires,
                        "pad_side_records":"exact 33/29 common-input source route"},
        "changed_feature_ids":sorted(changed_current),
        "earlier_census":{"archive_sha256":audit["archive_sha256"],"status_counts":counts,
                          "open_moving_envelopes":4012,"unresolved_invariant":1014,
                          "complete_candidate_combined_peer_audit":False},
        "earlier_fixed_witnesses":installed_fixed,
        "verified_short_anchor_thread_and_bearing":{"world_bearing_plane_Y_mm":anchor["bearing_Y_mm"],
             "annulus_mm2":anchor["bearing_area_mm2"],"ground_intersection_mm3":anchor["old_new_shank_common_with_installed_frame_mm3"]},
    })


V6_PARITY = BASE.parent/"receipts/parity.json"
if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),read(sys.argv[3]))
