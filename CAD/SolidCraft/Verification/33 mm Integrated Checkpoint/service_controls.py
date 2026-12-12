"""Confirm the conditional wire gate and early H fork control in the selected model."""
from pathlib import Path
import sys

from configure import Session, metrics
from focused_native import timed
from integrate import digest, read, write
from replay import projection, settings, staged_plan

TRAY="StepdownOpenTray"
BOARD="StepdownStock"
FORK="WSServiceFork"
WIRES=("Mini560 A jacket 01","Mini560 B jacket 01")
NAMES=(TRAY,BOARD,FORK,*WIRES)


def check(model,destination):
    g_entry,_,mode=staged_plan()["G"]
    scope=projection(model,"selected-service-positive-controls",NAMES,mode=mode)
    with Session("selected-stage-G-conditional-and-premature-H",source=scope) as sc:
        home=metrics(sc,NAMES)
        settings(sc,g_entry)
        start=metrics(sc,NAMES)
        settings(sc,{"ConverterTrayLift":".075","ConverterTrayDogleg":"1"})
        assert metrics(sc,NAMES)==start
        settings(sc,{"ConverterTrayLift":"0","ConverterTrayDogleg":"0",
                     "Mini560ForkOffsetY":"0 mm","Mini560ForkOffsetZ":"0 mm"})
        early=metrics(sc,NAMES)
        early_check=timed(sc,[FORK],[TRAY,BOARD],early,45)
        overlaps=[x for row in early_check["exact"] for x in row["native"]["overlaps"]]
        assert overlaps
        settings(sc,{"Mini560ForkOffsetY":"155 mm","Mini560ForkOffsetZ":"5 mm"})
        assert metrics(sc,NAMES)==start
        settings(sc,{"Mini560ServiceSeparated":"1","ConverterTrayLift":"1",
                     "ConverterTrayDogleg":"1"})
        park=metrics(sc,NAMES)
        settings(sc,{"Mini560ForkOffsetY":"0 mm","Mini560ForkOffsetZ":"0 mm"})
        after_check=timed(sc,[FORK],[TRAY,BOARD],metrics(sc,NAMES),45)
        assert not any(x.get("native",{}).get("overlaps") for x in after_check["exact"])
        settings(sc,{"Mini560ForkOffsetY":"155 mm","Mini560ForkOffsetZ":"5 mm"})
        assert metrics(sc,NAMES)==park
        settings(sc,{"Mini560ServiceSeparated":"0","ConverterTrayLift":"0","ConverterTrayDogleg":"0"})
        assert metrics(sc,NAMES)==start
        assert start==home, "G entry does not alter these five movers"
    write(destination,{"archive_sha256":digest(model),"blocked_pose_inhibited":True,
                       "premature_fork_addition":early_check,"after_G_fork_addition":after_check,
                       "neutral_restored_exactly":True})


if __name__=="__main__":
    check(*(Path(s) for s in sys.argv[1:]))
