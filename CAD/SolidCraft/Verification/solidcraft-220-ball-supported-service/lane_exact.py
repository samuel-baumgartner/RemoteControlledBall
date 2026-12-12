"""Measure supported candidate routes against placed padded jackets and exact peers."""
from math import dist
from pathlib import Path
import sys

from lane_family import OWN, R
from exact_mini import StageGeometry, WIRE_NAMES, bound_gap, toolkit
from exact_left import FRAME, Part, bounds, box, check, localize, moved, volume
from native_geometry import GROUP
from integrate import digest, read, write
from wire import PAD, exact_pairs, route_solid

EPS = 2e-7
FIXED = tuple(f"Converter {n} section {i:02}" for n in "AB" for i in (1,2))
JACKETS = {n:tuple(f"Mini560 {n} jacket {i:02}" for i in range(1,6)) for n in "AB"}
PACKET = (*GROUP, *(n for n in WIRE_NAMES if " pad exit " in n))
OMIT = {"NominalShellEnvelope", *(n for lane in JACKETS.values() for n in lane)}


def solid_metrics(part):
    return {"volume_mm3":volume(part), "bounds_mm":bounds(part), "solid_count":len(part.Solids)}


def make_lanes(geo, station):
    pose = station["translation_mm"]
    return {n:([route_solid(s) for s in station["lanes"][n]["recipe"]],
               [moved(geo.shape(name), pose) for name in JACKETS[n]]) for n in "AB"}


def exam(geo, station, geometry, index):
    pose = station["translation_mm"]
    lanes = make_lanes(geo,station)
    rp = {"translation_mm":pose,"positive_common":{},"untransferred_near":[],"padded_guard_mm":PAD}
    for n,(flex, jackets) in lanes.items():
        assert all(s.isValid() and s.isClosed() and len(s.Solids)==1 for s in [*flex,*jackets])
        if geometry:
            Part.makeCompound(flex+jackets).exportBrep(str(geometry/f"Mini560-lanes-{index:02}-{n}.brep"))
    pair=exact_pairs(*(f+j for f,j in lanes.values()))
    rp["between_variable_lanes"] = pair
    for ids,result in pair["positive_common"].items():
        a,b=(int(k)-1 for k in ids.split(" | "))
        if geometry:
            common = sum(lanes["A"],[])[a].common(sum(lanes["B"],[])[b])
            common.exportBrep(str(geometry/f"Mini560-lanes-{index:02}-A{a+1}-B{b+1}-common.brep"))
    moved_peers = {n:moved(geo.shape(n),pose) for n in PACKET}
    allowed = set(geo.transfers["names"]) | {FRAME}
    for n,(flex,jackets) in lanes.items():
        for i,s in enumerate(flex+jackets,1):
            limit=bounds(s)
            for name, row in geo.state.items():
                if name in OMIT or name.startswith("Converter ") and name not in FIXED:
                    continue
                if i==1 and name==f"Converter {n} section 02":
                    continue
                if i==len(flex)+len(jackets) and name==f"Mini560 {n} pad exit 01":
                    continue
                if name in moved_peers:
                    p=moved_peers[name]
                else:
                    floor=bound_gap(limit,tuple(row["bbox"][k] for k in ("min","max")))
                    if floor > .004:
                        continue
                    if name not in allowed:
                        rp["untransferred_near"].append([n,i,name])
                        continue
                    p=geo.shape(name)
                if bound_gap(limit,bounds(p))>.004:
                    continue
                if name==FRAME:
                    p=localize(p,limit,pad=.01)
                    if not p.Solids:
                        continue
                row=check(s,p,measure_clearance=False)
                if row.get("overlap_mm3",0)>EPS:
                    rp["positive_common"][f"{n}{i:02} | {name}"]=row
                    if geometry:
                        safe=name.replace(" ","-")
                        dest=f"Mini560-lanes-{index:02}-{n}{i:02}-{safe}-common.brep"
                        s.common(p).exportBrep(str(geometry/dest))
                        row["file"]=dest
    return rp


def stow_operands(geo, station):
    states=make_lanes(geo,station)
    result={}
    for n,(flex,jackets) in states.items():
        selected=flex[:]
        if n=="B":
            selected[6:12]=[Part.makeCompound(selected[6:12])]
        assert len(selected)==13
        pairs=list(zip((f"Converter {n} section {i:02}" for i in range(3,16)),selected,strict=True))
        pairs.extend(zip(JACKETS[n],jackets,strict=True))
        for name,piece in pairs:
            native=geo.shape(name)
            pv,nv=volume(piece),volume(native)
            error=max(abs(x-y) for a,b in zip(bounds(piece),bounds(native),strict=True)
                      for x,y in zip(a,b,strict=True))
            assert abs(pv-nv)<.004 and error<.004, (name,pv,nv,error)
            result[name]={"padded_native_mm3":nv,"analytic_mm3":pv, "maximum_bbox_error_mm":error}
    return result


def main(model, recipes, target, geometry):
    geo = StageGeometry(model)
    stations = read(recipes)
    out = {"archive_sha256":digest(model), "radius_mm":R,"lead_freed_at":"section 03 on both leads",
           "padded_stow_operand_parity":stow_operands(geo,stations[0]),"station_results":[]}
    for i,station in enumerate(stations):
        row=exam(geo,station,geometry,i)
        out["station_results"].append(row)
        write(target,out)
        print("exact lanes", i, "interlane",len(row["between_variable_lanes"]["positive_common"]),
              "obstacle",[(n,round(r["overlap_mm3"],5)) for n,r in row["positive_common"].items()],
              "missing", sorted({a[2] for a in row["untransferred_near"]}),flush=True)


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
