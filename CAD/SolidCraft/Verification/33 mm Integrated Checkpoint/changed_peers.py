"""Exact samples of the changed Mini560, Hand and WS peers in saved geometry."""
from itertools import product
from pathlib import Path
import sys

from configure import Session, metrics
from focused_native import timed
from integrate import DRIVES, MINI, OUT, digest, read, write
from replay import projection, settings
from math import isclose

TRAY=("StepdownOpenTray","StepdownKeeper","StepdownStock","Mini560 provisional component envelope")
WIRES=tuple(f"Mini560 {lane} {name} {i:02}" for lane in "AB"
            for name,count in (("jacket",5),("pad exit",3)) for i in range(1,count+1))
LEFT=("HandLPart010 circulating","HandLPart031","HandLAnchorScrew001")
RIGHT=("HandRPart010 circulating","HandRPart002","HandRUpperJaw")
WS=("InstalledPiece325","InstalledPiece327","InstalledPiece326","SwitchPlunger","SwitchPlunger001")
POWER_NEAR=("StepdownMountScrew","StepdownMountScrew001","StepdownKeeperScrew","StepdownKeeperScrew001")
FORK=("WSServiceFork","WSForkScrew1","WSForkScrew2")
SIGNED = (
    (0,0,0,0,0,0,0,0),
    (225,-21,19,-31,23,-33,29,-90),
    (315,21,-19,-630,630,33,-29,90),
)
SAMPLES = {
    "main-side": ("MainPinion","MainDrawer","InstalledPiece225","InstalledPiece216",
                  "InstalledPiece220","InstalledPiece224","SideLStator","SideRStator"),
    "pitch": ("PitchLPart010","PitchLPart011","PitchLPart012","PitchLPart013",
              "PitchRPart010","PitchRPart011","PitchRPart012","PitchRPart013"),
}
GROUPS = {
    "hand-left":(LEFT,("ConnectedTrialFrame","HandLPart024","HandLPart025","PitchLPart021","PitchLPart024",*TRAY,*WIRES)),
    "hand-right":(RIGHT,("AxialRightBayFrame","HandRUpperJawM12_1","HandRUpperJawM12_2","PitchRPart012",*TRAY,*WIRES)),
    "mini":((*TRAY,*WIRES),(*WS,"HandLPart031","HandRPart002",*POWER_NEAR,*FORK)),
    "main-side":(SAMPLES["main-side"],TRAY),
    "pitch":(SAMPLES["pitch"],TRAY),
}


def run(model, destination, subset):
    moving,peers=GROUPS[subset]
    names=sorted(set(moving)|set(peers))
    path=projection(model,"changed-peers-"+subset,names,mode="Operating")
    d={"archive_sha256":digest(model),"scope":"Saved native operands. Exact local queries after AABB exclusion at each signed station. Samples do not certify intervening mixed rotations.",
       "group":subset,"poses":[]}
    with Session("signed-changed-peers-"+subset,source=path) as sc:
        home=metrics(sc,names)
        for angles in SIGNED:
            ctl=dict(zip(DRIVES,(f"{a} deg" for a in angles),strict=True))
            settings(sc,ctl)
            current=metrics(sc,names)
            pair_qty=sum(a != b for a,b in product(moving,peers))
            exact_cover=[]
            hand_pin=OUT/"solidcraft-220-close-hand-operation/receipts/installed-roundtrip.json"
            geometry=[]
            observations=[]
            for a in moving:
                try:
                    actual=peers
                    if subset=="hand-left" and a=="HandLPart010 circulating":
                        # The previous full-frame native query exceeded its
                        # wall budget. Both actual operands are rebound.
                        source=read(hand_pin)
                        floor=source["left_operating_full_envelope_minimum_lower_mm"]
                        assert isclose(floor,.027,abs_tol=.001)
                        exact_cover.append({"pair":[a,"ConnectedTrialFrame"],
                            "rebound_continuous_lower_mm":floor,
                            "exact_local_source_authority_sha256":digest(hand_pin),
                            "full_frame_direct_kernel_status":"previous mixed pose timed out"})
                        actual=[p for p in peers if p!="ConnectedTrialFrame"]
                    result=timed(sc,[a],actual,current,45)
                    observations.extend(result["exact"])
                except TimeoutError as error:
                    observations.append({"a":a,"scope_remaining_kernel_unresolved":str(error)})
                    # A timed out session may still be inside a native query.
                    break
            d["poses"].append({"pose":ctl,"total_pair_candidates":pair_qty,
                 "tested_exact_or_unresolved":observations,
                 "exact_source_cover_parity":exact_cover,
                 "separated_bounds_at_station":pair_qty-len(observations)-len(exact_cover) if
                      not any("scope_remaining_kernel_unresolved" in obs for obs in observations) else None,
                 "native_centers_mm":{n:r["center_of_mass"] for n,r in current.items()}})
            write(destination,d)
            if any("scope_remaining_kernel_unresolved" in obs for obs in observations):
                return
        settings(sc,{k:"0 deg" for k in DRIVES})
        d["neutral_restored_exactly"]=metrics(sc,names)==home
        write(destination,d)


if __name__=="__main__":
    model,destination,subset=sys.argv[1:]
    run(Path(model),Path(destination),subset)
