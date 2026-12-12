"""Measure two underside reactions for the rigid lower Mini560 park."""
from pathlib import Path
import sys

from wire import GROUP, STATIONS, StageGeometry, bounds, bound_gap, moved, path_check, toolkit
from hand import Part, V, box, check, volume
from integrate import digest, write


def support(model, dest):
    root=StageGeometry(model)
    tray=moved(root.shape("StepdownOpenTray"),STATIONS[-1])
    z=bounds(tray)[0][2]
    result={"source_sha256":digest(model),"tray_park_mm":STATIONS[-1],"support_plane_Z_mm":z,
            "reactions":[],"H_corridor_stops":{}}
    pads=[]
    for label, x_choices in (("negative X",(-12.,-8.,-4.)),("positive X",(4.,8.,12.))):
        best=None
        for x in x_choices:
            for y in (108.,111.,114.,117.,120.,123.):
                pad=box((x-2.,y-2.,z-1.2),(x+2.,y+2.,z))
                if bound_gap(bounds(pad),bounds(tray))>.001:
                    continue
                witness=check(moved(pad,(0.,0.,.03)),tray)
                strength=witness.get("overlap_mm3",0.)
                if best is None or strength>best[0]:
                    best=(strength,pad,(x,y),witness)
        if best is None or best[0]<1e-4:
            continue
        area=best[0]/.03
        _,p,xy,witness=best
        pads.append(p)
        seat=check(p,tray)
        assert seat.get("overlap_mm3",0.)<2e-7
        result["reactions"].append({"support":label,"center_mm":[*xy,z],"elastic_probe_Z_mm":.03,
            "vertical_nominal_seat":seat,"probe_equivalent_area_mm2":area,"compression_probe":witness})
    if pads:
        Part.makeCompound(pads).exportBrep(str(dest/"Mini560-rigid-park-support-pads.brep"))
    for name,phase,shape,delta in toolkit(root):
        for i,p in enumerate(pads):
            query=path_check(shape,p,delta)
            if query["status"]!="clear":
                result["H_corridor_stops"][f"{phase} | {name} | pad {i+1}"]=query
    result["limitation"]="CAD underside reaction probes for a supported bench receiver. Horizontal capture and attachment, tool access, harness retention and load capacity are unresolved."
    write(dest/"Mini560-park-reactions.json",result)


if __name__=="__main__":
    support(*(Path(p) for p in sys.argv[1:]))
