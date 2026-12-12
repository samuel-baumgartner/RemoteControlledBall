"""Bind the B service-reserve envelope to the installed physical shells and wire peers."""
from math import hypot
from pathlib import Path
import re
import sys

from native_geometry import Session, geometric_gap, inspected, metrics, projection, settings
from integrate import WORK, digest, doc, read, write

SHELLS = ("InstalledPiece291","InstalledPiece292")
OLD = "Converter B section 09"
BOX = {"bbox":{"min":[-56.851,67.39,-18.91],"max":[-44.965,71.11,18.59]}}
COVER = "Mini560 B service slack full-roll stow cover"


def transfer(model,out):
    selected = read(WORK/"inventory.json")
    assert selected["archive_sha256"]==digest(model)
    installed = selected["operating"]
    prior = doc(model)
    movers = {}
    for f in prior["features"]:
        if f["type"] != "move":
            continue
        if not re.search(r"\bWS\b"," ".join([f.get("angle") or "",*f.get("translate",[])])):
            continue
        rotates = (f.get("angle") or "").startswith("WS")
        if rotates:
            assert f["rotate_axis"]==[0.,1.,0.] and f["translate"]==["0","0","0"]
        else:
            assert f["id"] in (42020,42021), f
        x,_,z=f["origin"]
        for name in f["bodies"]:
            lo,hi=(installed[name]["bbox"][k] for k in ("min","max"))
            if name in movers:
                assert rotates and x==z==0., f
                continue
            # When the planet first spins at an off-axis origin, bound its
            # local radius there. Its subsequent global WS motion preserves
            # the resulting distance to the world Y axis.
            initial=hypot(max(abs(lo[0]-x),abs(hi[0]-x)),max(abs(lo[2]-z),abs(hi[2]-z)))
            movers[name]=initial + hypot(x,z) + (0. if rotates else .39)
    ws_pairs = {n:max(BOX["bbox"]["min"][1]-installed[n]["bbox"]["max"][1],
                       abs(BOX["bbox"]["max"][0])-radius)
                for n,radius in sorted(movers.items())}
    ws_gap = min(ws_pairs.values())
    assert ws_gap > .003, ws_pairs
    near = [n for n,r in installed.items() if n not in (*SHELLS,"NominalShellEnvelope",OLD)
            and geometric_gap(r,BOX)<.25]
    scope = projection(model,"B-reserve-installed-peers",set(SHELLS)|set(near)|{OLD}, mode="Operating")
    folder=WORK/"reserve"
    folder.mkdir(exist_ok=True)
    with Session("B-reserve-physical-shell-and-wire-transfer",source=scope) as sc:
        inspected(sc)
        assert metrics(sc,near+[OLD]) == {n:installed[n] for n in near+[OLD]}
        settings(sc,{"ConverterJacketDiameter":"3.7 mm"})
        for n in near:
            sc.execute("file.export",path=str(folder/f"{n}.step"),bodies=[n])
        # An X-axis cylinder covers the full possible B stow shape and is
        # invariant under both signs of shell roll.
        lo,hi=(BOX["bbox"][k][0] for k in ("min","max"))
        sc.execute("solid.cylinder",name=COVER,body_name=COVER,base=[lo,0,0],
                   axis=[1.,0.,0.],radius=74.,height=hi-lo)
        shells={}
        for shell in SHELLS:
            raw = sc.execute("inspect.clearance",bodies=[COVER],against=[shell],clearance=.003,
                             tolerance=1e-6,min_volume=2e-7)
            assert raw["pairs_checked"]+raw["pairs_pruned"]==1
            assert not any(raw.get(k) for k in ("error","unchecked","truncated","overlaps","near")),raw
            shells[shell]={k:v for k,v in raw.items() if k not in ("ms","duration_ms")}
            if raw["pairs_pruned"]:
                measured=metrics(sc,[COVER,shell])
                floor=geometric_gap(measured[COVER],measured[shell])
                assert floor>.003, measured
                shells[shell]["Cartesian_gap_lower_mm"]=floor
    write(out,{"archive_sha256":digest(model),"installed_stow_XYZ_cover":BOX,
               "fixed_local_peers":near,"both_shells":shells,"shell_roll_cover_radius_mm":74.,
               "WS_full_sweep_peer_bounds_mm":ws_pairs,"WS_swept_separation_lower_mm":ws_gap})


if __name__=="__main__":
    transfer(*(Path(s) for s in sys.argv[1:]))
