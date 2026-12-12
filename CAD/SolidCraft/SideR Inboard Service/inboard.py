"""Preserve the shoulder assembly and escort the indexed three-member SideR stack."""
import json

from explore import WORK, RIGHT, PINION, ROTOR, STATOR, GEAR, CAP, KEEPER, FASTENERS, V, Part, bounds, common, transformed, read
from support import cradle, fork
from sweep import Scene, NAME_CRADLE, NAME_FORK, leg, axis_gap, cover_bounds, evaluate_pair, space
from web import AXIS_Y, AXIS_Z, box, record

PINION_STROKE = -8.2
PORTABLE_TOOLS = ("inboard-web.step", "inboard-cutter.step")
SLOTS = (
    ((42.5,AXIS_Y-2.7,-150.0),(65.2,AXIS_Y+2.7,AXIS_Z-2.30)),
    ((53.55,AXIS_Y-8.20,-151.0),(65.98,AXIS_Y+8.20,AXIS_Z+7.2)),
)
WEB = (
    ((54,-37,-35.5),(58.5,-32.5,-13.8)),
    ((48.3,-15.4,-35.5),(51.6,-12.95,-13.8)),
    ((54,-37,-19.3),(58.5,-16.35,-13.8)),
    ((48.3,-15.4,-18),(58.5,-12.95,-13.8)),
    ((54,-17,-18),(58.5,-15.0,-13.8)),
)
SCREW_AND_KEEPER_PARKS={KEEPER:(0,65,-48), **{n:(0,135,-53) for n in FASTENERS}}


def frame():
    stock=read("installed",RIGHT)
    web = box(*WEB[0]).fuse([box(*q) for q in WEB[1:]]).removeSplitter()
    slot = box(*SLOTS[0]).fuse(box(*SLOTS[1])).removeSplitter()
    relieved = stock.cut(slot).removeSplitter()
    assert len(relieved.Solids)==2 and relieved.isValid()
    new=stock.fuse(web).cut(slot).removeSplitter()
    assert len(new.Solids)==1 and new.isValid()
    added = new.cut(stock).removeSplitter()
    removed = stock.cut(new).removeSplitter()
    web.exportStep(str(WORK/PORTABLE_TOOLS[0]))
    slot.exportStep(str(WORK/PORTABLE_TOOLS[1]))
    new.exportBrep(str(WORK/"inboard-frame.brep"))
    new.exportStep(str(WORK/"inboard-frame.step"))
    joined_pieces=[common(web,s) for s in relieved.Solids]
    assert min(joined_pieces)>10,joined_pieces
    cohort={
        "negative_Y_upright":((53,-39,-29.005),(59,-32,-28.995)),
        "positive_Y_upright":((48,-16,-29.005),(52,-12,-28.995)),
        "upper_crossbar":((53,AXIS_Y-.005,-20),(59,AXIS_Y+.005,-12)),
    }
    min_sections={name:common(web,box(*limits))/.01 for name,limits in cohort.items()}
    metrics={"old":record(stock),"new":record(new),"removed":record(removed),"added":record(added),
             "root_overlap_mm3":joined_pieces,"member_sections_mm2":min_sections,
             "shaft_and_fork_drop":SLOTS,"web_members":WEB,
             "original_stator_contact_control_mm3":common(new,transformed(read("installed",STATOR),(-6.4,0,0)))}
    (WORK/"inboard-frame.json").write_text(json.dumps(metrics,indent=2)+"\n")
    return new


def pass_pair(moving,delta,stationary):
    return evaluate_pair(moving,delta,stationary,cover_bounds(space(bounds(moving)),delta),space(bounds(stationary)))


def run():
    new=frame()
    scene=Scene("motor")
    # Carrier transforms are the same V4 world placements; only the exact
    # evaluated right-frame geometry changes in this local proof.
    if scene.archive.stem.endswith("INBOARD"):
        accepted=scene.placed(RIGHT)
        assert max(accepted.cut(new).Volume,new.cut(accepted).Volume)<.003
    else:
        scene.geom[RIGHT]=new
    original_pinion=scene.placed(PINION)
    installed_rotor=scene.placed(ROTOR)
    tool=fork()
    park=(PINION_STROKE,0,0)
    parked_pinion=transformed(original_pinion,park)
    parked_fork=transformed(tool,park)
    result={"operand_export_archives":sorted(scene.operand_export_archives),
            "source_scope":scene.archive_hash,"right_frame":"evaluated inboard frame",
            "staged_other_bodies":SCREW_AND_KEEPER_PARKS,"legs":[]}
    output=WORK/"inboard-service.json"

    def emit():
        result["fidelity"]=scene.fidelity
        output.write_text(json.dumps(result,indent=2)+"\n")

    def add(label,body,shape,travel,exclude):
        print(label,body,flush=True)
        reply=leg(scene,body,shape,travel,exclude,SCREW_AND_KEEPER_PARKS)
        result["legs"].append({"stage":label,**reply})
        emit()
        print(label,body,reply["guaranteed_complete"],flush=True)

    add("fork into pinion neck",NAME_FORK,transformed(tool,(0,0,-26)),(0,0,26),set())
    add("indexed pinion inboard",PINION,original_pinion,park,{PINION,GEAR})
    add("fork follows pinion inboard",NAME_FORK,tool,park,{PINION,GEAR})
    result["inboard_mesh_relative_reference"]="V95 right_SideR_pinion.pinion_inward against InstalledPiece224. Confirmed unchanged source operands separately."
    result["relative_axial_socket_clearance"]={
        "rotor slides in parked pinion":pass_pair(installed_rotor,(-4,0,0),parked_pinion),
        "rotor slides beside parked fork":pass_pair(installed_rotor,(-4,0,0),parked_fork),
    }
    emit()
    moving={STATOR,ROTOR,PINION}
    for label,start,travel,packet in (
        ("motor retracts relative to parked pinion",(0,0,0),(-4,0,0),False),
        ("whole packet first lower",(-4,0,0),(0,0,-55),True),
        ("whole packet goes around battery",(-4,0,-55),(0,-24,0),True),
        ("whole packet final lower",(-4,-24,-55),(0,0,-65),True),
    ):
        group={STATOR:scene.placed(STATOR,start),ROTOR:scene.placed(ROTOR,start),NAME_CRADLE:transformed(cradle(),start)}
        if packet:
            shift=(0,start[1],start[2])
            group[PINION]=transformed(parked_pinion,shift)
            group[NAME_FORK]=transformed(parked_fork,shift)
        for name,shape in group.items():
            excluded=moving
            if label=="motor retracts relative to parked pinion" and name==ROTOR:
                rotor_proof=json.loads((WORK/"qualification.json").read_text())
                assert rotor_proof["gear_axial_release_vs_retained_rotor_cylinder_mm3"]<.000002
                excluded=moving | {GEAR}
            add(label,name,shape,travel,excluded)
    stowed_group={
        STATOR:scene.placed(STATOR,(-4,-24,-120)),
        ROTOR:scene.placed(ROTOR,(-4,-24,-120)),
        NAME_CRADLE:transformed(cradle(),(-4,-24,-120)),
        PINION:transformed(parked_pinion,(0,-24,-120)),
        NAME_FORK:transformed(parked_fork,(0,-24,-120)),
    }
    selection=json.loads((WORK/"motor-peer-selection.json").read_text())
    for name,shape in stowed_group.items():
        before=space(bounds(shape))
        travel=(110,0,0)
        ext=cover_bounds(before,travel)
        minimum=1000.
        for other,row in selection["excluded"].items():
            box_reference=row.get("world_bbox_mm")
            if box_reference:
                gap=axis_gap(ext,box_reference)
                assert gap > .00001,(name,other,gap)
                minimum=min(minimum,gap)
        add("whole packet to outside bench tray",name,shape,travel,moving)
        result["legs"][-1]["smallest_exclusion_gap_mm"]=minimum
        emit()
    result["same_reverse_configuration_set"]=True
    emit()


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["frame"]:
        frame()
    else:
        run()
