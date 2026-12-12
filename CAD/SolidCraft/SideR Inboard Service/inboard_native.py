"""Build, reopen and test the final native inboard packet controls."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys

from side_native import (BASE, CLI, FRAME, KEEPER, MOTOR, OWN, PINION, WORK, add_move, add_param,
                         change, digest, doc, grouped, live_names, metric, open_measure, pack, write)
from candidate import V4_IDS, add_tools, import_tools
from readback import check_positions, signature
from assembly import read

MODEL=OWN/"Ø220-Combined-V5-SideR-INBOARD.sc"
ASSETS={"SideRBackboneWeb":"inboard-web.step","SideRShaftRelief":"inboard-cutter.step"}
CONTROLS=(
    ("SideRServiceY","0 mm","mm","After -Z55 mm, shift the complete SideR packet -Y24 mm."),
    ("SideRBenchEscort","0 mm","mm","Optional only after the terminal drop. Escort the complete packet +X110 mm to the outside bench tray."),
    ("SideRPinionDetached","0","","Use 1 only with SideR fully removed and independently stowed before loaded right-bay movement."),
    ("SideRKeeperParkY","0 mm","mm","After -Z48 mm, escort the old keeper +Y65 mm."),
    ("SideRKeeperScrewExtraZ","0 mm","mm","After the stock -Z18 mm unscrew, lower both screws another 35 mm."),
    ("SideRKeeperScrewParkY","0 mm","mm","After both screws are lowered, escort them +Y135 mm to the tray."),
)


def build():
    stock = doc(BASE)
    d=deepcopy(stock)
    donor=import_tools(ASSETS,"side-inboard-tools")
    ids={}
    add_tools(d,donor,ids)
    for name,value,unit,note in CONTROLS:
        add_param(d,name,value,unit)
        d["params"][-1]["comment"]=note
    for row in d["features"]:
        if row["id"]==V4_IDS["service_in"]:
            row["name"]="E | retract the intact motor by 4 mm in the parked D bore"
            row["translate"][0]="SideRServiceIn * -4 mm"
        if row["id"]==V4_IDS["service_drop"]:
            row["name"]="E | lower the intact SideR motor with the indexed fork"
    for row in d["params"]:
        if row["name"]=="SideRServiceIn":
            row["comment"]="After supporting and parking the pinion -X8.2 mm, 1 retracts the motor -X4 mm."
        if row["name"]=="SideRServiceDrop":
            row["comment"]="Use 55/120 for the first drop and 1 after the -Y24 mm dogleg."
    add_move(d, MOTOR, "E | escort intact SideR around the parked pack",
             ("SideRBenchEscort","-SideRServiceY",0))
    add_move(d, (PINION,), "E | escort the indexed pinion with SideR",
             ("SideRBenchEscort - SideRPinionDetached * BaySeparation",
              "-SideRServiceY + SideRPinionDetached * BayEscort",
              "SideRServiceDrop * -120 mm + SideRPinionDetached * BayDrop"))
    add_move(d,KEEPER[:1],"E | park the supported keeper",(0,"SideRKeeperParkY",0))
    add_move(d,KEEPER[1:],"E | park both supported keeper screws",
             (0,"SideRKeeperScrewParkY","-SideRKeeperScrewExtraZ"))
    pack(MODEL,d,[BASE,donor])
    assert live_names(d)==live_names(stock)
    write(WORK/"inboard-native-feature-ids.json",{"base":V4_IDS,"tools":ids,
                                                  "additional_motion_feature_ids":[f["id"] for f in d["features"][-4:]]})


def check():
    base=doc(BASE); model=doc(MODEL)
    old={row["id"]:row for row in base["features"]}
    new={row["id"]:row for row in model["features"]}
    assert set(old)<=set(new)
    assert {i for i,f in old.items() if new[i]!=f} == {1683,1684}
    assert set(base["favorites"]) <= set(model["favorites"])
    assert all(p in model["occurrences"] for p in base["occurrences"])
    assert all(p in model["components"] for p in base["components"])
    pitch=read(OWN.parent/"solidcraft-220-v4-pitch-motion/merge-source-map.json")
    pitch_results={}
    for name,row in pitch["engaged_operands"].items():
        assert new[row["import"]["id"]]==row["import"]
        assert all(new[f["id"]]==f for f in row["timeline"])
        assert all(a["component"] in model["components"] and a["occurrence"] in model["occurrences"] for a in row["ancestry"])
        pitch_results[name]=row["native_step_sha256"]
    standalone=WORK/"standalone-v5-inboard.sc"
    standalone.write_bytes(MODEL.read_bytes())
    args=["bwrap","--ro-bind","/","/","--proc","/proc","--dev","/dev","--tmpfs",str(OWN.parent),
          "--bind",str(WORK),str(WORK),"--chdir",str(WORK),"--die-with-parent",
          str(CLI),"bench-open",str(standalone),"--parse-only"]
    parsed=subprocess.run(args,check=True,timeout=75,capture_output=True,text=True)
    names=(*MOTOR,*KEEPER,*FRAME,PINION)
    cases=[
        ("keeper screws unfastened",{"SideRKeeperScrewDrop":"1"},{n:(0,0,-18) for n in KEEPER[1:]}),
        ("keeper screws lowered",{"SideRKeeperScrewExtraZ":"35 mm"},{n:(0,0,-35) for n in KEEPER[1:]}),
        ("keeper screws parked",{"SideRKeeperScrewParkY":"135 mm"},{n:(0,135,0) for n in KEEPER[1:]}),
        ("keeper lowered",{"SideRKeeperDrop":"1"},{KEEPER[0]:(0,0,-48)}),
        ("keeper parked",{"SideRKeeperParkY":"65 mm"},{KEEPER[0]:(0,65,0)}),
        ("indexed pinion parked inboard",{"SideRPinionPark":"8.2 mm"},{PINION:(-8.2,0,0)}),
        ("motor retracted in parked pinion",{"SideRServiceIn":"1"},{n:(-4,0,0) for n in MOTOR}),
        ("stack at bypass height",{"SideRServiceDrop":"55/120"},{n:(0,0,-55) for n in (*MOTOR,PINION)}),
        ("stack moved around the pack",{"SideRServiceY":"24 mm"},{n:(0,-24,0) for n in (*MOTOR,PINION)}),
        ("stack lowered on the support",{"SideRServiceDrop":"1"},{n:(0,0,-65) for n in (*MOTOR,PINION)}),
        ("stack escorted to outside unload",{"SideRBenchEscort":"110 mm"},{n:(110,0,0) for n in (*MOTOR,PINION)}),
    ]
    with grouped(MODEL,"inboard-native",names) as sc:
        home=open_measure(sc,names)
        sc.execute("file.export",path=str(WORK/"inboard-landed.step"),bodies=[FRAME[0]])
        prior=home
        defaults={r["name"]:r["expr"] for r in model["params"]}
        reversals=[]; reports=[]
        for label,new_values,moves in cases:
            reversals.append((label,{n:defaults[n] for n in new_values},{n:tuple(-x for x in v) for n,v in moves.items()}))
            defaults.update(new_values)
            change(sc,new_values)
            now=metric(sc,names)
            reports.append({"state":label,"controls":new_values,"center_errors_mm":check_positions(prior,now,moves)})
            prior=now
        edited=WORK/"inboard-edited.sc"
        sc.save(edited)
        detach={"SideRPinionDetached":"1","BaySeparation":"16 mm","BayDrop":"100 mm","BayEscort":"180 mm"}
        change(sc,detach)
        moved=metric(sc,names)
        transport=check_positions(prior,moved,{n:(16,-180,-100) for n in (FRAME[0],FRAME[2])})
    inverse=[]
    with grouped(edited,"inboard-reopened",names) as sc:
        assert metric(sc,names)==prior
        for label,controls,moves in reversed(reversals):
            change(sc,controls)
            now=metric(sc,names)
            inverse.append({"state":label,"controls":controls,"center_errors_mm":check_positions(prior,now,moves)})
            prior=now
        assert prior==home
    write(WORK/"inboard-native-readback.json",{
        "model":digest(MODEL),"standalone_masked_source":parsed.stdout,"semantic_sha256":signature(model),
        "body_count":len(live_names(model)),"forward":reports,"reverse":inverse,"restored_exact_native_metrics":True,
        "bay_detachment_centroid_residual_mm":transport,"pitch_operand_identity":pitch_results,
        "home":home,
    })


if __name__=="__main__":
    if sys.argv[1]=="build":
        build()
    else:
        check()
