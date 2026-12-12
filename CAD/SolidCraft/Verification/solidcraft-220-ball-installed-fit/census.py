"""Rebind installed proofs and screen every current unordered pair."""
from collections import Counter
from gzip import GzipFile, open as gzopen
from io import TextIOWrapper
from itertools import combinations
import csv

from current import (BASE, CONTROLS, FRAME, GUARD, MODEL, OLD, OWN, SHELLS, WORK,
                     canonical, digest, initial, law, live, mode_doc, norm, old_doc,
                     padded, read, reduced, serial, write)
from screen import broad

PASS = {"broad_separated","invariant_separated","shell_continuous_separated",
        "certified_clear","adaptive_envelope_separated","adaptive_native_separated"}
INHERIT = PASS | {"invariant_nominal_contact","invariant_shell_seam_zero_common",
                  "nominal_contact_gate","invariant_positive_overlap","moving_admissible_overlap"}
MOVING_GROUPS = [{f"Side{s}Input",f"Pitch{s}Input",*hand}
                 for s in "LR" for hand in ((),(f"Hand{s}Input",))]


def rows_gz(path):
    with gzopen(path, "rt", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_gz(path,rows):
    with path.open("wb") as raw, GzipFile(fileobj=raw,mode="wb",mtime=0,filename="") as stream:
        with TextIOWrapper(stream,encoding="utf-8",newline="") as f:
            w = csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


def partitions(a,b,drives,nonlinear,unsupported):
    ma,mb = reduced(drives.get(a,()),drives.get(b,()))
    cell = initial(ma+mb)
    controls = {n for n,(lo,hi) in zip(CONTROLS,cell,strict=True) if lo != hi}
    if a in nonlinear or b in nonlinear:
        controls.add("WS")
        cell = cell[:-1]+((-90,90),)
    if a in unsupported or b in unsupported:
        controls.add("unsupported")
    return ma,mb,cell,tuple(n for n in (*CONTROLS,"unsupported") if n in controls)


def role(n,old):
    if n in old:
        return old[n]["role"]
    if n=="Mini560 provisional component envelope":
        return "component_allowance"
    if "jacket" in n or " pad exit " in n or "circulating" in n:
        return "installed"
    return "current_unclassified"


def measurement_matches(a,b):
    if isinstance(a,dict):
        return isinstance(b,dict) and a.keys()==b.keys() and all(
            measurement_matches(a[k],b[k]) for k in a)
    if isinstance(a,list):
        return isinstance(b,list) and len(a)==len(b) and all(
            measurement_matches(x,y) for x,y in zip(a,b,strict=True))
    if isinstance(a,float) and isinstance(b,(int,float)):
        return abs(a-b)<=1e-8
    return a==b


def measure():
    d = mode_doc()
    current = live(d)
    drives, nonlinear, unsupported = law(d)
    old_inventory = read(OLD/"receipts/01-inventory.json")["bodies"]
    measurements = read(WORK/"native.json")["measurements"]
    archived_metrics = read(OLD/"receipts/02-native-parity.json")["measurements"]
    assert measurements.keys() == current.keys()
    result = {}
    for n,f in sorted(current.items()):
        s = old_inventory.get(n)
        current_law = serial(drives.get(n,()))
        frozen = canonical(norm(d,n,drives.get(n,()),n in nonlinear))
        metrics_exact = n in archived_metrics and measurements[n] == archived_metrics[n]
        metrics_match = n in archived_metrics and measurement_matches(measurements[n],archived_metrics[n])
        equivalent = bool(s and (s["feature_id"],s["component_id"]) == (f["id"],f.get("component"))
                          and s["installed_pose_recipe_sha256"] == frozen
                          and s["operating_law"] == current_law
                          and n not in nonlinear and n not in unsupported and metrics_match)
        result[n] = {"feature_id":f["id"],"component_id":f.get("component"),
                     "old_feature_id":s["feature_id"] if s else None,
                     "current_frozen_recipe_sha256":frozen,
                     "old_frozen_recipe_sha256":s["installed_pose_recipe_sha256"] if s else None,
                     "ordered_rigid_law":current_law,"nonlinear_law":nonlinear.get(n),
                     "unsupported_feature":unsupported.get(n),"role":role(n,old_inventory),
                     "exact_native_neutral_metrics_match":metrics_exact,
                     "neutral_metrics_agree_within_1e_8":metrics_match,
                     "equivalent_to_old_archive":equivalent}
    return result,measurements,drives,nonlinear,unsupported


def make():
    state,native,drives,nonlinear,unsupported = measure()
    write(WORK/"current-inventory.json", {"archive_sha256":digest(MODEL),
          "control_order":CONTROLS,"guard_mm":GUARD,
          "bodies":state,"metrics":native})
    print("Rebound",sum(r["equivalent_to_old_archive"] for r in state.values()),
          "unsupported",unsupported,"nonlinear",list(nonlinear),flush=True)
    old_rows = rows_gz(OLD/"pair-status.tsv.gz")
    indexed = {(r["name_a"],r["name_b"]):r for r in old_rows}
    witnesses = read(BASE/"receipts/installed-witnesses.json")["witnesses"]
    existing = {tuple(sorted(r["archived"]["pair"])):r for r in witnesses}
    boxes = {n:padded(r) for n,r in native.items()}
    for n in nonlinear:
        a,b = boxes[n]
        boxes[n] = (a,(*b[:2],b[2]+.39))
    census, shell, moving, invariant = [], [], [], []
    inherited, lost = Counter(), Counter()
    historical_invariant = Counter()
    for old in old_rows:
        a,b = old["name_a"], old["name_b"]
        if old["role_a"] != "installed" or old["role_b"] != "installed":
            continue
        if old["status"] == "invariant_kernel_unresolved" and any(n in {"InstalledPiece115","InstalledPiece140"} for n in (a,b)):
            historical_invariant["GArm_kernel_unresolved"] += 1
        if old["status"] in PASS and not all(state.get(n,{}).get("equivalent_to_old_archive") for n in (a,b)):
            why = "inactive_or_replaced" if set((a,b))-state.keys() else "changed_or_unestablished"
            lost[why] += 1
    for a,b in combinations(sorted(state),2):
        old = indexed.get((a,b),{})
        ids = sorted((state[a]["feature_id"],state[b]["feature_id"]))
        key = f"{ids[0]}:{ids[1]}"
        ma,mb,cell,commands = partitions(a,b,drives,nonlinear,unsupported)
        status, value, basis = "", "", ""
        match = bool(old and all(state[n]["equivalent_to_old_archive"] for n in (a,b))
                     and (int(old["feature_a"]),int(old["feature_b"])) ==
                         (state[a]["feature_id"],state[b]["feature_id"]))
        if match and old["status"] in PASS and old["role_a"] == old["role_b"] == "installed":
            inherited[old["status"]] += 1
        row = existing.get((a,b))
        if row and row.get("candidate_overlap_mm3",0)>2e-7:
            status,value,basis = "invariant_positive_shaft_envelope",row["candidate_overlap_mm3"],"baseline installed-witnesses.json"
        elif row and row.get("candidate_overlap_mm3") == 0 and not commands:
            status,basis = "invariant_zero_common", "baseline installed-witnesses.json"
        elif "reference" in (state[a]["role"],state[b]["role"]):
            status = "reference_relationship"
        elif match and old["status"] in INHERIT:
            status,value,basis = old["status"],old["gap_floor_mm_or_overlap_mm3"],"old pair census, dual operand parity"
        elif "unsupported" not in commands and (proof := broad(boxes[a],boxes[b],ma,mb,cell)):
            status,value,basis = "current_guarded_envelope",round(proof[1],10),proof[0]
        else:
            status = "open_moving" if commands else "open_invariant"
            info = {"pair":[a,b],"pair_id":key,"commands":commands,"domain_deg":cell,
                    "old_status":old.get("status"),"old_operands_match":match}
            if commands == ("ShellRoll",) and set((a,b)).intersection(SHELLS):
                shell.append(info)
            elif set(commands) in MOVING_GROUPS:
                moving.append(info)
            elif not commands:
                invariant.append(info)
        census.append({"pair_id":key,"feature_a":state[a]["feature_id"],"feature_b":state[b]["feature_id"],
                       "name_a":a,"name_b":b,"role_a":state[a]["role"],"role_b":state[b]["role"],
                       "status":status,"gap_floor_mm_or_overlap_mm3":value,"evidence":basis,
                       "relative_commands":",".join(commands),
                       "relative_domain_deg":",".join(f"{n}={lo}:{hi}" for n,(lo,hi) in
                             zip(CONTROLS,cell,strict=True) if lo!=hi),
                       "old_status":old.get("status",""),"old_both_operands_correspond":str(match).lower()})
    write_gz(WORK/"screen.tsv.gz",census)
    write(WORK/"screen-summary.json",{"old_installed_passes_inherited":dict(inherited),
                                    "old_installed_passes_unqualified":dict(lost),
                                    "historical_invariant":dict(historical_invariant),
                                    "current_open_pure_shell_pairs":len(shell),
                                    "current_open_priority_moving_pairs":len(moving),
                                    "current_open_invariants":len(invariant)})
    write(WORK/"shell-queue.json",shell)
    write(WORK/"moving-queue.json",moving)
    write(WORK/"invariant-queue.json",invariant)
    print("Queues",len(shell),len(moving),len(invariant),flush=True)


if __name__ == "__main__":
    make()
