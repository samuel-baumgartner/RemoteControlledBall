"""Side-supported right saddle receiver with an offset steel nut."""
from math import cos, pi, sin, sqrt
from pathlib import Path
import sys

from checkpoint import App, Part, V, X, Y, Z, bounds, box, fuses, hits, moved, read_stock, receipt, save, select, single, stage_shape, sweep
from clearance import ws_checks
from continuity import FIXED_WS, WS, around_y

DATUM = V(33.90, 18.13, -50.80)
AXIS = V(33.90, 17.84, -50.80)


def vertical(lo, hi, r, axis=AXIS):
    return Part.makeCylinder(r, hi-lo, V(axis.x, axis.y, lo), Z)


def hex_socket(lo, hi, af):
    radius = af/sqrt(3.)
    points = [V(AXIS.x+radius*cos(i*pi/3), AXIS.y+radius*sin(i*pi/3), lo) for i in range(6)]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude((hi-lo)*Z)


def model(frame, stock):
    # Put the threaded wall on the −Y side. Keep the original saddle plane
    # and exploit only clearance already available within its stock hole.
    body = box(31.00, 36.80, 14.85, 19.18, -50.80, -45.8)
    pocket = box(31.43, 36.37, 15.22, 19.10, -49.50, -39.6)
    # Use the original X/Y clearance passage in the plate. The captive block
    # seats on the remaining Z land and reacts torsion on two straight faces.
    passage = vertical(-50.82, -49.48, 1.32)
    ground = single(frame.fuse(body).cut([pocket, passage]).removeSplitter(), "battery receiver backbone")
    nut = single(box(31.49, 36.31, 15.27, 19.045, -49.50, -46.45).cut(
        vertical(-49.51, -46.44, 1.025)), "steel battery nut")
    # Use a replacement M2.5 screw with a 4.55 mm shoulder head. The head is
    # indexed below the stock saddle; its thread is represented by the minor
    # transport cylinder and checked separately with a major-diameter gauge.
    orig = stock["BatteryMountScrew001"]
    bottom = orig.BoundBox.ZMin - 1.20
    orig_head_top = sorted({round(f.CenterOfMass.z, 5) for f in orig.Faces
                            if isinstance(f.Surface, Part.Plane) and abs(f.Surface.Axis.z) > .99})
    seat = orig_head_top[0]
    head = vertical(bottom, seat, 2.13).common(box(31.5,36.3,15.5,19.37,bottom-.01,seat+.01))
    shaft = vertical(seat-.015, -49.50, 1.25)
    thread = vertical(-49.52, -46.60, 1.025)
    screw = single(fuses([head, shaft, thread]).cut(hex_socket(bottom-.01,bottom+.96,2.0)).removeSplitter(),
                   "right saddle M2.5 screw")
    return ground, nut, screw, seat


def main(output):
    names = set(WS) | set(FIXED_WS) | {
        "BatteryMountScrew001", "BatteryStock", "InstalledV79V78BatterySaddle",
        "InstalledPiece218", "ConnectedTrialFrame", "CNCShield1Stock", "CNCShield1OpenTray"}
    doc, stock = read_stock(names)
    App.closeDocument(doc.Name)
    frame = stage_shape("RightBackboneOpenMain")
    ground, nut, screw, seat = model(frame, stock)
    # The new local block is additive except for the keyed pocket. Prove the
    # changed material and hardware against actual moving WS geometry.
    local = ground.cut(frame)
    shapes = {"added receiver": local, "nut": nut, "screw": screw}
    collar = Part.makeCylinder(3.04, 1.85, DATUM, Z)
    ws = stock["InstalledPiece325"].copy()
    ws.Placement = around_y(-33.75, False).multiply(ws.Placement)
    original_witness = hits(ws, {"full collar": collar})
    peers = select(stock, ("BatteryStock", "InstalledV79V78BatterySaddle", "InstalledPiece218",
                           "ConnectedTrialFrame", "CNCShield1Stock", "CNCShield1OpenTray"))
    nut_peers = peers | {"receiver":ground}
    screw_peers = peers | {"receiver":ground, "nut":nut}
    tool = hex_socket(screw.BoundBox.ZMin - 2., screw.BoundBox.ZMin+.92,1.96)
    ws_result = ws_checks(stock,shapes)
    proof = {
        "original_full_collar_WS_common_at_minus_33p75": original_witness,
        "saddle_station_mm": list(DATUM),
        "replacement_screw_axis_Y_offset_mm": round(AXIS.y-DATUM.y,3),
        "thread_nominal_engagement_mm": 2.90,
        "thread_major_diameter_witness": hits(vertical(-49.50,-46.60,1.25), {"nut":nut}),
        "nut_to_receiver_down_0p01_mm": hits(moved(nut,-.01*Z), {"ground":ground}),
        "seat_up_0p01_mm": hits(moved(stock["InstalledV79V78BatterySaddle"],.01*Z),{"ground":ground}),
        "screw_head_up_0p01_mm": hits(moved(screw,.01*Z),{"saddle":stock["InstalledV79V78BatterySaddle"]}),
        "saddle_drop": {n:sweep(stock[n],-65.*Z,{"ground":ground,"nut":nut}) for n in
                        ("InstalledV79V78BatterySaddle", "BatteryStock")},
        "nut_upward_install": sweep(nut,20.*Z,nut_peers),
        "screw_and_driver_downward_install": sweep(screw,-25.*Z,screw_peers),
        "slim_driver_cover": hits(vertical(screw.BoundBox.ZMin-30.,screw.BoundBox.ZMin,1.16),screw_peers),
        "socket_index_and_30_degrees": [hits(tool,{"screw":screw}),
                                         hits(tool.rotated(AXIS,Z,30.),{"screw":screw})],
        "new_local_material_installed": {n:hits(s,peers) for n,s in shapes.items()},
        "new_steel_and_receiver_neutral": {"nut": hits(nut,{"ground":ground}),"screw":hits(screw,{"ground":ground,"nut":nut})},
        "under_head_Z_mm": seat,
        "continuous_WS": ws_result,
    }
    if all(ws_result["moving_clear_for_entire_minus_90_to_plus_90_conservative_cover"].values()):
        proof["reopened"] = save(output, {"RightBackboneBatteryReceiver":ground,
                                         "RightBatteryOffsetNut":nut,"RightBatteryM2p5Screw":screw})
    receipt(output,"battery",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
