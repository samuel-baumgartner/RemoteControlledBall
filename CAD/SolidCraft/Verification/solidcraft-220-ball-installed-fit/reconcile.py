"""Promote only complete or pose-qualified evidence and publish a complete pair ledger."""
from collections import Counter
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

from census import PASS, rows_gz, write_gz
from current import BASE, CONTROLS, MODEL, OLD, OWN, WORK, digest, live, mode_doc, read, write

CLEAR = PASS | {"current_guarded_envelope","current_shell_full_roll_clear",
                "current_invariant_guarded_clear","current_mixed_domain_clear"}


def keyset(stem):
    return sorted(WORK.glob(stem))


def evidence():
    native={r["pair_id"]:r for f in keyset("witness-native-*.json") if (r:=read(f))["qualified"]}
    result={}
    for path in sorted([*keyset("shell-*-exact.json"),*keyset("shell-*-annular.json"),
                        *keyset("garm-*-exact.json"),*keyset("moving-*-exact.json")],
                       key=lambda f:("annular" in f.name,f.name)):
        payload=read(path)
        assert payload["archive_sha256"] == digest(MODEL)
        for r in payload["results"]:
            key=r["pair_id"]
            kind=r["kind"]
            value=""
            positive=kind=="moving_positive_overlap"
            if kind=="continuous_shell_clear":
                status="current_shell_full_roll_clear"
            elif kind=="continuous_mixed_clear":
                status="current_mixed_domain_clear"
            elif kind=="separated":
                status,value="current_invariant_guarded_clear",r["gap_floor_mm"]
            elif kind=="nominal_contact":
                status,value="current_invariant_nominal_contact",r["common_mm3"]
            elif kind=="positive_overlap":
                status,value="current_invariant_positive_overlap",r["overlap_mm3"]
            elif positive and key in native:
                status,value="current_moving_admissible_overlap",r["witness"]["overlap_mm3"]
            elif positive:
                status="open_moving_witness_native_pose_unqualified"
            elif kind in {"open_shell","open_mixed"}:
                status="open_moving_partial_exact"
            elif kind in {"open_shell_kernel","open_exact_kernel"}:
                status="open_kernel_unresolved"
            elif kind in {"open_under_guard","subthreshold_overlap"}:
                status="open_invariant_under_guard"
            else:
                raise ValueError((path,kind))
            result[key]=(status,value,path.name)
    return result


def source_map(receipts):
    d=mode_doc()
    bodies=live(d)
    inventory=read(WORK/"current-inventory.json")["bodies"]
    result={}
    with ZipFile(MODEL) as z:
        for n,f in bodies.items():
            blobs={k:v for k,v in f.items() if k.endswith("_blob") and v}
            assert all(v in z.namelist() for v in blobs.values()),n
            result[n]={"feature_id":f["id"],"component_id":f.get("component"),
                       "definition_type":f["type"],"defining_archive_blobs":blobs,
                       "frozen_recipe_sha256":inventory[n]["current_frozen_recipe_sha256"],
                       "placement_law":inventory[n]["ordered_rigid_law"]}
    from core import V2
    from shell import FC
    frame_files=[OWN.parent/"solidcraft-220-v5-wired-ws-integrated/frame-753-wired-ws.brep",
                 OWN.parent/"solidcraft-220-close-hand-operation/HandLPhaseRelief.step"]
    return {"archive":"internal/Ø220-Ball.sc","archive_sha256":digest(MODEL),
            "projection":"Native replay.projection retains the source features, tools, ancestry and exact Operating or Service row. Transfer receipts bind selected poses to the full saved archive.",
            "native_geometry":"Fresh SolidCraft 0.51.2 one-body STEP export, followed by OCCT 7.8.1 solid, volume, centroid and exact bounds checks.",
            "exception_sources":{
                "ConnectedTrialFrame":{"method":"archived exact stock minus archived native relief, validated against saved native frame",
                    "inputs":[{"file":str(p.relative_to(OWN.parent.parent)),"sha256":digest(p)} for p in frame_files]},
                "InstalledPiece292":{"method":"exact V2 world-placed BREP from byte-identical reimport of the embedded right shell",
                    "freecad":str(FC.relative_to(OWN.parent.parent)),"sha256":digest(FC),
                    "placement_identity":str((V2/"physical-inventory.json").relative_to(OWN.parent.parent)),
                    "fidelity_receipt_sha256":digest(OLD/"receipts/03-shell-fidelity.json")},
                "InstalledPiece140":{"method":"actual saved STEP payload verified against native bounds, volume and centroid. Fresh STEP round-trip invalid in OCCT.",
                    "payload":result["InstalledPiece140"]["defining_archive_blobs"]["step_blob"]}},
            "bodies":result,"pose_export_receipts":sorted(receipts)}


def geometry_files(value):
    if isinstance(value,dict):
        return {n for item in value.values() for n in geometry_files(item)}
    if isinstance(value,list):
        return {n for item in value for n in geometry_files(item)}
    if isinstance(value,str) and value.endswith(".brep") and "/" not in value:
        return {value}
    return set()


def build(target):
    target.mkdir(exist_ok=True)
    (target/"receipts").mkdir(exist_ok=True)
    (target/"geometry").mkdir(exist_ok=True)
    drafted=rows_gz(WORK/"screen.tsv.gz")
    proofs=evidence()
    indexed={x["pair_id"]:x for x in drafted}
    assert len(indexed)==563*562//2
    for key,(status,value,path) in proofs.items():
        item=indexed[key]
        if item["status"] in CLEAR:
            assert "positive_overlap" not in status and "admissible_overlap" not in status,(item,status)
            continue
        if item["status"] not in {"open_moving","open_invariant"}:
            continue
        item.update(status=status,gap_floor_mm_or_overlap_mm3=value,evidence="receipts/"+path)
    write_gz(target/"pair-status.tsv.gz",drafted)
    counts=Counter(x["status"] for x in drafted)
    installed=[r for r in drafted if r["role_a"]==r["role_b"]=="installed"]
    material=Counter(r["status"] for r in installed)
    open_moving=Counter(r["relative_commands"] for r in installed if r["status"].startswith("open")
                        and r["relative_commands"])
    open_invariant=[r for r in installed if r["status"].startswith("open") and not r["relative_commands"]]
    reference=read(WORK/"screen-summary.json")
    scoped_counts={}
    for kind in ("shell","garm","moving"):
        scope=read(WORK/f"{kind}-scopes.json")
        expected={r["pair_id"] for t in scope["tasks"] for r in t["pairs"]}
        present={r["pair_id"] for f in keyset(f"{kind}-*-exact.json") for r in read(f)["results"]}
        scoped_counts[kind]={"scheduled":len(expected),"attempted":len(expected&present),
                             "uncovered_pair_ids":sorted(expected-present),
                             "scoped_dispositions":dict(Counter(proofs[k][0] for k in expected if k in proofs))}
    historical=Counter()
    by_name={(r["name_a"],r["name_b"]):r for r in drafted}
    for r in rows_gz(OLD/"pair-status.tsv.gz"):
        if not (r["role_a"]==r["role_b"]=="installed" and
                r["relative_commands"]=="ShellRoll" and r["status"]=="open_moving_envelope"):
            continue
        row=by_name.get((r["name_a"],r["name_b"]))
        if row is None:
            historical["inactive_or_replaced"]+=1
        elif row["status"] in CLEAR:
            historical["current_clear"]+=1
        elif "overlap" in row["status"]:
            historical["current_overlap"]+=1
        else:
            historical["open_other_disposition"]+=1
    assert sum(historical.values())==97
    current_positive=[r for r in drafted if r["status"] in
                      ("current_invariant_positive_overlap","current_moving_admissible_overlap")]
    relevant_files = ["current-inventory.json","screen-summary.json","interfaces-exact.json","pilot-trials.json",
                      "interfaces.json","service-B.json","service-D.json","service-exact.json","shell-scopes.json","garm-scopes.json",
                      "moving-scopes.json","positive-poses-plan.json"]
    for pattern in ("shell-??.json","shell-x??.json","garm-??.json","moving-??.json","moving-x??.json",
                    "*-exact.json","shell-*-annular.json","witness-native-*.json"):
        relevant_files.extend(f.name for f in keyset(pattern))
    referenced=set()
    for name in sorted(set(relevant_files)):
        src=WORK/name
        assert src.is_file(),name
        shutil.copyfile(src,target/"receipts"/name)
        referenced.update(geometry_files(read(src)))
    for name in sorted(referenced):
        shutil.copyfile(WORK/"audit-geometry"/name,target/"geometry"/name)
    transfers=[f for f in relevant_files if f.startswith(("garm-","moving-","shell-","service-"))
               and not f.endswith(("-exact.json","-scopes.json","-annular.json"))]
    write(target/"source-map.json",source_map(set(transfers)))
    summary={"schema":"rcball/installed-fit-audit/1","archive_sha256":digest(MODEL),
             "source_baseline_manifest_sha256":digest(BASE/"SHA256SUMS"),
             "old_pair_census_sha256":digest(OLD/"pair-status.tsv.gz"),
             "model_disposition":"byte-identical pinned baseline. Both pilot cuts are scratch-only.",
             "live_bodies":563,"total_pairs":len(drafted),"installed_pairs":len(installed),
             "all_status_counts":dict(sorted(counts.items())),
             "installed_status_counts":dict(sorted(material.items())),
             "rebound_old_passes":reference,"bounded_scope_counts":scoped_counts,
             "old_scope_reference":{"installed_moving_open":4012,"installed_invariant_pending":1014,
                                    "pure_ShellRoll_dispositions_for_97_old_pairs":dict(historical)},
             "new_positive_pairs":current_positive,
             "domain":{"control_order":list(CONTROLS),"WS_deg":[-90,90],
                       "non_WS":"all real commands modulo exact rational kinematic periods",
                       "per_pair":"relative_domain_deg column lists representative periods after common outer factors cancel",
                       "service":"as-saved Operating service variables stationary for operating census",
                       "numeric_mm":{"envelope_per_body":.012,"shell_combined":.024,
                                     "exact_guarded_crop":.012,"crop_margin":.05,
                                     "positive_volume_mm3":2e-6}},
             "ranked_open_work":[{"commands":a,"installed_open_pairs":b} for a,b in open_moving.most_common()],
             "open_invariant_count":len(open_invariant),
             "invariant_next":"Prioritize other compact old kernel failures and open invariant contacts. Rank by overlap of guarded local windows and ability to validate exact operand fidelity.",
             "fastener_hardware_gate":"The envelope has no resolved flank, root, runout, drill-point, thread lead, torque or load model. The open-sided radial wall, Shield 2 underhead gap and altered entry load path require physical qualification.",
             "service":{"unchanged_G_and_H":"baseline clean replay receipt",
                        "exact_B_and_D":"five local forward/return legs",
                        "distinct_open_items":["HandL blocked journal and indexed belt teardown",
                                               "connected Mini560 lead crossover"]},
             "acceptance":"Census partial. Pending and past wall-time failures remain uncovered."}
    write(target/"proof-ledger.json",summary)
    print("Published",len(drafted),"pairs,",len(installed),"material,",len(current_positive),"new positive IDs",flush=True)


if __name__=="__main__":
    build(Path(sys.argv[1]))
