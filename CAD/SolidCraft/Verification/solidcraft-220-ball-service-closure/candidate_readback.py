"""Verify local assembly edits on three native configuration rows and reverse the anchor."""
from math import isclose
from pathlib import Path
import sys

from build_candidate import ANCHOR, CONTROL, WS_TARGETS
from native_geometry import GROUP, Session, inspected, metrics, projection
from configure import state
from integrate import DRIVES, WORK, digest, read, write
from replay import PACK_PEERS, settings

NEIGHBOURS = ("ConnectedTrialFrame","HandLPart031","HandLPart018","HandLPart019",
              "HandLPart009","HandRPart009","HandLCaptiveHub","HandRCaptiveHub")
BELTS = ("HandLPart010","HandLPart010 circulating","HandRPart010","HandRPart010 circulating")
MIXED = ((225,-21,19,-31,23,-33,29,-90),(315,21,-19,-630,630,33,-29,90))
MODES = ("Operating","Service","Service with tilted pack")


def near(a,b,tolerance):
    return all(isclose(x,y,rel_tol=0.,abs_tol=tolerance) for x,y in zip(a,b,strict=True))


def readback(archive, source_map, exact, dest):
    mapping = read(source_map)
    trial = read(exact)["trial"]
    shape = trial["bounds_mm"]
    names = {ANCHOR,*NEIGHBOURS,*BELTS,*GROUP,*PACK_PEERS,"WSServiceFork",
             "WSForkScrew1","WSForkScrew2","SwitchPlunger","SwitchPlunger001",
             "AxialRightBayFrame","HandRUpperJaw",*(row[0] for row in WS_TARGETS)}
    scope = projection(archive,"candidate-saved-reopen",names,keep_table=True)
    report = {"archive_sha256":digest(archive),"scope":"saved multibody native projection",
              "source_projection_sha256":digest(scope),"modes":{}}
    with Session("candidate-native-reopened-mode-edits",source=scope) as sc:
        original = state(sc,mapping,"Operating")
        for mode in MODES:
            sc.execute("config.activate",row=mode)
            live = set(inspected(sc)["bodies"])
            wanted = [n for n in names if n in live]
            home = metrics(sc, wanted)
            seated = home[ANCHOR]
            for j,k in enumerate(("min","max")):
                assert near(seated["bbox"][k],shape[j],.002),seated
            assert isclose(seated["volume_mm3"],trial["volume_mm3"],rel_tol=0.,abs_tol=.002),seated
            assert near(seated["center_of_mass"],trial["center_mm"],.002),seated
            data = state(sc,mapping,mode)
            assert all(n in live for n in data["active_belts"].values())
            assert (PACK_PEERS[2] in live) == (mode == MODES[2])
            signed = []
            for values in MIXED:
                changes = dict(zip(DRIVES,(f"{v} deg" for v in values),strict=True))
                settings(sc,changes)
                moved = metrics(sc,[*data["active_belts"].values(),*NEIGHBOURS[4:],ANCHOR,
                                   "SwitchPlunger","SwitchPlunger001"])
                assert moved[ANCHOR] == seated
                active_plunger = "SwitchPlunger" if values[-1]<0 else "SwitchPlunger001"
                idle_plunger = "SwitchPlunger001" if values[-1]<0 else "SwitchPlunger"
                assert abs(moved[active_plunger]["center_of_mass"][2]-
                           home[active_plunger]["center_of_mass"][2]-.39)<2e-7
                assert moved[idle_plunger] == home[idle_plunger]
                signed.append({"controls":changes,"readback":moved})
                settings(sc,{k:"0 deg" for k in DRIVES})
                assert metrics(sc,wanted) == home
            settings(sc,{CONTROL:"1"})
            parked = metrics(sc,wanted)
            if mode == "Operating":
                assert parked == home
                assert not data["active_belts"]["HandL"].endswith("Part010")
                stages = [{"mode":"Operating","withdrawal_inhibited":True}]
                sc.execute("file.export",path=str(WORK/"final-anchor-seated.step"),bodies=[ANCHOR])
                for housing, *_ in WS_TARGETS:
                    sc.execute("file.export",path=str(WORK/f"final-{housing}.step"),bodies=[housing])
                settings(sc,{CONTROL:"0"})
            else:
                assert all(home[n] == parked[n] for n in wanted if n!=ANCHOR)
                baseline = seated["center_of_mass"]
                assert near(parked[ANCHOR]["center_of_mass"],[baseline[0],baseline[1]+30.,baseline[2]],2e-7)
                settings(sc,{CONTROL:"0"})
                stages = []
                for y in (0.5,4.,9.2,30.,9.2,4.,.5,0.):
                    settings(sc,{CONTROL:f"{y/30:.16g}"})
                    now = metrics(sc,[ANCHOR])[ANCHOR]
                    xyz = now["center_of_mass"]
                    assert near(xyz,[baseline[0],baseline[1]+y,baseline[2]],2e-7)
                    assert abs(now["volume_mm3"]-seated["volume_mm3"]) < 2e-7
                    stages.append({"Y_mm":y,"center_mm":xyz,"volume_mm3":now["volume_mm3"]})
            assert metrics(sc,wanted) == home
            report["modes"][mode] = {"active_belts":data["active_belts"],"seated_anchor":seated,
                                      "switch_housings":{n:home[n] for n,*_ in WS_TARGETS},
                                      "signed_control_trials":signed,"anchor_control":stages,
                                      "exact_mode_return":True}
            write(dest,report)
        sc.execute("config.activate",row="Operating")
        assert state(sc,mapping,"Operating") == original
        report["exact_default_return"] = True
        write(dest,report)


if __name__ == "__main__":
    readback(*(Path(s) for s in sys.argv[1:]))
