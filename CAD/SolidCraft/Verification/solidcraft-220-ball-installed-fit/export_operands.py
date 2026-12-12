"""Export only native, pose-bound operands selected by the census."""
from math import dist
import sys

from current import (MODEL, WORK, Session, digest, dump, inspected, projection, read,
                     settings, write)

SCREWS = ("BatteryMountScrew","CNCShield2MountScrew")
CORE = {"BatteryMountScrew","BatteryMountScrew001","CNCShield2MountScrew","CNCShield2MountScrew001",
        "BatteryStock","InstalledV79V78BatterySaddle","CNCShield2Stock",
        "InstalledV79V78LowerShieldKeeper","InstalledV79V78LowerShieldTray","InstalledPiece291",
        "ConnectedTrialFrame"}


def export(tag, names, mode="Operating", change=None):
    source = projection(MODEL,"projection-"+tag,names, mode=mode)
    folder = WORK/tag
    folder.mkdir()
    with Session(tag,source=source) as sc:
        assert set(inspected(sc)["bodies"]) == set(names)
        home = dump(sc,sorted(names))
        if change:
            settings(sc,change)
        posed = dump(sc,sorted(names)) if change else home
        for n in sorted(set(names)-{"ConnectedTrialFrame","InstalledPiece292"}):
            sc.execute("file.export",path=str(folder/f"{n}.step"),bodies=[n])
        if change:
            settings(sc,{n:"0 deg" for n in change})
            assert dump(sc,sorted(names)) == home
    if mode == "Operating" and (WORK/"native.json").exists():
        reference = read(WORK/"native.json")["measurements"]
        for n,r in home.items():
            p = reference[n]
            assert all(abs(x-y) < .004 for key in ("min","max")
                       for x,y in zip(r["bbox"][key],p["bbox"][key],strict=True)), n
            assert abs(r["volume_mm3"]-p["volume_mm3"]) < max(.02,p["volume_mm3"]*.0006), n
            assert dist(r["center_of_mass"],p["center_of_mass"]) < .004, n
    write(WORK/f"{tag}.json", {"model_sha256":digest(MODEL),"mode":mode,
          "names":sorted(names),"home":home,"posed":posed,"change":change})


if __name__ == "__main__":
    if sys.argv[1] == "interfaces":
        export("interfaces", CORE)
    else:
        tag = sys.argv[1]
        export(tag,read(WORK/f"{tag}-plan.json"))
