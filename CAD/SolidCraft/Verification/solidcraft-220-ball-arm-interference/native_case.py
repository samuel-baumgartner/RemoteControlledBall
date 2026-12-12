"""Reissue physical witness commands and restore each projected Operating pair."""
from math import dist
import sys

from native_scope import MODEL
from current import WORK, Session, digest, dump, inspected, law, mode_doc, projection, read, settings, write
from model import point_move


def run(key):
    stem = key.replace(":", "-")
    evidence = read(WORK/f"motion-{stem}.json")
    names = evidence["pair"]
    source = projection(MODEL, f"short-pose-{stem}", names, mode="Operating")
    laws,_,_ = law(mode_doc())
    arc = evidence["archived"]
    stations = [{"label":"equivalent archived collision",
                 "joint_deg":arc["normalized_joint_deg"],
                 "commands":arc["equivalent_short_motor_commands_deg"]}]
    for cert in evidence["approach_certificates"]:
        b,q,f = cert["native_readback_target_joint_deg"]
        side = evidence["side"]
        stations.append({"label":cert["path_kind"],"joint_deg":[b,q,f],
                         "commands":{f"Side{side}Input":7*b,
                                     f"Pitch{side}Input":(42*b/47-q)*611/498,
                                     f"Hand{side}Input":b+7*f/10}})
    with Session(f"native-short-{stem}",source=source) as sc:
        assert sorted(inspected(sc)["bodies"]) == sorted(names)
        base = dump(sc,names)
        assert base == {n:read(WORK/"arm-neutral.json")["home"][n] for n in names}
        for row in stations:
            inputs = row["commands"]
            settings(sc,{n:f"{v:.16g} deg" for n,v in inputs.items()})
            posed = dump(sc,names)
            row["native_centroid_residual_mm"] = {n:dist(
                point_move(base[n]["center_of_mass"],laws.get(n,()),inputs),
                posed[n]["center_of_mass"]) for n in names}
            row["native_volume_residual_mm3"] = {n:abs(posed[n]["volume_mm3"]-base[n]["volume_mm3"]) for n in names}
            assert max(row["native_centroid_residual_mm"].values()) < .004, (key,row)
            assert all(v < max(.02,base[n]["volume_mm3"]*.0006)
                       for n,v in row["native_volume_residual_mm3"].items()), (key,row)
        settings(sc,{n:"0 deg" for n in stations[0]["commands"]})
        assert dump(sc,names) == base
    write(WORK/f"native-short-{stem}.json",{"archive_sha256":digest(MODEL),"pair_id":key,
        "native_exact_operating_neutral_return":True,"stations":stations})


if __name__ == "__main__":
    run(sys.argv[1])
