"""Check the changed shoulder-side tooling and the two keeper tray legs."""
import json
import sys

from explore import WORK, RIGHT, LID, STATOR, ROTOR, PINION, GEAR, CAP, KEEPER, FASTENERS, V, Part, transformed, common, bounds
from sweep import (Scene, leg, PARKED, NAME_CRADLE, NAME_FORK, NAME_MANDREL, EPS, axis_gap,
                   cover_bounds, evaluate_pair, space)
from support import cradle, cradle_parts, fork, mandrel, PINION_OUT
from web import AXIS_Y, AXIS_Z

FIXTURE = "External tool"
PRE_SHOULDER = {k:v for k,v in PARKED.items() if k not in (KEEPER,*FASTENERS,PINION)}
PRE_SHOULDER["ShoulderRCouplingScrew"]=(10.47,140,-120)
PRE_SHOULDER["ShoulderRCouplingKey"]=(0,52*.965925826289,52*.258819045103)


def proofs(scene, results, output, label, shapes, motion, excluded, parked):
    for name,shape in shapes.items():
        result=leg(scene,name,shape,motion,excluded,parked)
        results.append({"stage":label, **result})
        output.write_text(json.dumps({"archive":scene.archive_hash,"members":results,"fidelity":scene.fidelity},
                                     indent=2)+"\n")
        print(label,name,result["guaranteed_complete"],flush=True)


def pinion():
    scene=Scene("outboard")
    reports=[]
    target=WORK/"pinion-staging.json"
    fork_tool=fork()
    index_tool=mandrel()
    answers = (
        ("pinion fork entry",{NAME_FORK:transformed(fork_tool,(0,0,-26))},(0,0,26),set()),
        ("stock D mandrel engagement",{NAME_MANDREL:transformed(index_tool,(12,0,0))},(-12,0,0),set()),
        ("supported pinion outboard",{PINION:scene.placed(PINION),NAME_FORK:fork_tool,NAME_MANDREL:index_tool},
         (PINION_OUT,0,0),{PINION}),
        ("supported pinion park",{PINION:scene.placed(PINION,(PINION_OUT,0,0)),
                                 NAME_FORK:transformed(fork_tool,(PINION_OUT,0,0)),
                                 NAME_MANDREL:transformed(index_tool,(PINION_OUT,0,0))},
         (0,-50,0),{PINION}),
    )
    for label,shapes,delta,exclude in answers:
        proofs(scene,reports,target,label,shapes,delta,exclude,PRE_SHOULDER)


def keeper():
    scene=Scene("motor")
    reports=[]
    target=WORK/"keeper-staging.json"
    staged={} if scene.archive.stem.endswith("INBOARD") else PRE_SHOULDER | {PINION:(PINION_OUT,-50,0)}
    cup,rear=cradle_parts()
    blank=set(FASTENERS)
    proofs(scene,reports,target,"case cradle approach",{NAME_CRADLE:transformed(cup,(0,0,-16))},
           (0,0,16),set(),staged)
    assert min(bounds(cup)[0]-scene.bbox(n)[1][0] for n in FASTENERS)>.68
    # Both screws are captured by the driver/tray before the keeper is lowered.
    for label,start,delta in (
        ("both keeper screws release",(0,0,0),(0,0,-18)),
        ("both keeper screws clear the assembly",(0,0,-18),(0,0,-35)),
        ("both keeper screws to the tray",(0,0,-53),(0,135,0)),
    ):
        shapes={name:scene.placed(name,start) for name in FASTENERS}
        proofs(scene,reports,target,label,shapes,delta,blank,staged)
    removed={n:PARKED[n] for n in FASTENERS}
    for label,start,delta in (
        ("supported keeper release",(0,0,0),(0,0,-48)),
        ("supported keeper park",(0,0,-48),(0,65,0)),
    ):
        shape=scene.placed(KEEPER,start)
        proofs(scene,reports,target,label,{KEEPER:shape},delta,{KEEPER},staged | removed)
        extent=cover_bounds(space(bounds(shape)),delta)
        support_extent=space(bounds(cup))
        gap=axis_gap(extent,support_extent)
        collision=(evaluate_pair(shape,delta,cup,extent,support_extent) if gap<.00001 else
                   {"status":"clear","method":"AABB gap","gap_mm":gap})
        reports[-1]["external_cradle"]=collision
        target.write_text(json.dumps({"archive":scene.archive_hash,"members":reports,"fidelity":scene.fidelity},indent=2)+"\n")
    proofs(scene,reports,target,"rear case reaction stop approach",
           {"External rear cradle block":transformed(rear,(0,0,-16))},
           (0,0,16),set(),staged | removed | {KEEPER:PARKED[KEEPER]})
    assert common(cup,rear) <= EPS


if __name__=="__main__":
    {"pinion":pinion,"keeper":keeper}[sys.argv[1]]()
