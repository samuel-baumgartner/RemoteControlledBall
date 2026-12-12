"""Refit Ball_v7 to the already-printed v2 shell.

Does not copy Ball_v6 over Ball_v7. Retargets generator features to ballgen7, restores the
printed shell parameters, adds the pole adapters, and places the 20T main pinion on the
internal 60T ring. The ring is internal, so the centre distance is module*(60-20)/2.
"""
import math
import os
import re
import shutil
import sys
import time
import zipfile

import FreeCAD as App
import Part
import InvoluteGearFeature  # noqa: F401  document gear profiles
import ballgen7 as bg

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from parallel_collision import check_pairs

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
DST = ROOT + "Ball_v7.FCStd"
V2 = ROOT + "Ball_ringgear_v2.FCStd"
LOG_PATH = ROOT + "_out_v7_shell.txt"

PRINTED = {
    "PendulumFrame", "BatteryCase", "GArmPlateR", "WSGearPrint", "MainGear",
    "GSideExtR", "GSideExtL", "GArmR", "GArmL", "CapR", "CapL",
    "ShellRightJ", "ShellLeftJ", "GStriker",
    "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL",
    "GArmLidR", "GArmLidL", "GPoleAdapterR", "GPoleAdapterL",
}
HARDWARE = {
    "SideMotorR", "SideMotorL", "MainMotor", "WSMotor",
    "GBoard_cnc", "GBoard_steck", "GBoard_stepdown",
    "Battery", "PoleBearingR", "PoleBearingL",
    "GSwitchA", "GSwitchB", "GXT60", "GCoins",
}
KEEP_VISIBLE = PRINTED | HARDWARE | {"Pendulum", "ShellAssembly"}

SHELL_PARAMS = {
    "pole_bearing_od": 24.0,
    "pole_bearing_width": 5.0,
    "pole_bearing_x": 89.0,
    "ring_pitch_radius": 60.0,
    "ring_teeth": 60,
    "ring_width": 6.0,
    "ring_x": 59.5,
}


def log_line(fh, text):
    print(text, flush=True)
    fh.write(text + "\n")
    fh.flush()


def _gui_name(name):
    return (name == "GuiDocument.xml" or name.startswith("ShapeAppearance")
            or name.startswith("LineColorArray") or name.startswith("PointColorArray"))


def gui_blob(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist() if _gui_name(n)}


def inject_gui(path, gui):
    if not gui:
        return
    tmp = path + ".gui_tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            if _gui_name(info.filename):
                continue
            zout.writestr(info, zin.read(info.filename))
        for name, data in gui.items():
            zout.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp, path)


def retarget_modules(path):
    tmp = path + ".mod_tmp"
    count = 0
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "Document.xml":
                text = data.decode("utf-8")
                count = text.count('module="ballgen6"')
                text = text.replace('module="ballgen6"', 'module="ballgen7"')
                data = text.encode("utf-8")
            zout.writestr(info, data)
    os.replace(tmp, path)
    return count


def show_printed_only(path):
    with zipfile.ZipFile(path) as zin:
        gui = zin.read("GuiDocument.xml").decode("utf-8")
        doc = zin.read("Document.xml").decode("utf-8")
        others = {n: zin.read(n) for n in zin.namelist() if n != "GuiDocument.xml"}
    template = re.search(r'(<ViewProvider name="GStriker".*?</ViewProvider>)', gui, re.S).group(1)
    have = set(re.findall(r'<ViewProvider name="([^"]+)"', gui))
    names = re.findall(r'<Object type="[^"]+" name="([^"]+)"', doc)

    def vis(block, name):
        want = "true" if name in KEEP_VISIBLE else "false"
        return re.sub(r'(<Property name="Visibility"[\s\S]*?<Bool value=")(true|false)(")',
                      rf'\g<1>{want}\3', block, count=1)

    gui = re.sub(r'<ViewProvider name="([^"]+)"[\s\S]*?</ViewProvider>',
                 lambda m: vis(m.group(0), m.group(1)), gui)
    blocks = []
    for i, name in enumerate(n for n in names if n not in have):
        block = template.replace('name="GStriker"', f'name="{name}"', 1)
        block = re.sub(r'treeRank="\d+"', f'treeRank="{900 + i}"', block, count=1)
        blocks.append(vis(block, name))
    if blocks:
        gui = gui.replace("</ViewProviderData>", "\n        " + "\n        ".join(blocks) + "\n    </ViewProviderData>")
    count = len(re.findall(r'<ViewProvider name="', gui))
    gui = re.sub(r'(<ViewProviderData Count=")\d+(")', rf'\g<1>{count}\2', gui, count=1)
    tmp = path + ".vis_tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in others.items():
            zout.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
        zout.writestr("GuiDocument.xml", gui, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp, path)


def bbox_delta(a, b):
    ba, bb = a.BoundBox, b.BoundBox
    return max(abs(ba.XMin - bb.XMin), abs(ba.XMax - bb.XMax),
               abs(ba.YMin - bb.YMin), abs(ba.YMax - bb.YMax),
               abs(ba.ZMin - bb.ZMin), abs(ba.ZMax - bb.ZMax))


def fmt_bb(bb):
    if bb is None:
        return ""
    return f"[{bb.XMin:.1f}..{bb.XMax:.1f}, {bb.YMin:.1f}..{bb.YMax:.1f}, {bb.ZMin:.1f}..{bb.ZMax:.1f}]"


def overlap(a, b):
    try:
        if a is None or b is None or a.isNull() or b.isNull():
            return -1.0, None
        if not a.BoundBox.intersect(b.BoundBox):
            return 0.0, None
        dist = a.distToShape(b)[0]
        if dist > 0.05:
            return 0.0, None
        common = a.common(b)
        return common.Volume, common.BoundBox
    except Exception as ex:
        return -1.0, ex


def max_deviation(a, b, samples=80):
    """Edge midpoints lie on the shape. A trimmed face's parameter centre often does not."""
    edges = list(a.Edges)
    if not edges:
        return 0.0, 0
    step = max(1, len(edges) // samples)
    worst = 0.0
    used = 0
    for edge in edges[::step]:
        try:
            point = edge.valueAt(0.5 * (edge.FirstParameter + edge.LastParameter))
        except Exception:
            continue
        used += 1
        worst = max(worst, b.distToShape(Part.Vertex(point))[0])
    return worst, used


def place_side_motors(w):
    """Drop the side steppers around the axle until the body misses the tilted main motor and the ring band.

    The 5:1 centre distance stays 36 mm. The body cannot also move out in x: it is longer than the gap
    between the main motor face and the printed ring.
    """
    main = Part.makeBox(39.5, 42.3, 42.3, App.Vector(-9.5, -40.0 - 21.15, -21.15))
    main.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -40.0)
    ring = Part.makeCylinder(100.0, 7.0, App.Vector(59.2, 0, 0), App.Vector(1, 0, 0))
    ring = ring.cut(Part.makeCylinder(57.0, 9.0, App.Vector(58.2, 0, 0), App.Vector(1, 0, 0)))
    best = None
    for step in range(16, 34):
        alpha = step * 2.5
        ay = -36.0 * math.cos(math.radians(alpha))
        az = -36.0 * math.sin(math.radians(alpha))
        body = Part.makeBox(39.5, 42.3, 42.3, App.Vector(19.2, ay - 21.15, az - 21.15))
        conn = Part.makeBox(9.4, 16.2, 8.0, App.Vector(19.2, ay - 8.1, az - 21.15 - 8.0))
        motor = body.fuse(conn)
        hit_m = motor.common(main).Volume
        hit_r = motor.common(ring).Volume
        w(f"  side angle {alpha:.1f} main {hit_m:.2f} ring {hit_r:.2f}")
        if hit_r < 0.05 and (best is None or hit_m < best[0] - 0.01):
            best = (hit_m, ay, az, alpha)
    if best is None:
        raise RuntimeError("no side-motor angle clears the printed ring")
    return best[1], best[2], best[3]


def arm_pinion_phase(params):
    """Tooth phase of the 15T pinion against the 75T gear after the motor moves around the axle."""
    gear = bg.arm_gear(bg.P(params), 1)
    period = 360.0 / 15.0

    def mesh(phase):
        params.arm_pinion_phase = phase
        tooth = bg.arm_pinion(bg.P(params), 1)
        try:
            return tooth.common(gear).Volume
        except Exception:
            return 1e9

    best = min((mesh(k * period / 24.0), k * period / 24.0) for k in range(24))
    lo = best[1]
    best = min((mesh(lo + (k - 2) * period / 96.0), lo + (k - 2) * period / 96.0) for k in range(5))
    return best[1]


# Solid overlap above this is a real intersection. Listed pairs may touch, up to the given volume,
# because that touch is the fit: mesh backlash, a snap in its groove, a bearing in its seat, a clip.
FIT_VOLUME = {
    frozenset(("GSideExtR", "GArmR")): 2.0,
    frozenset(("GSideExtL", "GArmL")): 2.0,
    frozenset(("GSideExtR", "GAxleClampR")): 8.0,  # thick C pressed onto the neck flats
    frozenset(("GSideExtL", "GAxleClampL")): 8.0,
    frozenset(("MainGear", "ShellRightJ")): 2.0,
    frozenset(("MainGear", "RingGear")): 2.0,
    frozenset(("GArmPinionR", "GArmGearR")): 8.0,
    frozenset(("GArmPinionL", "GArmGearL")): 8.0,
    frozenset(("WSMotor", "WSGearPrint")): 8.0,  # pinion bore pressed on the D shaft
    frozenset(("WSGearPrint", "GArmPlateR")): 8.0,
    frozenset(("GArmPlateR", "PendulumFrame")): 30.0,
    frozenset(("PoleBearingR", "GPoleAdapterR")): 12.0,
    frozenset(("PoleBearingL", "GPoleAdapterL")): 12.0,
    frozenset(("GPoleAdapterR", "ShellRightJ")): 12.0,
    frozenset(("GPoleAdapterL", "ShellLeftJ")): 12.0,
    frozenset(("CapR", "ShellRightJ")): 40.0,
    frozenset(("CapL", "ShellLeftJ")): 40.0,
}
MESH_GAP = {
    frozenset(("MainGear", "RingGear")): 0.35,
    frozenset(("GArmPinionR", "GArmGearR")): 0.6,
    frozenset(("GArmPinionL", "GArmGearL")): 0.6,
    frozenset(("WSGearPrint", "GArmPlateR")): 0.6,
}


def radial_extent(box, axis):
    if axis == "y":
        return max(abs(box.XMin), abs(box.XMax), abs(box.ZMin), abs(box.ZMax))
    if axis == "x":
        return max(abs(box.YMin), abs(box.YMax), abs(box.ZMin), abs(box.ZMax))
    return max(abs(box.XMin), abs(box.XMax), abs(box.YMin), abs(box.YMax))


def slide_blocked(part, direction, distance, steps, blockers, axis=None, axis_radius=None):
    """Walk the part out along direction. A hit farther than axis_radius from that axis blocks assembly."""
    found = []
    step = App.Vector(direction)
    step = step * (1.0 / step.Length)
    for i in range(1, steps + 1):
        moved = part.copy()
        moved.translate(step * (distance * i / steps))
        for name, shape in blockers:
            vol, box = overlap(moved, shape)
            if vol <= 0.5 or not hasattr(box, "XMin"):
                continue
            if axis is not None and radial_extent(box, axis) <= axis_radius:
                continue
            found.append(f"{name} {vol:.1f} mm3 at step {i} {fmt_bb(box)}")
        if found:
            return found
    return found


def buried(part, solid):
    """True when almost all of part lies inside solid, so it cannot be a separate piece."""
    if part.Volume < 1.0:
        return False
    try:
        inside = part.common(solid).Volume
        outside = part.cut(solid).Volume
    except Exception:
        return False
    return inside > 0.85 * part.Volume and outside < 0.05 * part.Volume


def _cover_spans(lo, hi, interiors, pad=1.0):
    """Positive-length spans whose union covers [lo, hi]. Cuts outside that range are ignored."""
    lo, hi = (lo, hi) if hi >= lo else (hi, lo)
    if hi - lo < 1e-6:
        return [(lo - 0.5, hi + 0.5)]
    cuts = [lo]
    cuts.extend(sorted(c for c in interiors if lo < c < hi))
    cuts.append(hi)
    spans = []
    for start, end in zip(cuts, cuts[1:]):
        if end - start < 1e-6:
            continue
        spans.append((start - pad, end + pad))
    return spans or [(lo - 0.5, hi + 0.5)]


def _band_boxes(bb):
    """Overlapping boxes covering the shell. A ring band, on either side, is split into quadrants."""
    x_spans = _cover_spans(bb.XMin, bb.XMax, (-74.0, -48.0, 48.0, 74.0))
    boxes = []
    for x0, x1 in x_spans:
        ring = (x0 < 76.0 and x1 > 48.0) or (x0 < -48.0 and x1 > -76.0)
        y_spans = _cover_spans(bb.YMin, bb.YMax, (0.0,)) if ring else [(bb.YMin - 1.0, bb.YMax + 1.0)]
        z_spans = _cover_spans(bb.ZMin, bb.ZMax, (0.0,)) if ring else [(bb.ZMin - 1.0, bb.ZMax + 1.0)]
        for y0, y1 in y_spans:
            for z0, z1 in z_spans:
                boxes.append((x0, x1, y0, y1, z0, z1))
    return boxes


def _octant_boxes(bb):
    boxes = []
    for x0, x1 in _cover_spans(bb.XMin, bb.XMax, (0.5 * (bb.XMin + bb.XMax),), pad=0.5):
        for y0, y1 in _cover_spans(bb.YMin, bb.YMax, (0.5 * (bb.YMin + bb.YMax),), pad=0.5):
            for z0, z1 in _cover_spans(bb.ZMin, bb.ZMax, (0.5 * (bb.ZMin + bb.ZMax),), pad=0.5):
                boxes.append((x0, x1, y0, y1, z0, z1))
    return boxes


def _clip(shape, bounds):
    """Clip to a box. A zero or reversed edge is opened to a minimum thickness instead of throwing."""
    ordered = []
    for start, end in zip(bounds[0::2], bounds[1::2]):
        start, end = (start, end) if end >= start else (end, start)
        if end - start < 0.5:
            mid = 0.5 * (start + end)
            start, end = mid - 0.5, mid + 0.5
        ordered.extend((start, end))
    x0, x1, y0, y1, z0, z1 = ordered
    if min(x1 - x0, y1 - y0, z1 - z0) <= 0:
        return None
    box = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))
    piece = shape.common(box)
    if piece.isNull() or piece.Volume < 1.0:
        return None
    return piece


def frame_shell_pieces(frame, shells, log):
    """Split the frame and each shell half before comparing them.

    The whole frame against a whole shell half is one boolean on two dense solids.
    That pair exceeded 300s without answering, which is not evidence they are clear.
    A real overlap sits in one of these pieces and is still reported.
    """
    pieces = {}
    labels = {}
    for index, bounds in enumerate(_octant_boxes(frame.BoundBox)):
        piece = _clip(frame, bounds)
        if piece is None:
            continue
        key = f"PendulumFrame#{index}"
        pieces[key] = piece
        labels[key] = "PendulumFrame"
    for shell_name, shell in shells.items():
        for index, bounds in enumerate(_band_boxes(shell.BoundBox)):
            piece = _clip(shell, bounds)
            if piece is None:
                continue
            key = f"{shell_name}#{index}"
            pieces[key] = piece
            labels[key] = shell_name
    log(f"frame/shell split: {sum(name.startswith('Pendulum') for name in pieces)} frame pieces, "
        f"{len(pieces) - sum(name.startswith('Pendulum') for name in pieces)} shell pieces")
    return pieces, labels


def part_pieces(shape, name, labels):
    """Octants of one solid. The union covers it, and a zero-volume octant is skipped."""
    pieces = {}
    for index, bounds in enumerate(_octant_boxes(shape.BoundBox)):
        piece = _clip(shape, bounds)
        if piece is None:
            continue
        key = f"{name}#{index}"
        pieces[key] = piece
        labels[key] = name
    return pieces


def clear_set(params, name, value):
    try:
        params.setExpression(name, None)
    except Exception:
        pass
    setattr(params, name, value)


def main():
    with zipfile.ZipFile(DST) as baseline:
        if b'ballgen7_functional' in baseline.read("Document.xml"):
            raise RuntimeError("This legacy shell migration would replace the functional V7 proxies and motion. Use the functional builder with its original backup instead.")
    t0 = time.time()
    log = open(LOG_PATH, "w")
    w = lambda text: log_line(log, text)

    gui = gui_blob(DST)
    nmod = retarget_modules(DST)
    w(f"retargeted module=ballgen6 -> ballgen7 on {nmod} features")

    doc = App.openDocument(DST)
    params = doc.getObject("Params")
    if doc.Label != "Ball_v7":
        doc.Label = "Ball_v7"
        w(f"document label set to {doc.Label}")

    for name, value in SHELL_PARAMS.items():
        clear_set(params, name, value)
    # 20T pinion. The ring is internal (ExternalGear false), so the existing expression
    # main_motor_radius = module*(ring_teeth - pinion_teeth)/2 places it at 40 mm.
    # module*(60+20)/2 = 80 mm is the external sum and would miss this ring.
    clear_set(params, "pinion_teeth", 20)
    # Side-stepper body stops 0.8 mm before the printed ring band. The boss and shaft
    # stay inside the ring bore. The 5:1 pair moves together along x.
    clear_set(params, "arm_motor_x", float(params.ring_x) - 0.8 - float(params.motor_length))
    # 3.00 deg was the backlash mesh on this ring: no solid overlap, 0.10 mm gap.
    clear_set(params, "pinion_phase", 3.0)
    clear_set(params, "swing", 0.0)
    axis = place_side_motors(w)
    clear_set(params, "arm_axis_y", axis[0])
    clear_set(params, "arm_axis_z", axis[1])
    phase = arm_pinion_phase(params)
    clear_set(params, "arm_pinion_phase", phase)
    w(f"shell params restored; pinion_teeth {int(params.pinion_teeth)}; arm_motor_x {float(params.arm_motor_x):.2f}")
    w(f"side motor axis y {axis[0]:.2f} z {axis[1]:.2f} ({axis[2]:.1f} deg below -y); arm pinion phase {phase:.2f}")

    for kind, name, label in (
            ("PoleAdapterR", "GPoleAdapterR", "Pole bearing adapter right (printed, pops into the shell seat)"),
            ("PoleAdapterL", "GPoleAdapterL", "Pole bearing adapter left (printed, pops into the shell seat)")):
        obj = doc.getObject(name)
        if obj is None:
            obj = bg.make(doc, name, kind, params, label)
            w(f"added {name}")
        else:
            obj.Kind = kind
            obj.Params = params
            w(f"kept {name}")
        obj.setExpression(".Placement", "placement(vector(0; 0; 0); rotation(vector(1; 0; 0); Params.shell_angle))")
    for kind, name, label in (
            ("AxleClampR", "GAxleClampR", "Thick clamp on the right arm neck"),
            ("AxleClampL", "GAxleClampL", "Thick clamp on the left arm neck")):
        obj = doc.getObject(name)
        if obj is None:
            obj = bg.make(doc, name, kind, params, label)
            w(f"added {name}")
        else:
            obj.Kind = kind
            obj.Params = params
            w(f"kept {name}")

    # The connector stands 8 mm past the motor body. The slot has to cover it or the connector is inside the frame.
    doc.getObject("MainSlot").setExpression(
        "Height", "(21.15 mm + 8 mm + 0.6 mm) - (-21.15 mm - Params.motor_clearance)")
    # The pinion bore's flat is on the +z side of the shaft. The motor placement turns local -z onto that side.
    flat = doc.getObject("WSMotorShaftFlat")
    place = flat.Placement
    place.Base.z = -5.0
    flat.Placement = place
    w("main-motor slot covers the connector; weight-shift shaft flat faces the pinion bore")

    for obj in doc.Objects:
        try:
            obj.touch()
        except Exception:
            pass
    w(f"recomputing ({time.time() - t0:.0f} s)")
    doc.recompute()
    bad = [obj.Name for obj in doc.Objects if any(flag in obj.State for flag in ("Invalid", "Error"))]
    w(f"recompute {time.time() - t0:.0f} s; invalid {bad}")

    cd = float(params.main_motor_radius)
    teeth = doc.getObject("PinionTeeth").Shape.BoundBox
    w(f"pinion {int(params.pinion_teeth)}T on {int(params.ring_teeth)}T internal ring, "
      f"centre distance {cd:.2f} mm, tooth x {teeth.XMin:.2f}..{teeth.XMax:.2f} "
      f"(printed band {float(params.ring_x):.2f}..{float(params.ring_x) + float(params.ring_width):.2f})")
    w("main motor, pinion and frame follow main_motor_radius; the ring band was not moved")

    ring = doc.getObject("RingGear").Shape
    gear = doc.getObject("MainGear").Shape
    mesh_vol, mesh_box = overlap(gear, ring)
    w(f"pinion phase {float(params.pinion_phase):.3f} deg, mesh volume {mesh_vol:.3f} mm3, "
      f"gap {gear.distToShape(ring)[0]:.3f} mm")

    xi = float(params.pole_bearing_x) + float(params.pole_bearing_width) - float(params.bearing_width)
    xo = float(params.pole_bearing_x) + float(params.pole_bearing_width)
    w(f"bearing stack: seat x {float(params.pole_bearing_x):.2f}..{xo:.2f} od {float(params.pole_bearing_od):.1f}, "
      f"608 x {xi:.2f}..{xo:.2f} od {float(params.bearing_od):.1f}")
    for name in ("GPoleAdapterR", "PoleBearingR", "GSideExtR", "CapR", "GArmR"):
        shape = doc.getObject(name).Shape
        box = shape.BoundBox
        w(f"  {name}: x {box.XMin:.2f}..{box.XMax:.2f} vol {shape.Volume:.0f} valid {shape.isValid()}")

    w(f"comparing shells to v2 ({time.time() - t0:.0f} s)")
    other = App.openDocument(V2)
    failures = []
    for name in ("ShellLeftJ", "ShellRightJ"):
        new = doc.getObject(name).Shape
        old = other.getObject(name).Shape
        dvol = new.Volume - old.Volume
        dbox = bbox_delta(new, old)
        dev_ab, n_ab = max_deviation(new, old)
        dev_ba, n_ba = max_deviation(old, new)
        sym = None
        if abs(dvol) > 1.0 or dbox > 0.05 or max(dev_ab, dev_ba) > 0.05:
            try:
                sym = new.cut(old).Volume + old.cut(new).Volume
            except Exception as ex:
                w(f"  {name} symmetric difference failed: {ex}")
        w(f"  {name}: vol v7 {new.Volume:.2f} v2 {old.Volume:.2f} dV {dvol:.3f} "
          f"sym {sym if sym is not None else 0:.3f} bbox d {dbox:.4f} "
          f"max dev {max(dev_ab, dev_ba):.4f} mm ({n_ab}+{n_ba} samples)")
        if abs(dvol) > 1.0 or dbox > 0.05 or max(dev_ab, dev_ba) > 0.05:
            failures.append(f"{name} no longer matches the printed shell")
    App.closeDocument(other.Name)

    shells = {name: doc.getObject(name).Shape for name in ("ShellLeftJ", "ShellRightJ")}
    names = [name for name in (
        "PendulumFrame", "MainMotor", "MainGear", "SideMotorR", "SideMotorL",
        "CapR", "CapL", "GSideExtR", "GSideExtL", "GArmR", "GArmL",
        "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL", "GAxleClampR", "GAxleClampL",
        "GArmLidR", "GArmLidL", "Battery", "BatteryCase", "WSMotor", "WSGearPrint",
        "GPoleAdapterR", "GPoleAdapterL", "PoleBearingR", "PoleBearingL",
        "GXT60", "GBallast", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GCoins", "GStriker",
        "GArmPlateR") if doc.getObject(name)]
    shapes = {name: doc.getObject(name).Shape for name in names}
    frame_pieces, piece_label = {}, {}
    if "PendulumFrame" in shapes:
        frame_pieces, piece_label = frame_shell_pieces(shapes["PendulumFrame"], shells, w)
        shapes.update(frame_pieces)
    frame_keys = [key for key in frame_pieces if key.startswith("PendulumFrame#")]
    shell_keys = [key for key in frame_pieces if key.startswith("Shell")]
    if "PendulumFrame" in names and (not frame_keys or not shell_keys):
        failures.append("frame/shell split produced no pieces to compare")

    # Whole frame against a whole shell half, or against a whole arm gear, is not
    # submitted. Each of those booleans exceeded 300s without a volume, and an
    # unfinished batch is not a clearance. Octants cover both solids.
    heavy_with_frame = ("GArmGearR", "GArmGearL")
    gear_piece_keys = []
    for gear_name in heavy_with_frame:
        if gear_name not in shapes:
            continue
        pieces = part_pieces(shapes[gear_name], gear_name, piece_label)
        if not pieces:
            failures.append(f"{gear_name} split produced no pieces to compare with the frame")
            continue
        shapes.update(pieces)
        gear_piece_keys.extend(pieces)
        w(f"{gear_name} split: {len(pieces)} pieces")

    static_plan = [("static", name, shell_name) for name in names if name != "PendulumFrame" for shell_name in shells]
    static_plan += [("static", frame_key, shell_key) for frame_key in frame_keys for shell_key in shell_keys]
    heavy_pairs = {frozenset(("PendulumFrame", name)) for name in heavy_with_frame}
    static_plan += [("self", a_name, b_name) for i, a_name in enumerate(names) for b_name in names[i + 1:]
                    if frozenset((a_name, b_name)) not in heavy_pairs]
    static_plan += [("self", frame_key, gear_key) for frame_key in frame_keys for gear_key in gear_piece_keys]
    # The plan names ShellLeftJ and ShellRightJ. Those stay out of `shapes`, which
    # holds the cut-up bands, so the lookup has to see both.
    static_results = check_pairs({**shapes, **shells}, [(a, b) for _, a, b in static_plan], log=w)
    shell_hits = []
    previous_tag = None
    for (tag, a_name, b_name), result in zip(static_plan, static_results):
        if tag != previous_tag:
            w("--- static vs shell ---" if tag == "static" else "--- static mechanism ---")
            previous_tag = tag
        vol = result.volume
        show_a = piece_label.get(a_name, a_name)
        show_b = piece_label.get(b_name, b_name)
        if abs(vol) > 0.05:
            w(f"HIT {tag} {show_a} x {show_b} = {vol:.2f} {result.formatted_bounds()}")
        if tag == "static" and abs(vol) > 0.5 and show_a != "MainGear":
            shell_hits.append((show_a, show_b, vol))

    gear = doc.getObject("MainGear").Shape
    w(f"main pinion vs ring dist {gear.distToShape(ring)[0]:.3f}")

    params.swing = 0
    doc.recompute()
    moving0 = {}
    for name in ("BatteryCase", "WSMotor", "WSGearPrint", "GCoins"):
        obj = doc.getObject(name)
        if obj:
            moving0[name] = obj.Shape.copy()
    frame = shapes.get("PendulumFrame")
    w("--- weight-shift swing vs shell ---")
    swing_shapes = dict(shells)
    if frame is not None:
        swing_shapes["frame"] = frame
    swing_plan = []
    for angle in (-90, -45, 0, 45, 90):
        for name, base in moving0.items():
            key = f"{name}@{angle}"
            swing_shapes[key] = bg.ry(base, angle)
            for shell_name in shells:
                swing_plan.append((angle, name, shell_name, key))
            if frame is not None and name != "WSGearPrint":
                swing_plan.append((angle, name, "frame", key))
    swing_results = check_pairs(swing_shapes, [(key, target) for _, _, target, key in swing_plan], log=w)
    for angle in (-90, -45, 0, 45, 90):
        hits = []
        for (sample, name, target, _), result in zip(swing_plan, swing_results):
            if sample == angle and abs(result.volume) > 0.5:
                bounds = "" if target == "frame" else result.formatted_bounds()
                hits.append(f"{name}x{target}={result.volume:.1f}{bounds}")
        w(f"  swing {angle:4.0f}: {' '.join(hits) if hits else 'clear'}")

    for (tag, a_name, b_name), result in zip(static_plan, static_results):
        if tag != "self" and tag != "static":
            continue
        vol = result.volume
        show_a = piece_label.get(a_name, a_name)
        show_b = piece_label.get(b_name, b_name)
        if vol <= 0.05:
            continue
        limit = FIT_VOLUME.get(frozenset((show_a, show_b)))
        if limit is None or vol > limit:
            failures.append(f"overlap {show_a} x {show_b} = {vol:.2f} mm3 {result.formatted_bounds()}")
    for pair, gap_limit in MESH_GAP.items():
        a_name, b_name = tuple(pair)
        a = doc.getObject(a_name)
        b = doc.getObject(b_name)
        if a is None or b is None:
            continue
        gap = a.Shape.distToShape(b.Shape)[0]
        if gap > gap_limit:
            failures.append(f"mesh {a_name} x {b_name} gap {gap:.3f} mm")

    frame = shapes.get("PendulumFrame")
    shells_l = [shells["ShellLeftJ"], shells["ShellRightJ"]]

    gear = shapes.get("GArmPlateR")
    if gear is not None and frame is not None:
        blocked = slide_blocked(gear, App.Vector(0, 1, 0), 12.0, 6, [("PendulumFrame", frame)],
                                axis="y", axis_radius=float(params.ws_key_radius) + 1.6)
        if blocked:
            failures.append("sun gear cannot slide off the stub: " + "; ".join(blocked))
    for side, sign in (("R", 1), ("L", -1)):
        arm = shapes.get(f"GArm{side}")
        ext = shapes.get(f"GSideExt{side}")
        if arm is None:
            continue
        mates = []
        if ext is not None:
            mates.append((f"GSideExt{side}", ext))
        blocked = slide_blocked(arm, App.Vector(sign, 0, 0), 20.0, 5, mates + [(n, shells[n]) for n in shells],
                                axis="x", axis_radius=12.0)
        # The shell is not the spigot. A shell hit on the way off is a trap; the extension is the fit.
        shell_hits = [item for item in blocked if item.startswith("Shell")]
        if shell_hits:
            failures.append(f"arm {side} cannot come off the spigot: " + "; ".join(shell_hits))
    for side in ("R", "L"):
        motor = shapes.get(f"SideMotor{side}")
        if motor is None or frame is None:
            continue
        blocked = slide_blocked(motor, App.Vector(0, 0, 1), 70.0, 7, [("PendulumFrame", frame)])
        if blocked:
            failures.append(f"side motor {side} cannot come out through the hatch: " + "; ".join(blocked))
    for name in ("GArmPlateR", "MainGear", "CapR", "CapL", "GPoleAdapterR", "GPoleAdapterL",
                 "BatteryCase", "WSGearPrint", "GArmLidL", "GArmLidR"):
        part = shapes.get(name)
        if part is None:
            continue
        for solid_name, solid in (("PendulumFrame", frame), ("ShellLeftJ", shells_l[0]), ("ShellRightJ", shells_l[1])):
            if solid is None or solid_name == name:
                continue
            if buried(part, solid):
                failures.append(f"{name} is trapped inside {solid_name}")

    if failures:
        w("--- assembly rejected ---")
        for item in failures:
            w(f"FAIL {item}")
    else:
        w("assembly: no disallowed overlaps, shell matches, parts can come out")

    w(f"done {time.time() - t0:.0f} s")
    doc.save()
    log.close()
    inject_gui(DST, gui)
    try:
        show_printed_only(DST)
    except Exception as ex:
        print(f"visibility update failed: {ex}", flush=True)
    out = os.environ.get("REMOTE_OUTPUT_DIR")
    if out:
        os.makedirs(out, exist_ok=True)
        shutil.copy(DST, os.path.join(out, "Ball_v7.FCStd"))
        shutil.copy(LOG_PATH, os.path.join(out, "_out_v7_shell.txt"))
        print(f"copied results to {out}", flush=True)
    print(f"saved {DST}", flush=True)
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
