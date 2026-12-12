"""Verify the interdependent right bench strip order with active neighbors."""
from pathlib import Path
import sys

from checkpoint import App, PRIOR, V, X, Y, Z, bounds, hits, moved, read, read_stock, receipt, select, stage_shape
from combined import delta_parts, merge
from drawer import continuous_face_bound
from hand import MOTOR
from integration import transport
from main import BENCH_PEERS


def main(output):
    doc,stock = read_stock()
    App.closeDocument(doc.Name)
    ground,_ = merge()
    drawer = stage_shape("MainDrawerHandReliefTrial")
    hand,holder,pitch = delta_parts(stock)
    bed,cap = (read(PRIOR/(n+".brep")) for n in ("OutputBed","OutputCap"))
    other = (select(stock,BENCH_PEERS) | {"ground":ground,"terminal bed":bed,"terminal cap":cap} |
             {n:s for n,s in hand.items() if n in MOTOR or n in ("HandRPart018","HandRPart019","HandRPart010")} |
             holder | pitch | select(stock,("PitchRPart","PitchRPart001","PitchRPart002","PitchRPart004",
                                             "PitchRPart005","PitchRPart012")))
    # Main packets, shoulder bolts and removable sleeves are already out.
    # These peers stay in where possible. A temporary 3 mm transverse
    # separation can clear the opposite Hand toe before the seam stroke.
    choices = (
        ("direct",(-75.*X,)),
        ("separate_Y_3_first",(-3.*Y,-75.*X)),
        ("seam_2_then_clear_Y4",(-2.*X,-4.*Y,-73.*X)),
        ("three_mm_Y_diagonal",(-75.*X-3.*Y,)),
    )
    results = {}
    for name,steps in choices:
        rows = []
        d = V()
        for travel in steps:
            try:
                stage = continuous_face_bound(moved(drawer,d),travel,other)
            except (RuntimeError,ValueError) as exc:
                stage = {"unresolved":[{"kernel_limit":str(exc)}]}
            rows.append(stage | {"travel_mm":list(travel)})
            if stage["unresolved"]:
                break
            d += travel
        results[name] = rows
        print(name, [len(s["unresolved"]) for s in rows], flush=True)
        receipt(output,"order_local",results)
        if len(rows)==len(steps) and all(not x["unresolved"] for x in rows):
            break
    open_mounts = {"ground":ground,**select(stock,BENCH_PEERS)}
    pitch_motor = select(stock,("PitchRPart","PitchRPart001","PitchRPart002","PitchRPart003",
                                "PitchRPart004","PitchRPart005","PitchRPart006"))
    proof = {
        "Main_drawer_with_running_Hand_and_Pitch_peers_present":results,
        "Pitch_motor_after_Main_drawer_and_18T_axial_stack_out":{
            n:transport(s,-64.*X,open_mounts) for n,s in pitch_motor.items()},
        "scope":"Reversible right bench paths after the native shoulder and Main packet release. Motor plugs are geometric envelopes.",
    }
    receipt(output,"order",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
