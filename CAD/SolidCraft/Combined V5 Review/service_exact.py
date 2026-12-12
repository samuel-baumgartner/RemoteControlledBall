"""Rebind service segments to exact exported stock at the corresponding stages."""
from pathlib import Path
import sys

from continuous import (
    BATTERY, CORE, FRAME, FRAME_PEERS, GUARD, NUT, OWN, PACKET, SADDLE, SCREW,
    SHELLS, V, WORK, archive_stock, bounds, box, load, metric, operand, padding,
    read, shifted, straight, write,
)
from contact_sweep import local_face_sweep

FORK = ("WSServiceFork", "WSForkScrew1", "WSForkScrew2")
CLAMP = "WSAxialClamp"
CONVERTER = "StepdownStock"
TRAY = ("StepdownOpenTray", "StepdownKeeper", "StepdownKeeperScrew", "StepdownKeeperScrew001")


def ordered_segment(result, bucket, a, b, shape_a, shape_b, delta, padded=0.):
    name = f"{a} / {b}"
    result[bucket][name] = straight(shape_a, shape_b, delta, padded)
    return result[bucket][name]


def face_sweep_along_z(a, b, stroke):
    first, second = a.copy(), b.copy()
    for shape in (first, second):
        shape.rotate(V(), V(1, 0, 0), -90 if stroke > 0 else 90)
    return local_face_sweep(first, second, 0, abs(stroke))


def ws_withdrawal():
    path = WORK / "H-continuous.json"
    out = {"clamp_backoff": {}, "packet_withdrawal": {}, "fork_lift": {}, "fork_escort": {},
           "exact_contact_sweeps": {}, "parked_shells_use_native_AABB_covers": True,
           "prerequisite": "Stage E terminal independently posed, Steck and converter stage controls applied."}
    stock = {n: operand(n) for n in (*PACKET, *FRAME_PEERS)}
    peers = {}
    errors = {}
    for scope in ("H-staged", "D-escorted", "operating"):
        transfer = archive_stock(scope)
        for n in transfer:
            if scope == "D-escorted" and not n.startswith("Pack "):
                continue
            if scope == "operating" and not n.startswith("Converter "):
                continue
            if n in peers:
                continue
            try:
                if n in SHELLS and scope == "H-staged":
                    # The entire native parked shell AABB is a conservative
                    # operand here. Both are separated in X for the full path.
                    bbox = transfer[n]["measurement"]["bbox"]
                    peers[n] = box(bbox["min"], bbox["max"])
                else:
                    peers[n] = operand(n, scope)
            except (AssertionError, RuntimeError, ValueError) as error:
                errors[n] = str(error)
    peers.update({n: stock[n] for n in FRAME_PEERS})
    out["invalid_exchange_operands"] = errors
    for n, a in stock.items():
        if n in FRAME_PEERS:
            continue
        for p, b in peers.items():
            pad = padding(p)
            if n == CLAMP:
                ordered_segment(out, "clamp_backoff", n, p, a, b, (0, 3.6, 0), pad)
            start = 3.6 if n == CLAMP else 0
            pre = shifted(a, (0, start, 0)) if start else a
            check = ordered_segment(out, "packet_withdrawal", n, p, pre, b, (0, 110, 0), pad)
            if not check["certified"] and n in ("InstalledPiece327", "WSServiceSpindle") and p == FRAME:
                proof = local_face_sweep(a, b, 0, 110)
                out["exact_contact_sweeps"][f"{n} / {p}"] = proof
            if n in FORK:
                bench = shifted(a, (0, 110, 0))
                ordered_segment(out, "fork_lift", n, p, bench, b, (0, 0, 12), pad)
                lifted = shifted(bench, (0, 0, 12))
                ordered_segment(out, "fork_escort", n, p, lifted, b, (0, 48, 0), pad)
        write(path, out)
    for part in ("InstalledPiece325", "InstalledPiece327", "InstalledPiece181", "WSServiceSpindle"):
        target = shifted(stock[part], (0, 110, 0))
        for n in FORK:
            a = shifted(stock[n], (0, 110, 0))
            ordered_segment(out, "fork_lift", n, part, a, target, (0, 0, 12))
            ordered_segment(out, "fork_escort", n, part, shifted(a, (0, 0, 12)), target, (0, 48, 0))
    a = shifted(stock["WSServiceFork"], (0, 110, 0))
    for name in ("InstalledPiece327", "InstalledPiece181"):
        b = shifted(stock[name], (0, 110, 0))
        out["exact_contact_sweeps"][f"fork lift / {name}"] = face_sweep_along_z(a, b, 12)
        out["exact_contact_sweeps"][f"fork escort / {name}"] = local_face_sweep(shifted(a, (0, 0, 12)), b, 0, 48)
    write(path, out)


def battery_escort():
    path = WORK / "D-affected-escort.json"
    out = {"escorted_payload": {}, "screw_backoff": {}, "invalid_exchange_operands": {},
           "condition": "Clear saddle corridor requires both screws in the service tray before the escort."}
    stage = {n: shifted(operand(n), (0, 0, -25)) if n in (SCREW, "BatteryMountScrew001")
             else operand(n) for n in BATTERY}
    fixed = {n: operand(n) for n in (FRAME, *CORE)}
    fixed.update({n: stage[n] for n in (SCREW, "BatteryMountScrew001", NUT)})
    for n in archive_stock("D-escorted"):
        try:
            a = shifted(operand(n, "D-escorted"), (0, 0, 65))
        except (RuntimeError, ValueError, AssertionError) as error:
            out["invalid_exchange_operands"][n] = str(error)
            continue
        for p, b in fixed.items():
            ordered_segment(out, "escorted_payload", n, p, a, b, (0, 0, -65), padding(n))
        write(path, out)
    for index, screw in enumerate((SCREW, "BatteryMountScrew001")):
        a = operand(screw)
        for peer in ("BatteryStock", *CORE, ("BatteryMountScrew001", SCREW)[index]):
            ordered_segment(out, "screw_backoff", screw, peer, a, operand(peer), (0, 0, -25))
    saddle = shifted(operand(SADDLE, "D-escorted"), (0, 0, 65))
    out["saddle_frame_release_contact"] = face_sweep_along_z(saddle, operand(FRAME), -65)
    # Pilot and saddle register at the seated end and are checked in the native
    # interface sequence, where intentional screw engagement is identified.
    write(path, out)


def converter():
    stage = "G-staged"
    shapes = {n: operand(n, stage) for n in archive_stock(stage)}
    peer_names = [n for n in shapes if not n.startswith("Stepdown")]
    out = {k: {} for k in ("board_slide", "tray_lift_6", "tray_dogleg_2p2", "tray_lift_74")}
    out["exact_registration_sweep"] = face_sweep_along_z(shapes["StepdownOpenTray"], shapes["InstalledPiece181"], 6)
    path = WORK / "G-continuous.json"
    board = shapes[CONVERTER]
    for peer in peer_names:
        ordered_segment(out, "board_slide", CONVERTER, peer, board, shapes[peer],
                        (0, 60, 0), padding(peer))
    final_board = shifted(board, (0, 60, 0))
    for n in TRAY:
        a = shapes[n]
        for p in (*peer_names, CONVERTER):
            b = final_board if p == CONVERTER else shapes[p]
            ordered_segment(out, "tray_lift_6", n, p, a, b, (0, 0, 6), padding(p))
            intermediate = shifted(a, (0, 0, 6))
            ordered_segment(out, "tray_dogleg_2p2", n, p, intermediate, b, (0, 2.2, 0), padding(p))
            opened = shifted(intermediate, (0, 2.2, 0))
            ordered_segment(out, "tray_lift_74", n, p, opened, b, (0, 0, 74), padding(p))
        write(path, out)


if __name__ == "__main__":
    {"H": ws_withdrawal, "D": battery_escort, "G": converter}[sys.argv[1]]()
