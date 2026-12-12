"""Retain the exact independently sealed tilted Pack A/B branch for D onward."""
from copy import deepcopy

from integrate import BASE, digest, doc, index, move

TILTED = BASE.with_name("Ø220-Combined-V6-STAGED-H.sc")
SUFFIX = " | tilted route"


def apply(result):
    installed, staged = doc(BASE),doc(TILTED)
    active = index(result,"features")
    base, stage = (index(d,"features") for d in (installed,staged))
    ids = {n:42100 + n - 1752 for n in range(1752,1792)}
    dimensions = {}
    guarded = []
    for n,new_id in ids.items():
        original, source = active[n],stage[n]
        assert original == base[n]
        variant = deepcopy(source)
        variant.update(id=new_id,name=source["name"]+SUFFIX,suppressed=True)
        for key in ("target","body_names","tools"):
            if key in source:
                variant[key] = ([s+SUFFIX for s in source[key]] if isinstance(source[key],list)
                                else source[key]+SUFFIX)
        if isinstance(source.get("sketch"),int):
            variant["sketch"] = ids[source["sketch"]]
        for constraint in (variant["sketch"].get("constraints",[]) if isinstance(variant.get("sketch"),dict) else []):
            if dim := constraint.get("param"):
                dimensions[dim] = constraint["param"] = "d92"+dim[1:].zfill(3)
        if "param_names" in variant:
            variant["param_names"] = ["d92"+p[1:].zfill(3) for p in variant["param_names"]]
        result["features"].append(variant)
        guarded.append(variant["name"])
    for row in list(result["params"]):
        if row["name"] in dimensions:
            result["params"].append({**row,"name":dimensions[row["name"]]})
    movers = stage[20017]["bodies"]
    tilted = [n+SUFFIX for n in movers]
    escort = move(42140,"D | carry both supported tilted battery leads",tilted,
                  stage[20017]["translate"])
    escort["suppressed"] = True
    result["features"].append(escort)
    guarded.append(escort["name"])
    loaded = next(f for f in result["features"] if "cohesive pack" in f["name"] or
                  f["name"]=="Right bay | escort the tilted battery assembly and both complete leads")
    assert set(movers) <= set(loaded["bodies"])
    loaded["bodies"] = [n for n in loaded["bodies"] if n not in movers]
    member_escort=move(42141,"Right bay | carry both supported tilted leads with battery",
                       tilted,loaded["translate"])
    member_escort["suppressed"]=True
    result["features"].append(member_escort)
    guarded.append(member_escort["name"])
    originals = [base[n]["name"] for n in ids]
    colors=result["appearances"]["bodies"]
    for n in movers:
        if n in colors:
            colors[n+SUFFIX]=colors[n]
    visibility=result["visibility"]
    visibility["hidden_sketches"]=sorted(set(visibility["hidden_sketches"]) |
           {ids[n] for n in ids if base[n]["type"]=="sketch"})
    return {"source_sha256":digest(TILTED),"feature_ids":ids,"motion_features":[42140,42141],
            "suppress_in_pack_tilted":originals,"suppress_in_pack_home":guarded,
            "scope":"Exact parked -20° wire station, translated from the sealed D park. Select only at the source phase change.",
            "source_pack_body_names":movers}
