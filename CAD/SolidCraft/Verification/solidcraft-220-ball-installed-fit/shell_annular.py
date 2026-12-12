"""Retest obstructed meridional slabs with exact guarded annuli and poses."""
from math import atan2, degrees
from pathlib import Path
import sys

from current import MODEL, WORK, digest, read, write
from geometry_check import Part, V, bounds, box, common, compact_exact, shape, volume
from shell_fit import AX, GUARD_TOTAL, radial_upper


def azimuth(p):
    return degrees(atan2(p.z,p.y))


def slab(s,lo,hi):
    left,right=bounds(s)
    return common(s,box((lo,left[1]-.1,left[2]-.1),(hi,right[1]+.1,right[2]+.1)))


def run(tag,folder):
    data=read(WORK/f"{tag}-exact.json")
    results=[]
    for previous in data["results"]:
        if previous["kind"]!="open_shell":
            continue
        n=previous["shell"]
        peer=next(p for p in previous["pair"] if p!=n)
        shell=shape(tag,n)
        operand=shape(tag,peer)
        row={"pair_id":previous["pair_id"],"pair":previous["pair"],"shell":n,
             "relative_domain_ShellRoll_deg":[0,360],"tested_annuli":[],"exact_stations":[]}
        witness=None
        try:
            for station in previous["unresolved"]:
                lo,hi=station["x_mm"]
                pe=slab(operand,lo,hi)
                if not pe.Solids:
                    row["tested_annuli"].append({"x_mm":[lo,hi],"kind":"empty_peer_slab"})
                    continue
                upper=radial_upper(pe)+GUARD_TOTAL
                axis=Part.makeLine(V(lo,0,0),V(hi,0,0))
                lower=max(0.,pe.distToShape(axis)[0]-GUARD_TOTAL)
                if common(pe,axis).Vertexes or any(pe.isInside(V(x,0,0),1e-7,True) for x in (lo,(lo+hi)/2,hi)):
                    lower=0.
                v=V(lo-GUARD_TOTAL,0,0)
                length=hi-lo+2*GUARD_TOTAL
                outer=Part.makeCylinder(upper,length,v,AX)
                ring=outer.cut(Part.makeCylinder(lower,length,v,AX)) if lower>0 else outer
                exposed=common(shell,ring)
                valid_empty=exposed.isNull() or not any((exposed.Faces,exposed.Edges,exposed.Vertexes))
                row["tested_annuli"].append({"x_mm":[lo,hi],"guarded_r_mm":[lower,upper],
                    "shell_band_volume_mm3":volume(exposed),"shell_band_vertices":len(exposed.Vertexes),
                    "kind":"annulus_disjoint" if valid_empty else "annulus_crossing"})
                if valid_empty or witness or not exposed.Solids:
                    continue
                exposed_solids=sorted(exposed.Solids,key=lambda s:-s.Volume)[:2]
                components=sorted(pe.Solids,key=lambda s:-s.Volume)[:2]
                seeds={round((azimuth(a.CenterOfMass)-azimuth(b.CenterOfMass)+shift)%360,9)
                       for a in components for b in exposed_solids for shift in (0,-12,12)}
                shell_cut=slab(shell,lo-GUARD_TOTAL,hi+GUARD_TOTAL)
                for angle in sorted(seeds):
                    q=shell_cut.copy()
                    q.rotate(V(0,0,0),AX,angle)
                    test,c=compact_exact(q,pe)
                    row["exact_stations"].append({"ShellRoll_deg":angle,"x_mm":[lo,hi],**test})
                    if c is not None:
                        fname=f"shell-annular-{row['pair_id'].replace(':','-')}-common.brep"
                        c.exportBrep(str(folder/fname))
                        witness={"kind":"moving_positive_overlap","controls_deg":{"ShellRoll":angle},
                                 "witness":test,"geometry":fname}
                        break
                if witness:
                    break
            if witness:
                row.update(witness)
            elif len(row["tested_annuli"]) == len(previous["unresolved"]) and all(
                    e["kind"]!="annulus_crossing" for e in row["tested_annuli"]):
                row["kind"]="continuous_shell_clear"
            else:
                row["kind"]="open_shell"
        except (AssertionError,RuntimeError,Part.OCCError,ValueError) as e:
            row.update(kind="open_shell_kernel",reason=str(e))
        results.append(row)
        write(WORK/f"{tag}-annular.json",{"archive_sha256":digest(MODEL),"results":results})
        print(row["pair_id"],row["kind"],flush=True)


if __name__=="__main__":
    run(sys.argv[1],Path(sys.argv[2]))
