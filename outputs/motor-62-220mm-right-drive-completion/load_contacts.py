"""Show bilateral contact witnesses through the two new drive paths."""
from pathlib import Path
import json
import sys

from checkpoint import App, Part, V, X, Y, Z, bounds, box, hits, moved, read_stock, receipt, rotate, stage_shape
from hand import short_hand, native_belt
from pitch import M, Q
from probe import MOTOR
from support import terminal_names

HAND = (*MOTOR, *(f"HandRPart{i:03}" for i in (9,10,11,12,13,14,15)),
        *terminal_names(), "InstalledPiece012","InstalledPiece160")


def signed(part, pivot, peer, angle):
    return {str(d):hits(rotate(part,pivot,d),peer) for d in (-angle,0.,angle)}


def main(output):
    names = set(HAND) | {"PitchRPart005","PitchRPart012","PitchRPart021","PitchRPart022","PitchRPart023"}
    doc, stock = read_stock(names)
    a,b,c = (stage_shape(n) for n in ("PitchRWorking18T","PitchRWorking42T","PitchRIndexed83T"))
    shaft,journal = (stage_shape(n) for n in ("PitchRLeadRelievedRelayShaft","PitchRRecessedIndexJournal"))
    left_j,right_j = (stage_shape(n) for n in ("HandROpenFlangeJournal018","HandROpenFlangeJournal019"))
    sleeve = stage_shape("HandROutputRemovableInboardFlange")
    motor,pulleys,axis = short_hand(stock)
    belt = native_belt(stock)
    # Shaft D engagement and the other rotating pair tests are indexed.
    # Move one member across its nominal backlash to locate each active flank.
    data = {
        "ordered_Pitch_right_torque_chain":{
            "stock_motor_D_to_18T":signed(a,M,{"stock D rotor":stock["PitchRPart005"]},5.),
            "18T_to_relay42T":signed(a,M,{"relay 42T":b},1.),
            "42T_D_to_shared_relay":signed(b,Q,{"straight keyed relay":shaft},5.),
            "83T_D_to_shared_relay":signed(c,Q,{"straight keyed relay":shaft},5.),
            "83T_to_native_39T":signed(c,Q,{"native 39T":stock["PitchRPart012"]},1.),
            "39T_to_native_Pitch_grip":signed(stock["PitchRPart012"],V(),
                                             {"stock keyed 39T journal":stock["PitchRPart021"]},5.),
            "relay_to_indexed_detachable_journal":signed(journal,Q,{"relay shaft":shaft},5.),
            "39T_stock_Pitch_axial_stop":hits(moved(stock["PitchRPart023"],.4*X),
                                              {"39T":stock["PitchRPart012"]}),
        },
        "ordered_Hand_right_torque_chain":{
            "stock_D_motor_to_timing_input":signed(motor["HandRPart005"],axis,
                                                    {"20T input":pulleys["HandRPart009"]},5.),
            "20T_input_to_native_belt":signed(pulleys["HandRPart009"],axis,{"92T belt":belt},2.5),
            "true_belt_to_output_20T_journal_halves":{s:signed(p,V(),{"92T belt":belt},2.5)
                                                     for s,p in (("upper",left_j),("lower",right_j))},
            "journal_via_lower_jaw_to_captive_dog":signed(stock["HandRCaptiveHub"],V(),
                {"upper journal":left_j,"lower journal":right_j,"lower jaw":stock["HandRLowerJaw"]},5.),
            "captive_hub_to_native_double_flat_Hand_shaft":signed(stock["InstalledPiece012"],V(),
                {"native captive hub":stock["HandRCaptiveHub"]},5.),
            "inboard_flange_keyed_to_output_journal":signed(sleeve,V(),
                {"upper journal":left_j,"lower journal":right_j},5.),
        },
    }
    angles = {}
    for side,hand,pitch in ((0.,0.,91.),(7.,10.,-91.),(-7.,-10.,91.)):
        doc.Motion.SideRInput=side
        doc.Motion.HandRInput=hand
        doc.Motion.PitchRInput=pitch
        doc.recompute()
        angles[str((side,hand,pitch))] = {
            n:getattr(doc.Motion,n).Value for n in (
                "arm_angle_r","fold_drive_r","root_drive_r","elbow_fold_r","elbow_pitch_r")}
    data["v113_native_external_motion_readback"]=angles
    data["scope"]="Geometric flank contacts and nominal signed Motion. Hardware torque capacity and load deflection remain open."
    App.closeDocument(doc.Name)
    receipt(output,"load_contacts",data)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
