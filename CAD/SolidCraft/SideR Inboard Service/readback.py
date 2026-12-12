"""Bind the reopened final archive to V4 and the four independent mesh certificates."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from math import dist
from pathlib import Path
import json
import subprocess
import sys

from side_native import BASE, CLI, FRAME, MOTOR, KEEPER, OWN, PINION, V4, WORK, change, digest, doc, grouped, live_names, metric, open_measure, pack, write
from assembly import read
from candidate import CANDIDATE, V4_IDS

PITCH = OWN.parent/"solidcraft-220-v4-pitch-motion"
DRIVES=("ShellRoll","WS","SideLInput","SideRInput","PitchLInput","PitchRInput","HandLInput","HandRInput")
NEW_COMMENTS={
    "SideRPinionOutboard":"After supported CapR and shoulder-gear stow, draw the indexed pinion +X20 mm.",
    "SideRPinionParkY":"At +X20 mm, escort the supported indexed pinion -Y50 mm.",
}
EXTERIOR = V4/"Ø220-Combined-V4-EXTERIOR.sc"
V3 = OWN.parent/"solidcraft-220-v3-mechanical-integrated"


def patch_comments():
    previous = doc(CANDIDATE)
    updated = deepcopy(previous)
    touched=[]
    for row in updated["params"]:
        if row["name"] in NEW_COMMENTS:
            row["comment"]=NEW_COMMENTS[row["name"]]
            touched.append(row["name"])
    assert set(touched)==NEW_COMMENTS.keys()
    source=WORK/"qualified-before-annotation.sc"
    source.write_bytes(CANDIDATE.read_bytes())
    pack(CANDIDATE,updated,[source])
    after=doc(CANDIDATE)
    actual_changes = []
    for old,new in zip(previous["params"],after["params"],strict=True):
        if old!=new:
            assert old["name"] in touched and {k:v for k,v in old.items() if k!="comment"}=={
                k:v for k,v in new.items() if k!="comment"}
            actual_changes.append(old["name"])
    assert {k:v for k,v in previous.items() if k!="params"}=={k:v for k,v in after.items() if k!="params"}
    write(WORK/"annotation-binding.json",{"before":digest(source),"final":digest(CANDIDATE),
                                        "comment_only":actual_changes,"geometry_or_control_expression_edits":[]})


def signature(document):
    structure=deepcopy(document)
    for row in structure["params"]:
        row.pop("comment",None)
    return sha256(json.dumps(structure,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def structural_checks():
    final, stock=doc(CANDIDATE),doc(BASE)
    assert live_names(final) == live_names(stock)
    assert len(live_names(final))==546
    old = {f["id"]:f for f in stock["features"]}
    new = {f["id"]:f for f in final["features"]}
    assert old.keys() <= new.keys()
    changed={i for i,f in old.items() if f!=new[i]}
    assert changed=={V4_IDS["service_in"],V4_IDS["service_drop"]},changed
    assert all(row in final["components"] for row in stock["components"])
    assert all(row in final["occurrences"] for row in stock["occurrences"])
    oldparams={r["name"]:r for r in stock["params"]}
    newparams={r["name"]:r for r in final["params"]}
    assert all(oldparams[n]==newparams[n] for n in DRIVES)
    assert new[290]==old[290]
    assert new[1677]==old[1677] and new[1678]==old[1678] and new[1686]==old[1686]
    assert new[1836]==old[1836]
    assert doc(EXTERIOR)["features"] != []
    maps = read(PITCH/"merge-source-map.json")
    pitch = {}
    for name, entry in maps["engaged_operands"].items():
        imported=new[entry["import"]["id"]]
        assert imported==entry["import"],name
        assert all(new[f["id"]]==f for f in entry["timeline"]),name
        assert all(row["component"] in final["components"] and row["occurrence"] in final["occurrences"]
                   for row in entry["ancestry"]),name
        pitch[name] = {
            "embedded_blob_sha256":entry["native_step_sha256"],
            "body_feature":imported["id"],
            "timeline_ids":[row["id"] for row in entry["timeline"]],
        }
    standalone=WORK/"standalone-v5.sc"
    standalone.write_bytes(CANDIDATE.read_bytes())
    command=["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
             "--tmpfs",str(OWN.parent),"--bind",str(WORK),str(WORK),"--chdir",str(WORK),
             "--die-with-parent",str(CLI),"bench-open",str(standalone),"--parse-only"]
    parsed=subprocess.run(command,check=True,capture_output=True,text=True,timeout=55)
    write(WORK/"standalone.json",{"final":digest(CANDIDATE),"semantic_sha256":signature(final),
                                "base":digest(BASE),"native_stock_body_count":len(live_names(final)),
                                "changed_inherited_features":sorted(changed),
                                "added_features":{i:new[i] for i in sorted(new.keys()-old.keys())},
                                "eight_independent_parameters":{n:newparams[n] for n in DRIVES},
                                "pitch_gear_dependencies":pitch,"source_masked_parse":parsed.stdout})


def stage_readback():
    names=(*MOTOR,*KEEPER,*FRAME,PINION)
    with grouped(CANDIDATE,"V5-installed-service",names) as sc:
        home=open_measure(sc,names)
        stages=[
            ("pinion outward", {"SideRPinionOutboard":"20 mm"}, {PINION:(20,0,0)}),
            ("pinion parked", {"SideRPinionParkY":"-50 mm"}, {PINION:(0,-50,0)}),
            ("screws unfastened",{"SideRKeeperScrewDrop":"1"}, {n:(0,0,-18) for n in KEEPER[1:]}),
            ("screws lowered",{"SideRKeeperScrewExtraZ":"35 mm"},{n:(0,0,-35) for n in KEEPER[1:]}),
            ("screws parked",{"SideRKeeperScrewParkY":"135 mm"},{n:(0,135,0) for n in KEEPER[1:]}),
            ("keeper lowered",{"SideRKeeperDrop":"1"},{KEEPER[0]:(0,0,-48)}),
            ("keeper parked",{"SideRKeeperParkY":"65 mm"},{KEEPER[0]:(0,65,0)}),
            ("motor retracted",{"SideRServiceIn":"1"},{n:(-4,0,0) for n in MOTOR}),
            ("motor at bypass height",{"SideRServiceDrop":"55/120"},{n:(0,0,-55) for n in MOTOR}),
            ("motor at shifted Y",{"SideRServiceY":"24 mm"},{n:(0,-24,0) for n in MOTOR}),
            ("motor lowered",{"SideRServiceDrop":"1"},{n:(0,0,-65) for n in MOTOR}),
        ]
        rows=[]
        former=home
        state={r["name"]:r["expr"] for r in doc(CANDIDATE)["params"]}
        undo=[]
        for label,updates,moves in stages:
            undo.append((label,{k:state[k] for k in updates},{n:tuple(-v for v in g) for n,g in moves.items()}))
            state.update(updates)
            change(sc,updates)
            current=metric(sc,names)
            residual=check_positions(former,current,moves)
            rows.append({"stage":label,"parameters":updates,"center_residual_mm":residual})
            former=current
        terminal=WORK/"V5-service-terminal.sc"
        sc.save(terminal)
    reverse=[]
    with grouped(terminal,"V5-reopen-service",names) as sc:
        assert metric(sc,names)==former
        for label,updates,moves in reversed(undo):
            change(sc,updates)
            current=metric(sc,names)
            reverse.append({"stage":label,"parameters":updates,"center_residual_mm":check_positions(former,current,moves)})
            former=current
        assert current==home
    write(WORK/"edit-reopen-restore.json",{"archive":digest(CANDIDATE),"operations":rows,"reverse":reverse,
                                         "saved_edited_scope_reopened":True,"restored_exact_native_metrics":True,
                                         "home":home})


def check_positions(before,after,moves):
    residual={}
    for name, initial in before.items():
        measured=after[name]
        target=[p+d for p,d in zip(initial["center_of_mass"],moves.get(name,(0,0,0)),strict=True)]
        difference=dist(measured["center_of_mass"],target)
        assert difference<.001 and measured["closed"] and abs(initial["volume_mm3"]-measured["volume_mm3"])<.002,name
        residual[name]=difference
    return residual


if __name__=="__main__":
    if sys.argv[1]=="annotate":
        patch_comments()
    elif sys.argv[1]=="structure":
        structural_checks()
    else:
        stage_readback()
