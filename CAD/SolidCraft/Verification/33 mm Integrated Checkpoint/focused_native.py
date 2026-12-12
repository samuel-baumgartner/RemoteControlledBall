"""Check the actual saved native WS stroke, fixed witness pairs, and G options."""
from pathlib import Path
from collections import defaultdict
import signal
import sys

from configure import Session, metrics
from integrate import OUT, digest, read, write
from replay import clearance, projection, settings

AUDIT = OUT/"solidcraft-220-close-installed-peers"
SWITCHES = (("SwitchPlunger","InstalledPiece221","InstalledPiece222",-1,42020),
            ("SwitchPlunger001","InstalledPiece215","InstalledPiece223",1,42021))
CRADLE = "InstalledPiece327"


def timed(sc,moving,peers,m,timeout=34):
    def expired(*_):
        raise TimeoutError("native closest-pair operation exceeded wall limit")
    old=signal.signal(signal.SIGALRM,expired)
    signal.alarm(timeout)
    try:
        return clearance(sc,moving,peers,m,.12)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM,old)


def switch_checks(source,dest):
    report={"archive_sha256":digest(source),"switches":{}}
    for plunger,housing,keeper,sign,feature in SWITCHES:
        names = [CRADLE,plunger,housing,keeper]
        src=projection(source,f"switch-native-{sign}",names,mode="Operating")
        rows=[]
        report["switches"][plunger]=rows
        with Session(f"native-actual-switch-stroke-{sign}",source=src) as sc:
            home=metrics(sc,names)
            for theta in (89.,89.25,89.296875,89.5,89.75,89.875,89.9375,90.,
                          89.9375,89.75,89.296875,89.25,89.,0.):
                settings(sc,{"WS":f"{sign*theta} deg"})
                m=metrics(sc,names)
                rows.append({"ws_deg":sign*theta,
                   "travel_Z_mm":m[plunger]["center_of_mass"][2]-home[plunger]["center_of_mass"][2],
                   "cradle":timed(sc,[CRADLE],[plunger,housing,keeper],m),
                   "plunger":timed(sc,[plunger],[housing,keeper],m)})
                write(dest,report)
            assert metrics(sc,names)==home
            sc.execute("timeline.suppress",feature=feature,suppressed=True)
            for theta in (89.296875,90.):
                settings(sc,{"WS":f"{sign*theta} deg"})
                m=metrics(sc,names)
                control=timed(sc,[CRADLE],[plunger],m)
                [witness]=control["exact"]
                assert witness["native"]["overlaps"],control
                rows.append({"positive_control_stroke_suppressed":True,"ws_deg":sign*theta,"exact":control})
                write(dest,report)
            settings(sc,{"WS":"0 deg"})
            sc.execute("timeline.suppress",feature=feature,suppressed=False)
            assert metrics(sc,names)==home
            rows.append({"neutral_restored_exactly":True})
            write(dest,report)


def fixed(source,dest):
    data=read(AUDIT/"receipts/10-witnesses.json")
    report={"archive_sha256":digest(source),"native_source_sha256":data["archive_sha256"],"pairs":[]}
    for witness in data["witnesses"]:
        a,b=witness["pair"]
        if "SwitchPlunger" in a+b:
            continue
        src=projection(source,f"local-fixed-{a}-{b}",[a,b],mode="Operating")
        row={"pair":[a,b],"source_positive_mm3":witness["overlap_mm3"],"candidate":{}}
        try:
            with Session(f"local-fixed-{a}-{b}",source=src) as sc:
                m=metrics(sc,[a,b])
                row["candidate"]=timed(sc,[a],[b],m,38)
        except (RuntimeError,TimeoutError) as error:
            row["candidate"]={"kernel_unresolved":str(error)}
        report["pairs"].append(row)
        write(dest,report)


if __name__=="__main__":
    command,src,target=sys.argv[1:]
    {"switch":switch_checks,"fixed":fixed}[command](Path(src),Path(target))
