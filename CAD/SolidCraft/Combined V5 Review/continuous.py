"""Continuous operating and service clearance on bounded archive transfers."""
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
WS = OWN.parent / "solidcraft-220-v4-ws-clearance"
V4 = OWN.parent / "solidcraft-220-v4-combined-service"
PITCH = OWN.parent / "solidcraft-220-v4-pitch-motion"
sys.path.insert(0, str(WS))
from intervals import (
    AXIAL, CARRIER, CORE, FIXED, FRAME, GUARD, MOTOR, NUT, PLANET, SADDLE, SCREW,
    SHELLS, V, Y, Part, WORK, box, bounds, collision, metric, load, angular_pair,
    cradle_plate, frame_motor, read, write,
)
from angular_contact import proof as thrust_proof
from hold import limited_peer, coaxial_bands
from shell_tight import AXIAL_MARGIN, dynamic_box_upper, gap_in_clip
from ws_service import PACKET

CRADLE = "InstalledPiece327"
PLATE = "InstalledPiece181"
BATTERY = ("BatteryStock", SADDLE, SCREW, "BatteryMountScrew001", NUT)
FRAME_PEERS = (FRAME, "AxialRightBayFrame", "AxialBayBridge")
DOCK_PREFIX = ("V78XT60", "MaleBootClamp", "OutboardBridge")


def archive_stock(scope="operating"):
    directory = WORK / scope
    transfer = {}
    for p in sorted(directory.glob("batch-*.json")):
        transfer.update(read(p)["transfers"])
    assert transfer, scope
    return transfer


def operand(n, scope="operating"):
    if n == FRAME:
        return load(WORK / "frame-753-after.brep")
    path = WORK / scope / f"{n}.step"
    s = load(path)
    assert not s.isNull() and s.isValid() and len(s.Solids) == 1, (path.name, metric(s))
    return s


def wires(scope):
    return tuple(n for n in archive_stock(scope) if n.startswith(("Pack ", "Converter ")))


def padding(n):
    if n.endswith("sleeve envelope"):
        return .002
    if n.startswith("Converter "):
        return .252
    if n.startswith("Pack "):
        return .102
    return 0.


def axis_gap(a, b):
    return max(max(x - w, z - y) for x, y, z, w in zip(*a, *b, strict=True))


def enclosing_shift(shape, delta):
    lo, hi = bounds(shape)
    return (tuple(x + min(0, v) for x, v in zip(lo, delta)),
            tuple(x + max(0, v) for x, v in zip(hi, delta)))


def shifted(shape, delta):
    result = shape.copy()
    result.translate(V(*delta))
    return result


def straight(a, b, distance, pad=0.):
    """Exact midpoint distances with rigid travel as a Lipschitz bound."""
    speed = V(*distance).Length
    threshold = GUARD + pad
    cover = enclosing_shift(a, distance)
    sep = axis_gap(cover, bounds(b)) - threshold
    if sep > 0:
        return {"certified": True, "lower_mm": sep, "method": "translation cover"}
    clip = b.common(box(tuple(x - threshold - .05 for x in cover[0]),
                        tuple(x + threshold + .05 for x in cover[1]))).removeSplitter()
    if not clip.Solids:
        return {"certified": True, "lower_mm": .05, "method": "empty exact corridor"}
    if not clip.isValid():
        return {"certified": False, "method": "invalid bounded STEP translation peer"}
    queue = [(0., 1.)]
    intervals = []
    while queue:
        lo, hi = queue.pop()
        mid = (lo + hi) / 2
        q = shifted(a, tuple(mid * v for v in distance))
        gap = q.distToShape(clip)[0]
        lower = gap - speed * (hi - lo) / 2 - threshold
        if lower > 0:
            intervals.append([lo, hi, lower])
            continue
        hit = q.common(clip).Volume if gap <= GUARD else 0.
        if hit > .000002 or speed * (hi - lo) < .0125:
            return {"certified": False, "common_mm3": hit, "gap_mm": gap,
                    "station": mid, "stroke_mm": distance, "interval": [lo, hi]}
        queue.extend(((mid, hi), (lo, mid)))
    return {"certified": True, "method": "bounded exact translation intervals",
            "lower_mm": min(i[2] for i in intervals), "intervals": intervals}


def shape_parity():
    xfers = archive_stock()
    result = {}
    for n, row in xfers.items():
        actual = row["measurement"]
        try:
            shape = operand(n)
            lo, hi = bounds(shape)
            bb = actual["bbox"]
            residual = max(abs(i - j) for i, j in zip((*lo, *hi), (*bb["min"], *bb["max"])))
            volume = abs(shape.Volume - actual["volume_mm3"])
            result[n] = {"valid_single_solid": True, "volume_gap_mm3": volume, "box_gap_mm": residual,
                         "STEP_to_native_within_guard": residual < GUARD and volume < max(.03, shape.Volume * .0005),
                         "transfer_sha256": row["step_sha256"]}
        except (RuntimeError, ValueError, AssertionError) as error:
            result[n] = {"valid_single_solid": False, "error": str(error)}
    write(WORK / "operating-transfer.json", result)


def operating():
    a = {n: operand(n) for n in (*CORE, *FIXED, *AXIAL, *SHELLS)}
    out = {"intervals": {}, "both_shells_full_roll": {}, "padded_wire_pairs": {},
           "retained_dock_pairs": {}, "unavailable_wire_transfers": {}}
    path = WORK / "continuous-WS.json"
    for n in CORE:
        for peer in (*AXIAL, *FIXED):
            if (n, peer) == (CRADLE, FRAME) or (n, peer) == ("InstalledPiece326", PLATE):
                continue
            if n == MOTOR and peer == FRAME:
                row = frame_motor(a[n], a[peer])
            elif n == CRADLE and peer == PLATE:
                row = cradle_plate(a[n], a[peer])
            elif n == CRADLE and peer in ("WSServiceSpindle", "WSAxialClamp"):
                row = coaxial_bands(a[n], a[peer], peer)
            else:
                lo, hi = bounds(a[n])
                plo, phi = bounds(a[peer])
                b = a[peer]
                if max(lo[1] - phi[1], plo[1] - hi[1]) <= GUARD:
                    b = limited_peer(a[n], b, n)
                row = angular_pair(n, peer, a[n], b)
                if row.get("lower_mm") is not None:
                    row["lower_mm"] = min(row["lower_mm"], .1 - GUARD)
            out["intervals"][f"{n} / {peer}"] = row
            write(path, out)
    for sh in SHELLS:
        shell = a[sh]
        inner = shell.distToShape(Part.Vertex(V()))[0]
        checks = {}
        for n in (*CORE, *FIXED):
            xlo, xhi, outer = dynamic_box_upper(a[n], n)
            if inner - outer >= AXIAL_MARGIN:
                lower = inner - outer
            else:
                sl = gap_in_clip(shell, xlo, xhi, inner)
                radial = sl["inner_radial_mm"]
                lower = min(AXIAL_MARGIN, radial - outer) if radial is not None else AXIAL_MARGIN
            checks[n] = {"lower_mm": lower - GUARD, "certified": lower > GUARD,
                         "independent_ShellRoll_deg": [0, 360], "WS_deg": [-90, 90]}
        out["both_shells_full_roll"][sh] = checks
        write(path, out)
    transfer = archive_stock()
    dock = [n for n in transfer if n.startswith(DOCK_PREFIX)]
    for peer in (*wires("operating"), *dock):
        try:
            b = operand(peer)
        except (RuntimeError, ValueError, AssertionError) as error:
            out["unavailable_wire_transfers"][peer] = str(error)
            continue
        key = "retained_dock_pairs" if peer in dock else "padded_wire_pairs"
        for n in CORE:
            out[key][f"{n} / {peer}"] = angular_pair(n, peer, a[n], b, padding=padding(peer))
        write(path, out)


def thrust():
    from intervals import plane_clip, radius_boundary
    a, frame = operand(CRADLE), operand(FRAME)
    r = radius_boundary(a)
    lo, hi = bounds(a)
    z = (max(abs(lo[0]), abs(hi[0]))**2 + max(0, hi[2])**2)**.5
    region = frame.common(box((-r-.03,14.57,-r-.03),(.03,41,z+.03))).removeSplitter()
    report = thrust_proof(plane_clip(a,14.57,41.08), region)
    write(WORK / "full-frame-thrust.json", report)


def pitch_peers():
    rows = read(PITCH / "motion.json")["pairs"]
    report = {"full_WS_vs_all_phase_tip_cylinders": {}, "new_support_material_vs_tips": {}}
    shape_names = (*PACKET, SADDLE, SCREW)
    peers = {n: operand(n) for n in shape_names}
    added = {n: load(WS / f"{n}.step") for n in ("ws-left-anchor-boss", "ws-left-pilot-fill")}
    added["saddle pad"] = box((-36.1,15.16,-54.29),(-31.7,19.20,-52.97))
    added[SCREW] = peers[SCREW]
    for mesh, row in rows.items():
        for n, g in row["operands"].items():
            x, x2 = g["working_x_mm"]
            y, z = g["axis_center_yz_mm"]
            # Include certified independent radial center tolerance.
            radius = g["tip_radius_mm"] + .025
            tip = Part.makeCylinder(radius, x2 - x, V(x, y, z), V(1, 0, 0))
            for name in PACKET:
                shape = peers[name]
                if name in CORE:
                    result = angular_pair(name, n, shape, tip)
                else:
                    gap = shape.distToShape(tip)[0]
                    result = {"lower_mm": gap - GUARD, "certified": gap > GUARD}
                report["full_WS_vs_all_phase_tip_cylinders"][f"{mesh} / {n} / {name}"] = result
            for name, shape in added.items():
                gap = shape.distToShape(tip)[0]
                report["new_support_material_vs_tips"][f"{mesh} / {n} / {name}"] = {
                    "lower_mm": gap-GUARD, "certified": gap>GUARD}
        write(WORK / "pitch-changed-peers.json", report)


def fixed_wires():
    fixed = {n: operand(n) for n in (FRAME, SADDLE, SCREW)}
    out = {}
    for name in wires("operating"):
        a = operand(name)
        for peer, b in fixed.items():
            out[f"{name} / {peer}"] = straight(a, b, (0, 0, 0), padding(name))
    write(WORK / "fixed-wire-peers.json", out)


if __name__ == "__main__":
    {"fidelity": shape_parity, "WS": operating, "thrust": thrust, "pitch": pitch_peers, "fixed-wires": fixed_wires}[sys.argv[1]]()
