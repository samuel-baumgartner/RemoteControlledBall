"""Check the installed motor cage and indexed fasteners through assembly."""
from pathlib import Path
import sys

from checkpoint import App, V, X, Y, Z, bounds, box, cyl, hits, moved, read_stock, receipt, select, stage_shape
from hand import U, STROKE, MOTOR, HAND_PULLEYS, short_hand, native_belt
from integration import transport
from main import BENCH_PEERS


def main(out):
    doc, stock = read_stock(set(MOTOR + HAND_PULLEYS + BENCH_PEERS) | {"HandRPart010"})
    App.closeDocument(doc.Name)
    ground,slide,shoulder,clamp,keeper,keeper_screw = (
        stage_shape(n) for n in ("HandGroundTrial","HandMotorSlideTrial","HandSlideScrewTrial",
                                 "HandPilotClampTrial","HandRearKeeperTrial","HandRearKeeperScrewTrial"))
    motor,pulleys,_ = short_hand(stock)
    fixed = {"ground":ground,**select(stock,BENCH_PEERS)}
    others = fixed|{"slide":slide}
    drawer = stage_shape("MainDrawerHandReliefTrial")
    main_with_peers = others | {"Main drawer still seated":drawer}
    proof = {
        "ordered_motor_release_before_Main_drawer": {
            n:transport(s,-64.*X,main_with_peers) for n,s in motor.items()},
        "ordered_hand_input_reverse_before_other_bench_stripping": {
            n:transport(s, 12.*X if int(n[-2:]) in (9,13,14,15) else -12.*X,
                        fixed | {"still seated timing belt":native_belt(stock)})
            for n,s in pulleys.items()},
        "bench_motor_negative_X64_with_rear_keeper_and_flange_cartridge_out":{
            n:transport(s,-64.*X,others) for n,s in motor.items()},
        "bench_slide_removal_with_motor_and_clamp_screws_out":{
            str(tuple(t)):transport(slide,t,fixed) for t in (-65.*X,65.*X,65.*Y,-15.*U,22.*U)},
        "separate_rear_keeper_reverse":{
            "keeper":transport(keeper,-6.*X,others|motor),
            "keeper screw":transport(keeper_screw,-15.*X,others|motor|{"keeper":keeper}),
        },
        "guide_screw_reverse_strokes":transport(shoulder,15.*X,others|motor),
        "slide_working_range_upper_reaction_plus_0p07_mm":hits(
            moved(shoulder,.07*U),{"ground":ground}),
        "seat_motor_and_belt_low_preload_is_hardware_gate":3.25,
    }
    receipt(out,"hand_service",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
