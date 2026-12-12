"""Install the R8 service reserve as native, diameter-driven jacket geometry."""
from copy import deepcopy
from math import degrees, pi
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent / "solidcraft-220-ball-service-closure"
sys.path.insert(0, str(BASE))
from native_geometry import Session, geometric_gap, inspected, metrics, projection, settings
from integrate import WORK, archive, digest, doc, read, write

SHELLS = ("InstalledPiece291", "InstalledPiece292")
ENDS = ("Converter B section 08", "Converter B section 10")
RESERVE = "Converter B section 09"
COVER = "Mini560 service reserve full-shell-roll cover"


def add(a,b):
    return [x+y for x,y in zip(a,b,strict=True)]


def scale(a,s):
    return [v*s for v in a]


def cross(a,b):
    x,y,z=a
    u,v,w=b
    return [y*w-z*v,z*u-x*w,x*v-y*u]


def build(source, output):
    data = doc(source)
    features = {f["id"]:f for f in data["features"]}
    seed = features[1826]
    segments = read(BASE/"receipts/Mini560-B-reserve-trial.json")["B09_replacement_segments"]
    assert len(segments)==6 and seed["name"]==RESERVE
    added = []
    pieces = []
    next_id = data["next_id"]
    for i, (kind,*chunk) in enumerate(segments):
        stem = f"Mini560 B stow reserve {i+1}"
        if kind=="line":
            a,b,length = chunk
            line = {**seed,"height":f"{length:.17g}","base":a}
            assert all(abs(v)<1e-9 for v in add(add(a,scale(seed["axis"],length)),scale(b,-1)))
            if i==0:
                features[1826]=line
            else:
                added.append({**line,"id":next_id,"name":stem,"body_names":[stem],
                              "param_names":["d95008","d95009"]})
                pieces.append(stem)
                next_id+=1
            continue
        center,radial,tangent,angle,radius=chunk
        assert abs(radius-8)<1e-9
        axis=cross(radial,tangent)
        place=add(center,scale(radial,radius))
        # Native sketch-normal revolves use the negative signed arc in
        # this plane convention, as in source jacket sections 08 and 10.
        revolve_axis=axis
        sketch=deepcopy(features[1824])
        sketch.update(id=next_id,name=f"{stem} | profile")
        sketch["plane"]["plane"].update(origin=place,x_dir=radial,y_dir=revolve_axis)
        param=f"d{95000+2*(i-1)}"
        sketch["sketch"]["constraints"][0]["param"]=param
        data["params"].append({"name":param,"expr":"ConverterJacketDiameter","unit":"mm",
                               "model":True,"comment":"Mini560 B jacket diameter."})
        revolve = {**features[1825],"id":next_id+1,"name":stem,"body_names":[stem],
                   "axis":{"type":"line","origin":center,"dir":revolve_axis},
                   "sketch":next_id,"angle":f"-({degrees(angle):.17g})",
                   "param_names":[f"d{95001+2*(i-1)}"]}
        added.extend((sketch,revolve))
        pieces.append(stem)
        next_id+=2
    added.append({"id":next_id,"type":"combine","name":"Mini560 B | join continuous R8 stow reserve",
                  "target":RESERVE,"tools":pieces,"operation":"join","keep_tools":False,"suppressed":False})
    pos=next(i for i,f in enumerate(data["features"]) if f["id"]==1826)
    data["features"][pos:pos+1]=[features[1826],*added]
    data["next_id"]=next_id+1
    data["metadata"].setdefault("com.rcball.integration",{})["mini560_B_stow_reserve"]=(
        "Six millimetres of additional installed B jacket centerline. Uses the original section 09 "
        "endpoints/tangents and four R8 arcs. Conditional separated service remains in effect.")
    archive(output,data,[source])


def verify(source, candidate, output):
    trial=read(BASE/"receipts/Mini560-B-reserve-trial.json")
    cover=read(BASE/"receipts/Mini560-B-reserve-installed.json")
    names={RESERVE,*ENDS,*SHELLS}
    expected=cover["installed_stow_XYZ_cover"]["bbox"]
    old_scope=projection(source,"base-wire-reserve",names,mode="Operating")
    scope=projection(candidate,"changed-wire-reserve",names,keep_table=True)
    with Session("base-wire-reserve",source=old_scope) as sc:
        inspected(sc)
        old=metrics(sc,sorted(names))
    rows={}
    with Session("changed-wire-reserve",source=scope) as sc:
        for mode in ("Operating","Service","Service with tilted pack"):
            sc.execute("config.activate",row=mode)
            inspected(sc)
            old_geometry=metrics(sc,sorted(names- {RESERVE}))
            assert old_geometry=={n:old[n] for n in old_geometry},mode
            nominal=metrics(sc,[RESERVE])[RESERVE]
            assert abs(nominal["volume_mm3"]-old[RESERVE]["volume_mm3"]-pi*1.6**2*6)<.002,nominal
            settings(sc,{"ConverterJacketDiameter":"3.7 mm"})
            padded=metrics(sc,[RESERVE])[RESERVE]
            centerline=sum(s[3] if s[0]=="line" else s[4]*s[5] for s in trial["B09_replacement_segments"])
            assert abs(padded["volume_mm3"]-pi*1.85**2*centerline)<.002,padded
            for k,sgn in (("min",1),("max",-1)):
                assert all(sgn*(x-y)>=-1e-6 for x,y in zip(padded["bbox"][k],expected[k],strict=True)),padded
            if mode=="Operating":
                sc.execute("file.export",path=str(WORK/"Mini560-B09-padded.step"),bodies=[RESERVE])
            settings(sc,{"ConverterJacketDiameter":"3.2 mm"})
            assert metrics(sc,[RESERVE])[RESERVE]==nominal
            rows[mode]={"nominal":nominal,"padded":padded,"restored":True}
        sc.execute("config.activate",row="Operating")
        lo,hi=(expected[k][0] for k in ("min","max"))
        sc.execute("solid.cylinder",name=COVER,body_name=COVER,base=[lo,0,0],
                   axis=[1.,0.,0.],radius=74.,height=hi-lo)
        shells={}
        for n in SHELLS:
            result=sc.execute("inspect.clearance",bodies=[COVER],against=[n],clearance=.003,
                              tolerance=1e-6,min_volume=2e-7)
            assert result["pairs_checked"]+result["pairs_pruned"]==1
            assert not any(result.get(k) for k in ("error","unchecked","truncated","overlaps","near")),result
            shells[n]={k:v for k,v in result.items() if k not in ("ms","duration_ms")}
    write(output,{"base_sha256":digest(source),"candidate_sha256":digest(candidate),
                  "native_modes":rows,"shell_full_roll_cover":shells,"nominal_diameter_mm":3.2,
                  "padded_diameter_mm":3.7,"length_added_mm":6.,"stow_centerline_mm":centerline,
                  "full_signed_WS_minimum_stow_bound_mm":cover["WS_swept_separation_lower_mm"],
                  "unchanged_WS_bound_fingerprint":digest(BASE/"receipts/Mini560-B-reserve-installed.json"),
                  "revise_separated_or_connected_stages":False})


if __name__=="__main__":
    mode,*args=sys.argv[1:]
    {"build":build,"verify":verify}[mode](*(Path(p) for p in args))
