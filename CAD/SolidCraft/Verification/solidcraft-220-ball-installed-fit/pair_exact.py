"""Measure bounded current invariant crops and search admissible mixed-angle poses."""
from gzip import open as gzopen
from math import prod
from pathlib import Path
import json
import sys

from current import CONTROLS, MODEL, OLD, SHELLS, WORK, digest, law, mode_doc, padded, read, reduced, write
from cells import displacement, split, terms
from core import swept
from screen import broad
from geometry_check import Part, V, compact_exact, shape


def move(s, rows, settings):
    p=s.copy()
    for _,origin,axis,coeff in rows:
        angle=float(sum(c*settings.get(n,0) for c,n in zip(coeff,CONTROLS,strict=True)))
        if angle%360:
            p.rotate(V(*origin),V(*axis),angle)
    return p


def point(cell):
    return {n:(lo+hi)/2 for n,(lo,hi) in zip(CONTROLS,cell,strict=True) if lo!=hi}


def fraction(index,base):
    out, scale = 0.,1.
    while index:
        index,remainder = divmod(index,base)
        scale/=base
        out+=remainder*scale
    return out


def halton(domain,i):
    return {n:lo+(hi-lo)*fraction(i,k) for n,(lo,hi),k in zip(
        CONTROLS,domain,(2,3,5,7,11,13,17,19),strict=True) if hi!=lo}


def point_boxes(a,b,ma,mb,setting):
    cell=tuple((setting.get(n,0),)*2 for n in CONTROLS)
    return swept(a,ma,cell),swept(b,mb,cell)


def affinity(a,b):
    return prod(max(0.,min(y,v)-max(x,u)) for x,y,u,v in zip(*a,*b,strict=True))


def cell_tuple(cell):
    return tuple(tuple(q) for q in cell)


def archived_windows():
    with gzopen(OLD/"receipts/06-adaptive-bounds.json.gz","rt") as f:
        data=json.load(f)
    return {tuple(x["pair"]):x for x in data["partial"]}


def prioritize(ba,bb,ma,mb,domain,previous):
    seeds=[{},*(point(cell_tuple(c)) for c in previous.get("unresolved",[])),
           *(halton(domain,i) for i in range(1,34))]
    candidates={}
    for s in seeds:
        margin=affinity(*point_boxes(ba,bb,ma,mb,s))
        if not s or margin>0:
            candidates[tuple(sorted(s.items()))]=(margin,s)
    return [{}]+[s for _,s in sorted(candidates.values(),key=lambda t:-t[0]) if s][:9]


def bounded(ba,bb,ma,mb,domain,previous):
    """Tile part or all of a periodic relative domain with guarded envelopes."""
    seed=previous.get("unresolved",[])
    left=[cell_tuple(q) for q in seed] if seed else [domain]
    old=previous.get("accepted",[])
    accepted=[{"domain_deg":r[0],"floor_mm":r[1],"method":"inherited frozen-window bound"} for r in old]
    motion=terms(ba,ma,domain)+terms(bb,mb,domain)
    pending=[]
    for _ in range(65):
        if not left:
            break
        q=left.pop()
        r=broad(ba,bb,ma,mb,q)
        if r:
            accepted.append({"domain_deg":q,"floor_mm":r[1],"method":r[0]})
            continue
        _,weight=displacement(motion,q)
        if max(weight)<.2:
            pending.append(q)
        else:
            left.extend(split(q,weight))
    pending.extend(left)
    axes=[i for i,(lo,hi) in enumerate(domain) if lo!=hi]
    cell_volume=lambda q: prod(q[i][1]-q[i][0] for i in axes)
    expected=cell_volume(domain)
    total=sum(cell_volume(x["domain_deg"]) for x in accepted)+sum(map(cell_volume,pending))
    assert abs(expected-total)<=max(1e-8,expected*1e-12), (expected,total)
    return accepted,pending


def run(kind,tag,folder):
    task=next(x for x in read(WORK/f"{kind}-scopes.json")["tasks"] if x["tag"]==tag)
    inventory=read(WORK/"current-inventory.json")["bodies"]
    native=read(WORK/f"{tag}.json")["home"]
    drives,_,_=law(mode_doc())
    windows=archived_windows() if kind=="moving" else {}
    results=[]
    row_file=WORK/f"{tag}-exact.json"
    for row in task["pairs"]:
        a,b=row["pair"]
        ma,mb=reduced(drives.get(a,()),drives.get(b,()))
        result={"pair":row["pair"],"pair_id":row["pair_id"],
                "relative_law":[[m[0] for m in ma],[m[0] for m in mb]],
                "domain_deg":row["domain_deg"]}
        try:
            if kind=="garm":
                assert not ma and not mb
                report,c=compact_exact(shape(tag,a),shape(tag,b))
                result.update(report)
            else:
                domain=cell_tuple(row["domain_deg"])
                ba,bb=(padded(native[n]) for n in (a,b))
                same=all(inventory[n]["equivalent_to_old_archive"] for n in (a,b))
                previous=windows.get((a,b),{}) if same else {}
                if previous:
                    assert set(previous["active"])==set(row["commands"])
                result["inherited_window_scope"]=bool(previous)
                # Search real poses before spending the remaining bound budget.
                stations=[]
                c=None
                poses=prioritize(ba,bb,ma,mb,domain,previous)
                # Caps each expensive 611-face recovered-shell witness scope.
                # Other cells keep guarded bounds and explicit uncovered regions.
                if set((a,b)).intersection(SHELLS):
                    poses=poses[:3]
                for setting in poses:
                    assert all(lo<=setting.get(n,0)<=hi for n,(lo,hi) in zip(CONTROLS,domain,strict=True))
                    p,q=(move(shape(tag,n),m,setting) for n,m in ((a,ma),(b,mb)))
                    report,c=compact_exact(p,q)
                    stations.append({"controls_deg":setting,**report})
                    if c is not None:
                        result.update(kind="moving_positive_overlap",controls_deg=setting,witness=report)
                        break
                result["stations"]=stations
                if c is None:
                    accepted,pending=bounded(ba,bb,ma,mb,domain,previous)
                    result.update(kind="open_mixed" if pending else "continuous_mixed_clear",
                                  accepted=accepted,unresolved=pending)
            if c is not None:
                name=f"{kind}-{row['pair_id'].replace(':','-')}-common.brep"
                c.exportBrep(str(folder/name))
                result["geometry"]=name
        except (RuntimeError,AssertionError,Part.OCCError,FileNotFoundError,ValueError) as e:
            result.update(kind="open_exact_kernel",reason=str(e))
        results.append(result)
        write(row_file, {"archive_sha256":digest(MODEL),"scope":tag,"results":results})
        print(row["pair_id"],result["kind"],flush=True)


if __name__=="__main__":
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]))
