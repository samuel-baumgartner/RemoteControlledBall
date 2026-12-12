"""Reissue exact positive witness commands in native saved-body projections."""
from math import dist
import sys

from current import MODEL, WORK, Session, digest, dump, inspected, law, mode_doc, projection, read, settings, write
from model import point_move


def collect():
    trials={}
    for path in sorted([*WORK.glob("moving-*-exact.json"),*WORK.glob("shell-*-exact.json"),
                       *WORK.glob("shell-*-annular.json")]):
        for row in read(path)["results"]:
            if row["kind"]=="moving_positive_overlap":
                trials[row["pair_id"]]={"pair":row["pair"],"controls_deg":row["controls_deg"],
                                        "proof":path.name}
    write(WORK/"positive-poses-plan.json",trials)
    print(len(trials),"positive poses",flush=True)


def native_pose(key):
    tag="witness-native-"+key.replace(":","-")
    row=read(WORK/"positive-poses-plan.json")[key]
    names=row["pair"]
    controls=row["controls_deg"]
    drives,nonlinear,_=law(mode_doc())
    assert not set(names) & nonlinear.keys()
    src=projection(MODEL,tag,names,mode="Operating")
    with Session(tag,source=src) as sc:
        assert set(inspected(sc)["bodies"]) == set(names)
        base=dump(sc,names)
        settings(sc,{n:f"{v:.16g} deg" for n,v in controls.items()})
        posed=dump(sc,names)
        settings(sc,{n:"0 deg" for n in controls})
        returned=dump(sc,names)
    residuals={n:dist(point_move(base[n]["center_of_mass"],drives.get(n,()),controls),
                      posed[n]["center_of_mass"]) for n in names}
    volume_res={n:abs(posed[n]["volume_mm3"]-base[n]["volume_mm3"]) for n in names}
    passed=(max(residuals.values()) < .004 and all(
        volume_res[n]<max(.02,base[n]["volume_mm3"]*.0006) for n in names) and returned==base)
    write(WORK/f"{tag}.json",{"archive_sha256":digest(MODEL),"pair_id":key,**row,
        "centroid_residual_mm":residuals,"rigid_volume_residual_mm3":volume_res,
        "native_exact_neutral_return":returned==base,"qualified":passed,
        "native_poses_centroid_mm":{n:posed[n]["center_of_mass"] for n in names}})


if __name__=="__main__":
    collect() if sys.argv[1]=="plan" else native_pose(sys.argv[1])
