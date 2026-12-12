"""Bench-stage the exact Hand belt, timing rims and removable output flange."""
from pathlib import Path
import sys

from checkpoint import App, Part, PRIOR, V, X, Y, Z, bounds, box, cyl, fuses, hits, moved, read, read_stock, receipt, rotate, save, select, single, stage_shape, sweep
from hand import ANGLE, CONVERTER, HAND_PULLEYS, MOTOR, U, hand_output, native_belt, short_hand
from integration import transport
from main import BENCH_PEERS, MAIN_PARTS
from opening import side_feed
from relay import test_39T
from routes import axis_cover, terminal_dock, y_cylinder, X_PINS
from support import terminal_names, tube

OUT_JOURNALS = ("HandRPart018", "HandRPart019")


def sharpened_journals(terminal,belt,input_wheel,axis):
    # Change the 20T rim phase only. The native split planes, lower jaw,
    # captive output lock and external Hand shaft keep their v95 index.
    stock_rim = moved(input_wheel,-axis)
    band = tube(50.960,54.300,7.,5.25)
    wheel = stock_rim.common(band)
    candidate_clocks = (0.,9.,-9.,4.5,-4.5,2.25,-2.25,6.75,-6.75)
    measured = [(d,hits(rotate(wheel,V(),d),{"belt":belt})) for d in candidate_clocks]
    phase = next((d for d,h in measured if not h),None)
    assert phase is not None, measured
    wheel = rotate(wheel,V(),phase)
    journals = {}
    for name, lim in zip(OUT_JOURNALS,((.012,8.),(-8.,-.012)),strict=True):
        before = terminal[name]
        split = box(50.9599,54.3001,*lim,-8.,8.)
        teeth = wheel.common(split)
        rim_cutter = tube(50.960,54.300,8.,5.32)
        flange_cutter = tube(50.799,50.96001,8.,5.36)
        key_flat = box(50.799,50.96001,4.94,8.,-8.,8.)
        journals[name] = single(before.cut([rim_cutter,flange_cutter,key_flat]).fuse(
            teeth).removeSplitter(),name)
    bore = cyl(50.78,50.98,5.39,0.,0.).cut(box(50.77,50.99,4.975,8.,-8.,8.))
    ring = single(cyl(50.80,50.96,6.91,0.,0.).cut(bore).removeSplitter(),"removable Ø13.82 belt flange")
    return journals,ring,phase,measured


def belt_pinions(belt,pulleys,motor,journals,ring):
    # Insert each tooth rim in its indexed axial direction. Only the
    # corresponding flange is present on the far side of the belt plane.
    output = {}
    for n in OUT_JOURNALS:
        j = journals[n]
        # X >= 54.30 stays beyond the belt during the whole +X sweep.
        # Check the keyed leading nose separately from the prismatic teeth.
        segments = [(50.799,50.9601),(50.9601,54.301)]
        output[n] = []
        for lo,hi in segments:
            s = j.common(box(lo,hi,-8.0,8.0,-8.,8.))
            output[n].append(transport(s,8.*X,{"exact belt":belt}))
    # Input motor pieces are placed from their own stock X sides.
    rows = {}
    ordering = (
        ("shaft_approach_from_inboard",motor["HandRPart005"],-17.*X,{}),
        ("inside_D_spacer_before_inside_flange",pulleys["HandRPart011"],-12.*X,{}),
        ("inside_flange_before_motor_seats",pulleys["HandRPart012"],-7.*X,{}),
        ("indexed_input_20T_from_outside",pulleys["HandRPart009"],8.*X,{"keyed rotor":motor["HandRPart005"]}),
        ("outer_flange_from_outside",pulleys["HandRPart013"],8.*X,{"keyed rotor":motor["HandRPart005"]}),
        ("outer_D_lock_collar_from_outside",pulleys["HandRPart014"],8.*X,{"keyed rotor":motor["HandRPart005"]}),
    )
    for name,shape,d,peers in ordering:
        rows[name] = transport(shape,d,{"exact belt":belt,**peers})
    output["removable_flange_from_inboard"] = transport(ring,-4.*X,{"exact belt":belt})
    return rows,output


def fixture():
    # Two expanding arbors engage the existing anchor passages while the
    # terminal is pulled horizontally. Their ends stay forward of the
    # disconnected docking pins and its fixed seat.
    arbors = [y_cylinder(-7.5,4.30,1.49,x,-21.5) for x in X_PINS]
    crossbar = box(52.3,63.0,-.009,4.5,-23.45,-19.55)
    handle = box(55.5,59.8,4.40,26.,-23.0,-20.0)
    return single(fuses([crossbar,handle,*arbors]),"terminal pull fixture")


def main(output):
    names = set(BENCH_PEERS+MAIN_PARTS+MOTOR+HAND_PULLEYS+terminal_names()+CONVERTER) | {"HandRPart010"}
    doc,stock = read_stock(names)
    App.closeDocument(doc.Name)
    frame = stage_shape("HandGroundTrial")
    motor,pulleys,axis = short_hand(stock)
    belt = native_belt(stock)
    terminal = {n:stock[n] for n in terminal_names() if n.startswith("HandR")}
    journals,ring,phase,clocks = sharpened_journals(terminal,belt,pulleys["HandRPart009"],axis)
    terminal.update(journals)
    bed,cap = (read(PRIOR / (n+".brep")) for n in ("OutputBed","OutputCap"))
    bench = select(stock,BENCH_PEERS) | {"backbone":frame}
    sleeve = {n:stage_shape(n) for n in ("MainLocator1","MainLocator2")}
    fixture_shape = fixture()
    input_order,out_order = belt_pinions(belt,pulleys,motor,journals,ring)
    proof = {
        "native_v95_output_end_and_split_planes_stay_indexed": {
            n:round(stock[n].common(box(54.301,64.,-10.,10.,-10.,10.)).cut(journals[n]).Volume,8)
            for n in OUT_JOURNALS},
        "new_20T_output_rim_clock_from_translated_20T_input_deg":phase,
        "checked_output_rim_clocks":clocks,
        "exact_184mm_92T_belt_input_20T_stock_index":hits(belt,pulleys),
        "exact_184mm_92T_belt_output_journal_index":hits(belt,terminal|{"removable flange":ring}),
        "exact_input_piece_order_axial_install_and_reverse":input_order,
        "output_journal_order_axial_install_and_reverse":out_order,
        "terminal_transport_with_Main_and_both_motors_out":terminal_dock(
            stock|terminal,frame,bed,cap)["continuous_plus_Y_72_mm_covers"],
        "belt_closed_loop_plus_Y_swept_cover_with_both_Main_sleeves_out":hits(side_feed(),bench),
        "exact_belt_frame_and_sleeves_seated":hits(belt,bench | sleeve),
        "revised_terminal_against_closed_seats":{n:h for n,s in terminal.items()
                          if (h:=hits(s,{"output bed":bed,"outboard cap":cap,"frame":frame}))},
        "removable_flange_with_39T": {
            "indexed_plane_clearance":round(ring.distToShape(stock["PitchRPart012"])[0],6),
            "inboard_retention_0p06_mm":hits(moved(ring,-.06*X),{"native 39T":stock["PitchRPart012"]}),
            "outboard_retention_0p05_mm":hits(moved(ring,.05*X),journals),
            "signed_rotation_reaction":{
                str(a):hits(rotate(ring,V(),a),journals) for a in (-5.,0.,5.)},
            "both_RPM_independent_axial_reaction_gates":"Check working thrust and belt walk on hardware.",
        },
        "39T_D_feed_before_bronze_and_frame_closure":test_39T(stock["PitchRPart012"],stock["PitchRPart021"]),
        "terminal_fork_supported_passage_and_reaction":{
            "signed_arbor_contact_at_0p08_mm":{
                str(tuple(d)):hits(moved(fixture_shape,d),{"terminal tongue":bed})
                for d in (-.08*X,.08*X,-.08*Z,.08*Z)},
            "puller_face_press":hits(moved(fixture_shape,-.015*Y),{"terminal tongue":bed}),
            "continuous_movable_fork":transport(fixture_shape,72.*Y,bench),
        },
    }
    proof["reopened_subassembly"] = save(output, {
        "HandROpenFlangeJournal018":journals[OUT_JOURNALS[0]],
        "HandROpenFlangeJournal019":journals[OUT_JOURNALS[1]],
        "HandROutputRemovableInboardFlange":ring,"RightTerminalBenchForkTrial":fixture_shape,
        **{n+"Short":s for n,s in (motor|pulleys).items()},
    })
    receipt(output,"hand_stack",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
