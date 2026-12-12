"""Define bounded, reproducible arm clearance paths in physical joint coordinates."""
from itertools import product
import json

from stage import OUT
from kinematics import CASES, FOREARMS, LINKS, SHELLS, Laws

ZERO = (0,0,0)
HIST = OUT.parents[2] / "CAD/SolidCraft/Verification/solidcraft-220-ball-arm-interference"
AXIAL = "AxialRightBayFrame"
FRAME = "ConnectedTrialFrame"
MOBILE = {s:(CASES[s], LINKS[s], FOREARMS[s]) for s in "LR"}
THREADS = {"L":("InstalledPiece015","InstalledPiece198"),
           "R":("InstalledPiece002","InstalledPiece189")}
LOCAL = {"L":("InstalledPiece045","InstalledPiece062","InstalledPiece087","InstalledPiece088",
               "InstalledPiece147","InstalledPiece169","ShoulderLCouplingKey","PitchLPart012","HandLCaptiveHub"),
         "R":("InstalledPiece001","InstalledPiece004","InstalledPiece007","InstalledPiece048","InstalledPiece119",
               "ShoulderRCouplingKey","PitchRPart012","HandRCaptiveHub")}


def item(label,left=ZERO,right=ZERO,shell=0,ws=-2.1):
    return {"pose":label, "L":left, "R":right, "shell_deg":shell, "ws_deg":ws}


def paired(side, **commands):
    return {("left" if side == "L" else "right"): commands["q"]}


def pair_set(rows):
    return sorted({tuple(sorted(row)) for row in rows if row[0] != row[1]})


def plan(document):
    primary = pair_set([*product(MOBILE["L"] + MOBILE["R"], SHELLS),
                        *product(MOBILE["L"], MOBILE["R"]),
                        *product((FOREARMS["L"],FOREARMS["R"]), (AXIAL,FRAME)),
                        *((CASES[s], n) for s in "LR" for n in (LINKS[s], FOREARMS[s]))])
    extra = pair_set([(a,b) for s in "LR" for a,b in product(MOBILE[s], (*LOCAL[s],*THREADS[s]))]
                     + [(a,b) for s in "LR" for a,b in product(MOBILE[s],(AXIAL,FRAME))
                        if a != FOREARMS[s]])
    mesh = pair_set([
        *[(f"Pitch{s}Part009", f"Pitch{s}Part010") for s in "LR"],
        *[(f"Pitch{s}Part013", f"Pitch{s}PinionShaft") for s in "LR"],
        *[(f"Pitch{s}Belt", f"Pitch{s}{p}") for s in "LR" for p in ("MotorPulley","PinionPulley")],
        ("WSSun122","InstalledPiece326"), ("PitchRBelt","PitchRBeltGuide"),
        ("PitchRBelt","PitchRBeltGuideClip"),
    ])
    priority = [
        item("neutral"), item("mixed two-arm", (12,34,-22),(-17,46,30),90,-17.73),
        item("pitch fold same positive",(0,50,35),(0,50,35),180,15.09),
        item("pitch fold opposite",(0,50,35),(0,50,-35),270,0),
        item("pitch fold same negative",(0,50,-35),(0,50,-35),0,-17.73),
        item("pitch fold reverse opposite",(0,50,-35),(0,50,35),90,15.09),
        item("shoulders opposite",(-30,25,0),(30,25,0),45,-2.1),
        item("shoulders reverse opposite",(30,25,0),(-30,25,0),135,15.09),
    ]
    out = [(pose,primary) for pose in priority]
    # Match actual signed single-motor tests while preserving physical q in receipts.
    laws = Laws(document)
    for s in "LR":
        for kind,amp in (("Side",70),("Pitch",30),("Hand",24.5)):
            for sign in (1,-1):
                command = f"{kind}{s}Input"
                v,_ = laws.pose(changes={command:sign*amp})
                q = tuple(v(f"{name}_{s.lower()}") for name in ("arm_angle","elbow_pitch","elbow_fold"))
                out.append((item(f"isolated {command} {sign*amp:+g}", **paired(s,q=q)), primary))
    for s in "LR":
        for pitch in (5,10,20,30,40,45,50):
            out.append((item(f"{s} physical pitch {pitch}", **paired(s,q=(0,pitch,0))),primary))
        for fold in (-35,-30,-20,-10,10,20,30,35):
            out.append((item(f"{s} physical fold {fold:+g}", **paired(s,q=(0,0,fold))),primary))
        for shoulder in (-30,-20,-10,10,20,30):
            pose = item(f"{s} physical shoulder {shoulder:+g}", **paired(s,q=(shoulder,0,0)))
            out.append((pose,primary))
    for pitch in (10,25,40,45,50):
        for a,b in ((1,1),(-1,-1),(1,-1),(-1,1)):
            f = pitch/50*35
            out.append((item(f"mixed ray {a:+d},{b:+d} pitch {pitch}",(0,pitch,a*f),(0,pitch,b*f)), primary))
    for shell,ws in product(range(0,360,45),(-17.73,-2.1,0,15.09)):
        out.append((item(f"roll-WS {shell} / {ws:+g}",(0,45,-30),(0,48,33),shell,ws),primary + [(("InstalledPiece326"),"WSSun122")]))
    ledger = json.loads((HIST / "proof-ledger.json").read_text())
    history = []
    for key, row in ledger["installed_pose_collisions"].items():
        r = row["historical_census"]
        side = "L" if any(name in r["relative_commands"] for name in ("SideLInput", "PitchLInput", "HandLInput")) else "R"
        q = row["nearest_sampled_overlap_joint_deg"]
        history.append((item(f"historical replay {key}", **paired(side,q=q)), [(r["name_a"],r["name_b"])]))
    # Establish out-of-range inherited positives promptly without delaying arm sweeps.
    out.extend(history)
    out.append((item("neutral nearby hardware and drive"), pair_set(extra + mesh)))
    return out, set(map(frozenset,((CASES[s],n) for s in "LR" for n in THREADS[s]))), set(map(frozenset, mesh))
