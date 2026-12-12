"""Reopen the affected Stage B and D screw movements and confirm native returns."""
import sys

from current import MODEL, WORK, Session, digest, dump, inspected, live, mode_doc, projection, read, settings, write
from replay import staged_plan

COMMON = {"ConnectedTrialFrame","AxialRightBayFrame","InstalledPiece291","InstalledPiece292",
          "BatteryStock","InstalledV79V78BatterySaddle","RightBatteryOffsetNut",
          "CNCShield1OpenTray","CNCShield1Stock","CNCShield2Stock",
          "InstalledV79V78LowerShieldTray","InstalledV79V78LowerShieldKeeper",
          "V78XT60MountedDock","V78XT60Keeper"}
WIRES = {"Pack A section 01","Pack B section 01",
         "Pack A section 02","Pack B section 02",
         "Pack A section 01 | tilted route","Pack B section 01 | tilted route",
         "Pack A section 02 | tilted route","Pack B section 02 | tilted route",
         "Converter A section 01","Converter B section 01",
         "Converter A section 02","Converter B section 02",
         "Converter A section 03","Converter B section 03"}
SCOPE = {"B":("CNCShield2MountScrew","CNCShield2MountScrew001",0,1),
         "D":("BatteryMountScrew","BatteryMountScrew001",2,4)}


def native_check(ph):
    a,b,start,end=SCOPE[ph]
    entry,steps,mode=staged_plan()[ph]
    names=set(live(mode_doc(mode))) & (COMMON | WIRES | {a,b}
        | {n for r in steps[:end+2] for n in (*r["moving"],*r["peers"])})
    path=projection(MODEL,f"screw-service-{ph}",names,mode=mode)
    tag=f"service-{ph}"
    folder=WORK/tag
    folder.mkdir()
    with Session(f"service-screws-{ph}",source=path) as sc:
        assert names == set(inspected(sc)["bodies"])
        dump(sc, sorted(names))
        settings(sc,entry)
        initial=dump(sc,sorted(names))
        state=dict(entry)
        original=initial
        rows=[]
        rollback=[]
        for index,r in enumerate(steps[:end+2]):
            change=r["controls"]
            rollback.append(({n:state[n] for n in change},original))
            if start<=index<=end:
                position=folder/str(index)
                position.mkdir()
                for n in sorted(names-{"ConnectedTrialFrame","InstalledPiece292"}):
                    sc.execute("file.export",path=str(position/f"{n}.step"),bodies=[n])
            settings(sc,change)
            state.update(change)
            posed=dump(sc,sorted(names))
            rows.append({"label":r["label"],"controls":change,"before":original,"after":posed,
                         "exported_start_station":start<=index<=end,
                         "movers":list((a,b)) if start<=index<=end else r["moving"]})
            original=posed
        for change,expected in reversed(rollback):
            settings(sc,change)
            assert dump(sc,sorted(names))==expected, ph
        assert dump(sc,sorted(names))==initial
    write(WORK/f"{tag}.json",{"model_sha256":digest(MODEL),"phase":ph,"mode":mode,
          "stage_entry":entry,"names":sorted(names),"steps":rows,
          "restore_exact_to_stage_entry":True})


if __name__=="__main__":
    native_check(sys.argv[1])
