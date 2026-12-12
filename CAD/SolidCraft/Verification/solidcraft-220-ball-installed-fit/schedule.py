"""Choose bounded exact scopes using existing crossing IDs and current body laws."""
from collections import defaultdict
import sys

from census import MOVING_GROUPS, partitions, rows_gz
from current import FRAME, MODEL, OLD, SHELLS, WORK, law, live, mode_doc, read, write

GARM = {"InstalledPiece115","InstalledPiece140"}


def plan(kind):
    d=mode_doc()
    current=live(d)
    drives, nonlinear, unsupported=law(d)
    old=rows_gz(OLD/"pair-status.tsv.gz")
    groups=defaultdict(list)
    removed=[]
    for row in old:
        a,b=row["name_a"],row["name_b"]
        key=[a,b]
        past=row["status"]
        shell=(past=="open_moving_envelope" and row["relative_commands"]=="ShellRoll"
               and bool(set(key).intersection(SHELLS)))
        garm=past=="invariant_kernel_unresolved" and bool(GARM.intersection(key))
        moving=past=="open_moving_envelope" and set(row["relative_commands"].split(",")) in MOVING_GROUPS
        if not {"shell":shell,"garm":garm,"moving":moving}[kind]:
            continue
        if not all(n in current for n in key):
            removed.append(key)
            # The circulating body is a new audit operand, never a proof alias.
            key=[(n+" circulating" if n in ("HandLPart010","HandRPart010") else n) for n in key]
            if not all(n in current for n in key):
                continue
        key.sort()
        ma,mb,cell,c=partitions(*key,drives,nonlinear,unsupported)
        if kind=="shell" and c!=("ShellRoll",):
            continue
        if kind=="garm" and c:
            continue
        group = (key[0]+"/"+key[1]) if kind=="shell" else (
            next((n for n in key if n in GARM),"other") if kind=="garm" else c)
        a,b=key
        fa,fb=sorted(current[n]["id"] for n in key)
        groups[group].append({"pair":key,"pair_id":f"{fa}:{fb}","old_names":[row["name_a"],row["name_b"]],
                              "domain_deg":cell,"commands":c})
    if kind=="shell":
        required={n:sorted({f["pair_id"]:f for group in groups.values() for f in group if n in f["pair"]}.values(),
                           key=lambda f:(not ({"AxialRightBayFrame",FRAME}&set(f["pair"])),f["pair"]))
                  for n in SHELLS}
    elif kind=="garm":
        required=dict(groups)
    else:
        inventory=read(OLD/"receipts/01-inventory.json")["bodies"]
        family_rank=lambda n: bool(n in GARM or "compact_fore" in str(inventory.get(n,{})).lower())
        required={str(i):sorted(group,key=lambda f:(-sum(family_rank(n) for n in f["pair"]),f["pair"]))[:12]
                  for i,(_,group) in enumerate(sorted(groups.items()))}
    tasks=[]
    limit={"shell":11,"garm":10,"moving":8}[kind]
    for group,items in sorted(required.items()):
        for k in range(0,len(items),limit):
            chunk=items[k:k+limit]
            label=f"{kind}-{len(tasks):02}"
            names=sorted(set(n for row in chunk for n in row["pair"]))
            tasks.append({"tag":label,"pairs":chunk,"names":names,"group":group})
            write(WORK/f"{label}-plan.json",names)
    write(WORK/f"{kind}-scopes.json",{"tasks":tasks,"historical_inactive_or_replaced":removed,
              "all_historical_candidates":sum(map(len,groups.values()))})
    print(kind,len(tasks),"batches",sum(len(x["pairs"]) for x in tasks),flush=True)


def supplement():
    d=mode_doc()
    drives,nonlinear,unsupported=law(d)
    census=rows_gz(WORK/"screen.tsv.gz")
    for kind in ("shell","moving"):
        path=WORK/f"{kind}-scopes.json"
        existing=read(path)
        old={r["pair_id"] for t in existing["tasks"] for r in t["pairs"]}
        if kind=="shell":
            grouped={n:[r for r in read(WORK/"shell-queue.json") if n in r["pair"]
                        and r["pair_id"] not in old] for n in SHELLS}
        else:
            grouped={"other roll":[],"moving left shell":[],"moving right shell":[]}
            for r in census:
                if r["pair_id"] in old or r["status"]!="open_moving":
                    continue
                names=[r["name_a"],r["name_b"]]
                ma,mb,region,cmd=partitions(*names,drives,nonlinear,unsupported)
                if cmd==("ShellRoll",) and not set(names).intersection(SHELLS):
                    group="other roll"
                elif "ShellRoll" in cmd and "WS" not in cmd and set(names).intersection(SHELLS):
                    group="moving left shell" if SHELLS[0] in names else "moving right shell"
                else:
                    continue
                if group!="other roll" and len(grouped[group])>=8:
                    continue
                grouped[group].append({"pair":names,"pair_id":r["pair_id"],"commands":cmd,
                                       "domain_deg":region,"old_status":r["old_status"]})
        count=0
        for group,rows in grouped.items():
            for k in range(0,len(rows),10):
                tag=f"{kind}-x{count:02}"
                chunk=rows[k:k+10]
                names=sorted({n for r in chunk for n in r["pair"]})
                existing["tasks"].append({"tag":tag,"pairs":chunk,"names":names,"group":group})
                write(WORK/f"{tag}-plan.json",names)
                count+=1
        write(path,existing)
        print(kind,"extra tasks",count,flush=True)


if __name__=="__main__":
    for k in sys.argv[1:]:
        supplement() if k=="supplement" else plan(k)
