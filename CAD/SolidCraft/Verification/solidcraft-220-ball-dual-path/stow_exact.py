"""Bind the reopened reserve to the exact padded geometry and adjacent leads."""
from pathlib import Path
import sys

from hand import BASE, Part, check, bounds, volume
from exact_mini import StageGeometry, bound_gap, swept_bounds, toolkit
from integrate import WORK, digest, read, write


def proof(source, output):
    prior=BASE/"geometry/Mini560-B-R8-StowTrial.brep"
    exported=Part.read(str(WORK/"Mini560-B09-padded.step"))
    reference=Part.read(str(prior))
    assert exported.isValid() and exported.isClosed() and len(exported.Solids)==1
    assert abs(volume(exported)-volume(reference))<.003
    assert max(abs(a-b) for p,q in zip(bounds(exported),bounds(reference),strict=True)
               for a,b in zip(p,q,strict=True))<.002
    pair={}
    for n in ("Converter B section 08","Converter B section 10"):
        peer=Part.read(str(WORK/"reserve"/f"{n}.step"))
        row=check(exported,peer)
        assert row["overlap_mm3"]<2e-7 and row["gap_mm"]<2e-5,row
        pair[n]=row
    intersections=[volume(exported.common(s)) for s in reference.Solids]
    remainder=volume(reference)-sum(intersections)
    assert abs(remainder)<.004,(remainder,intersections)
    root=StageGeometry(source)
    g=read(BASE/"receipts/service-G.json")
    deltas={n:0. for row in g["steps"] for n in row["moving"]}
    for row in g["steps"][:5]:
        for name,delta in row["native_changed_mm"].items():
            deltas[name]-=delta[0]
    boxes=root.state
    x_max=bounds(exported)[1][0]
    g_lower={}
    for row in g["steps"]:
        for n in row["moving"]:
            start=deltas[n]
            finish=start+row["native_changed_mm"].get(n,[0.,0.,0.])[0]
            current=boxes[n]["bbox"]["min"][0]+min(start,finish)-x_max-.001
            assert current>0.,(n,current)
            g_lower[f"{row['label']} | {n}"]=current
            deltas[n]=finish
    h_lower={}
    for n,phase,shape,delta in toolkit(root):
        g0=bound_gap(swept_bounds(shape,delta), bounds(exported))-.001
        assert g0>0.,(phase,n,g0)
        h_lower[f"{phase} | {n} | {tuple(delta)}"]=g0
    write(output,{"archive_sha256":digest(source),"padded_reopened_B09_closed_solid":True,
        "padded_reference_brep_sha256":digest(prior),"reference_volume_mm3":volume(reference),
        "native_volume_mm3":volume(exported),"max_total_common_residual_mm3":abs(remainder),
        "neighbor_common_and_cap_contact":pair,
        "conditional_G_translate_separation_lower_mm":g_lower,
        "H_tool_swept_axis_separation_lower_mm":h_lower})


if __name__=="__main__":
    proof(*(Path(p) for p in sys.argv[1:]))
