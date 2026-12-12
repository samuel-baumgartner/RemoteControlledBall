"""Refit Ball_v8 onto the shell printed from Ball_ringgear_v2.

Does not copy Ball_v7. Restores the printed shell parameters, retargets generator
features to ballgen8, and moves the v8 mechanism so the 20T pinion meshes that
internal ring. The 105T side-stepper ring is left alone.
"""
import math
import os
import re
import shutil
import time
import zipfile

import FreeCAD as App
import Part
import InvoluteGearFeature  # noqa: F401  document gear profiles
import ballgen8 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
DST = ROOT + "Ball_v8.FCStd"
V2 = ROOT + "Ball_ringgear_v2.FCStd"
LOG_PATH = ROOT + "_out_v8_shell.txt"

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
GEN_PROXY = '<Python value="bnVsbA==" encoded="yes" module="ballgen8" class="Gen"/>'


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
    """v8's generator proxies were saved without a module attribute. Point them at ballgen8.
    Leave InvoluteGearFeature alone."""
    tmp = path + ".mod_tmp"
    count = 0
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "Document.xml":
                text = data.decode("utf-8")
                text = text.replace('module="ballgen6"', 'module="ballgen8"')
                old = '<Python value="bnVsbA==" encoded="yes" json="yes"/>'
                count = text.count(old) + text.count('module="ballgen8"')
                text = text.replace(old, GEN_PROXY)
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
    if bb is None or isinstance(bb, Exception):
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
    pts = [v.Point for v in a.Vertexes]
    if not pts:
        return 0.0, 0
    step = max(1, len(pts) // samples)
    worst = 0.0
    used = 0
    for p in pts[::step]:
        used += 1
        worst = max(worst, b.distToShape(Part.Vertex(p))[0])
    return worst, used


def clear_set(params, name, value):
    try:
        params.setExpression(name, None)
    except Exception:
        pass
    setattr(params, name, value)


def bind(obj):
    obj.Proxy = bg.Gen.__new__(bg.Gen)
    obj.touch()


def main():
    with zipfile.ZipFile(DST) as baseline:
        if b'ballgen8_functional' in baseline.read("Document.xml"):
            raise RuntimeError("This legacy shell migration would replace the functional V8 proxies and motion. Use the functional builder with its original backup instead.")
    t0 = time.time()
    log = open(LOG_PATH, "w")
    w = lambda text: log_line(log, text)

    gui = gui_blob(DST)
    nmod = retarget_modules(DST)
    w(f"retargeted generator proxies to ballgen8 ({nmod} tags); InvoluteGearFeature left in place")

    doc = App.openDocument(DST)
    params = doc.getObject("Params")
    bound = 0
    for obj in list(doc.Objects):
        if hasattr(obj, "Kind") and obj.Kind:
            bind(obj)
            bound += 1
    w(f"bound {bound} features to {bg.Gen.__module__}.Gen")

    for name, value in SHELL_PARAMS.items():
        clear_set(params, name, value)
    # 20T pinion. The ring is internal (ExternalGear false), so the existing expression
    # main_motor_radius = module*(ring_teeth - pinion_teeth)/2 places it at 40 mm.
    # module*(60+20)/2 = 80 mm is the external sum and would miss this ring.
    clear_set(params, "pinion_teeth", 20)
    # The side-stepper body is a 42 mm square. On the 36 mm centre distance a corner
    # is at least 61 mm from the axle, and the printed ring's tooth tips are at 58 mm,
    # so the body stops 0.5 mm before the ring. The 105T teeth start 0.5 mm after the
    # main pinion disc, so the two gears do not share x. Tooth count, module and
    # centre distance of the 105T pair stay put.
    face = float(params.ring_x) - 0.5
    old_x = float(params.arm_motor_x)
    clear_set(params, "arm_motor_x", face - float(params.motor_length))
    clear_set(params, "arm_gear_gap", float(params.ring_x) + float(params.ring_width) + 0.5 - face)
    # 240 deg on the same 36 mm circle moves the body off the main motor.
    arm_cd = float(params.arm_module) * (int(params.arm_gear_teeth) - int(params.arm_pinion_teeth)) / 2.0
    ang = math.radians(240.0)
    clear_set(params, "arm_axis_y", arm_cd * math.cos(ang))
    clear_set(params, "arm_axis_z", arm_cd * math.sin(ang))
    # Side-winder flare is 10 mm wide in x. Keep the whole post inboard of the ring.
    clear_set(params, "side_winder_x", float(params.ring_x) - 0.4 - (float(params.winder_radius) + float(params.winder_flare)) - 1.0)
    # The connector on the main motor reaches y about -32. Keep the winder posts inboard of that.
    clear_set(params, "main_winder_y0", -27.0)
    clear_set(params, "main_winder_y1", -15.0)
    w(f"shell params restored; pinion {int(params.pinion_teeth)}T; "
      f"arm_motor_x {old_x:.2f} -> {float(params.arm_motor_x):.2f}; "
      f"arm_gear_gap {float(params.arm_gear_gap):.2f}; "
      f"arm axis y {float(params.arm_axis_y):.2f} z {float(params.arm_axis_z):.2f}; "
      f"side_winder_x {float(params.side_winder_x):.2f}; "
      f"arm_internal {int(params.arm_internal)}; arm_gear_teeth {int(params.arm_gear_teeth)}")

    for kind, name, label in (
            ("PoleAdapterR", "GPoleAdapterR", "Pole bearing adapter right (printed, pops into the shell seat)"),
            ("PoleAdapterL", "GPoleAdapterL", "Pole bearing adapter left (printed, pops into the shell seat)")):
        obj = doc.getObject(name)
        if obj is None:
            obj = bg.make(doc, name, kind, params, label)
            w(f"added {name}")
        else:
            bind(obj)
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
            bind(obj)
            obj.Kind = kind
            obj.Params = params
            w(f"kept {name}")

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
    geom = bg.arm_gear_geom(bg.P(params))
    w(f"105T arm ring left at {int(params.arm_gear_teeth)}T internal, cd {geom['cd']:.2f} mm, "
      f"pinion {geom['zp']}T, outer r {geom['ro']:.2f}")

    ring = doc.getObject("RingGear").Shape.copy()
    period = 360.0 / int(params.pinion_teeth)
    gear_chain = [doc.getObject(name) for name in (
        "PinionProfile", "PinionProfileBL", "PinionProfileFace", "PinionTeeth", "MainGearBody", "MainGear")]

    def mesh_at(phase):
        params.pinion_phase = phase
        try:
            doc.recompute(gear_chain, True)
        except Exception:
            for obj in gear_chain:
                obj.touch()
            doc.recompute()
        gear = doc.getObject("MainGear").Shape
        dist = gear.distToShape(ring)[0]
        vol = 0.0
        if dist < 0.02:
            try:
                vol = gear.common(ring).Volume
            except Exception:
                vol = 1e9
        return vol, dist

    coarse = []
    for k in range(12):
        phase = k * period / 12.0
        vol, dist = mesh_at(phase)
        coarse.append((0 if vol < 0.05 else 1, dist if vol < 0.05 else vol, phase, vol, dist))
        w(f"  phase {phase:.2f} vol {vol:.3f} dist {dist:.3f}")
    best = min(coarse)
    fine = []
    for k in range(-3, 4):
        phase = best[2] + k * period / 48.0
        vol, dist = mesh_at(phase)
        fine.append((0 if vol < 0.05 else 1, dist if vol < 0.05 else vol, phase, vol, dist))
    best = min(fine)
    params.pinion_phase = best[2]
    doc.recompute()
    w(f"pinion phase {best[2]:.3f} deg, mesh volume {best[3]:.3f} mm3, gap {best[4]:.3f} mm")

    # Moving the side stepper around the 105T ring changes which tooth it sits on.
    arm_period = 360.0 / int(params.arm_pinion_teeth)
    arm_pin = doc.getObject("GArmPinionR")
    arm_gear = doc.getObject("GArmGearR").Shape.copy()

    def arm_at(phase):
        params.arm_pinion_phase = phase
        arm_pin.touch()
        try:
            doc.recompute([arm_pin], True)
        except Exception:
            doc.recompute()
        pin = arm_pin.Shape
        dist = pin.distToShape(arm_gear)[0]
        vol = 0.0
        if dist < 0.02:
            try:
                vol = pin.common(arm_gear).Volume
            except Exception:
                vol = 1e9
        return vol, dist

    arm_coarse = []
    for k in range(12):
        phase = k * arm_period / 12.0
        vol, dist = arm_at(phase)
        arm_coarse.append((0 if vol < 0.05 else 1, dist if vol < 0.05 else vol, phase, vol, dist))
        w(f"  arm phase {phase:.2f} vol {vol:.3f} dist {dist:.3f}")
    arm_best = min(arm_coarse)
    params.arm_pinion_phase = arm_best[2]
    arm_pin.touch()
    doc.recompute()
    w(f"arm pinion phase {arm_best[2]:.3f} deg, mesh volume {arm_best[3]:.3f} mm3, gap {arm_best[4]:.3f} mm")

    xi = float(params.pole_bearing_x) + float(params.pole_bearing_width) - float(params.bearing_width)
    xo = float(params.pole_bearing_x) + float(params.pole_bearing_width)
    w(f"bearing stack: seat x {float(params.pole_bearing_x):.2f}..{xo:.2f} od {float(params.pole_bearing_od):.1f}, "
      f"608 x {xi:.2f}..{xo:.2f} od {float(params.bearing_od):.1f}")
    for name in ("GPoleAdapterR", "PoleBearingR", "GSideExtR", "CapR", "GArmR", "SideMotorR"):
        shape = doc.getObject(name).Shape
        box = shape.BoundBox
        w(f"  {name}: x {box.XMin:.2f}..{box.XMax:.2f} vol {shape.Volume:.0f} valid {shape.isValid()}")

    w(f"comparing shells to v2 ({time.time() - t0:.0f} s)")
    failures = []

    def fail(msg):
        failures.append(msg)
        w("FAIL " + msg)

    other = App.openDocument(V2)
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
        w(f"  {name}: vol v8 {new.Volume:.2f} v2 {old.Volume:.2f} dV {dvol:.3f} "
          f"sym {sym if sym is not None else 0:.3f} bbox d {dbox:.4f} "
          f"max dev {max(dev_ab, dev_ba):.4f} mm ({n_ab}+{n_ba} samples)")
        if abs(dvol) > 1.0 or dbox > 0.05 or max(dev_ab, dev_ba) > 0.05:
            fail(f"{name} does not match the printed shell")
    App.closeDocument(other.Name)

    shells = {name: doc.getObject(name).Shape for name in ("ShellLeftJ", "ShellRightJ")}
    names = [name for name in (
        "PendulumFrame", "MainMotor", "MainGear", "SideMotorR", "SideMotorL",
        "CapR", "CapL", "GSideExtR", "GSideExtL", "GArmR", "GArmL",
        "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL", "GAxleClampR", "GAxleClampL",
        "GArmLidR", "GArmLidL", "Battery", "BatteryCase", "WSMotor", "WSGearPrint",
        "GPoleAdapterR", "GPoleAdapterL", "PoleBearingR", "PoleBearingL",
        "GXT60", "GBallast", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GCoins", "GStriker",
        "GArmPlateR", "GCableRibs") if doc.getObject(name)]
    shapes = {name: doc.getObject(name).Shape for name in names}

    # A real fit may touch. A solid overlap is a collision.
    # Tooth meshes are seated with backlash, so they must not share volume.
    FIT = {
        ("GSideExtR", "GArmR"): 2.0,
        ("GSideExtL", "GArmL"): 2.0,
        ("GSideExtR", "GAxleClampR"): 8.0,  # thick C pressed onto the neck flats
        ("GSideExtL", "GAxleClampL"): 8.0,
        ("WSMotor", "WSGearPrint"): 8.0,  # pinion bore pressed on the motor shaft
    }

    def pair_vol(a, b):
        sa = shapes.get(a) or shells.get(a)
        sb = shapes.get(b) or shells.get(b)
        if sa is None or sb is None:
            return None
        return overlap(sa, sb)[0]

    w("--- intersection check ---")
    for name, shape in shapes.items():
        for shell_name in shells:
            vol, box = overlap(shape, shells[shell_name])
            if vol and abs(vol) > 0.05:
                fail(f"{name} x {shell_name} = {vol:.2f} {fmt_bb(box)}")
    for a_name, b_name in (
            ("MainMotor", "SideMotorR"), ("MainMotor", "SideMotorL"), ("MainMotor", "PendulumFrame"),
            ("MainGear", "GArmGearR"), ("MainGear", "GArmGearL"), ("MainGear", "RingGear"),
            ("SideMotorR", "PendulumFrame"), ("SideMotorL", "PendulumFrame"),
            ("GArmGearR", "BatteryCase"), ("GArmGearR", "GCoins"), ("GArmGearR", "GCableRibs"),
            ("GArmGearL", "BatteryCase"), ("GArmGearL", "GCoins"),
            ("PoleBearingR", "GPoleAdapterR"), ("PoleBearingL", "GPoleAdapterL"),
            ("GSideExtR", "PoleBearingR"), ("GSideExtR", "GArmR"),
            ("GSideExtL", "PoleBearingL"), ("GSideExtL", "GArmL"),
            ("CapR", "ShellRightJ"), ("CapL", "ShellLeftJ"),
            ("GArmLidR", "MainMotor"), ("GArmLidR", "MainGear"),
            ("BatteryCase", "PendulumFrame"), ("GCoins", "PendulumFrame"),
            ("WSMotor", "PendulumFrame"), ("WSMotor", "WSGearPrint"),
            ("GCableRibs", "MainMotor"), ("GArmPinionR", "GArmGearR")):
        vol = pair_vol(a_name, b_name)
        if vol is None:
            continue
        limit = FIT.get((a_name, b_name), FIT.get((b_name, a_name), 0.05))
        if vol and abs(vol) > limit:
            fail(f"{a_name} x {b_name} = {vol:.2f}")
        elif vol and abs(vol) > 0.05:
            w(f"  fit {a_name} x {b_name} = {vol:.2f}")

    gear = doc.getObject("MainGear").Shape
    gap = gear.distToShape(ring)[0]
    w(f"main pinion vs ring dist {gap:.3f}")
    if gap > 0.4:
        fail(f"main pinion is {gap:.2f} mm off the ring")

    params.swing = 0
    doc.recompute()
    moving0 = {}
    for name in ("BatteryCase", "WSMotor", "WSGearPrint", "GCoins"):
        obj = doc.getObject(name)
        if obj:
            moving0[name] = obj.Shape.copy()
    frame = shapes.get("PendulumFrame")
    w("--- weight-shift swing ---")
    for angle in (-90, -45, 0, 45, 90):
        for name, base in moving0.items():
            moved = bg.ry(base, angle)
            for shell_name, shell in shells.items():
                vol, box = overlap(moved, shell)
                if vol and abs(vol) > 0.05 and name in ("BatteryCase", "GCoins", "WSMotor"):
                    fail(f"swing {angle:.0f} {name} x {shell_name} = {vol:.2f} {fmt_bb(box)}")
            if frame is not None and name in ("BatteryCase", "GCoins"):
                vol, box = overlap(moved, frame)
                if vol and abs(vol) > 0.05:
                    fail(f"swing {angle:.0f} {name} x frame = {vol:.2f} {fmt_bb(box)}")
        w(f"  swing {angle:4.0f} checked")

    w("--- insertion paths ---")

    def slide(part_name, direction, distance, obstacles, steps=6):
        part = doc.getObject(part_name)
        if part is None:
            fail(f"missing {part_name}")
            return
        shape = part.Shape
        step = distance / float(steps)
        for i in range(1, steps + 1):
            moved = shape.copy()
            moved.translate(direction * (step * i))
            for obs_name, obs in obstacles:
                if obs is None:
                    continue
                vol, box = overlap(moved, obs)
                if vol and abs(vol) > 0.5:
                    fail(f"{part_name} blocked by {obs_name} {i * step:.0f} mm along its insertion path "
                         f"({vol:.1f} mm3) {fmt_bb(box)}")
                    return

    frame = shapes.get("PendulumFrame")
    # The latch tongues flex out of the slot as the motor slides in, then snap onto its
    # trailing face. The rigid walls of the holder are what the path has to clear.
    hooks = bg.rx(bg.main_latch_hooks(bg.P(params)), float(params.main_tilt))
    frame_open = frame.cut(hooks) if frame is not None else None
    motor = doc.getObject("MainMotor")
    if motor is not None:
        outward = motor.Placement.Rotation.multVec(App.Vector(0, -1, 0))
        slide("MainMotor", outward, 45.0, [("PendulumFrame", frame_open)])
    # Side steppers drop through the frame hatch before the shell is closed.
    slide("SideMotorR", App.Vector(0, 0, 1), 35.0, [("PendulumFrame", frame)])
    slide("SideMotorL", App.Vector(0, 0, 1), 35.0, [("PendulumFrame", frame)])
    slide("GPoleAdapterR", App.Vector(-1, 0, 0), 12.0, [("ShellRightJ", shells.get("ShellRightJ"))])
    slide("GPoleAdapterL", App.Vector(1, 0, 0), 12.0, [("ShellLeftJ", shells.get("ShellLeftJ"))])
    # Caps clip onto the holder before the shell halves close. The pole hole is
    # smaller than the cap, so the cap does not pass the closed shell.
    slide("CapR", App.Vector(1, 0, 0), 18.0, [("PendulumFrame", frame)])
    slide("CapL", App.Vector(-1, 0, 0), 18.0, [("PendulumFrame", frame)])
    slide("GArmR", App.Vector(1, 0, 0), 12.0, [("ShellRightJ", shells.get("ShellRightJ"))])
    slide("GArmL", App.Vector(-1, 0, 0), 12.0, [("ShellLeftJ", shells.get("ShellLeftJ"))])

    w("--- trapped parts ---")
    solids = [(n, s) for n, s in list(shapes.items()) + list(shells.items())
              if s is not None and not s.isNull() and s.Volume > 50]
    for i, (a_name, a_shape) in enumerate(solids):
        for b_name, b_shape in solids[i + 1:]:
            vol, _box = overlap(a_shape, b_shape)
            if not vol or vol < 0:
                continue
            if a_shape.Volume < b_shape.Volume:
                small_name, small_vol, big_name = a_name, a_shape.Volume, b_name
            else:
                small_name, small_vol, big_name = b_name, b_shape.Volume, a_name
            if vol > 0.9 * small_vol:
                fail(f"{small_name} is trapped inside {big_name}")

    if int(params.arm_internal) != 1 or int(params.arm_gear_teeth) != 105 or int(params.arm_pinion_teeth) != 15:
        fail("105T arm mesh was changed")
    if abs(float(params.main_motor_radius) - 40.0) > 0.05:
        fail(f"main centre distance {float(params.main_motor_radius):.2f} is not 40 mm")
    if bad:
        fail("invalid objects " + " ".join(bad))

    if failures:
        w(f"FAILED {len(failures)} checks")
        log.close()
        raise SystemExit(1)
    w(f"checks passed {time.time() - t0:.0f} s")
    doc.save()
    log.close()
    inject_gui(DST, gui)
    try:
        show_printed_only(DST)
    except Exception as ex:
        print(f"visibility update failed: {ex}", flush=True)
    # FreeCAD's console save drops the module attribute. Put ballgen8 back on the
    # generator proxies after the file is fully written. Involute gears stay as they are.
    nmod = retarget_modules(DST)
    with zipfile.ZipFile(DST) as zf:
        xml = zf.read("Document.xml").decode("utf-8", errors="replace")
    print(f"final retarget {nmod}; ballgen8 {xml.count('module=\"ballgen8\"')} "
          f"ballgen6 {xml.count('module=\"ballgen6\"')} "
          f"involute {xml.count('module=\"InvoluteGearFeature\"')}", flush=True)
    kept = os.environ.get("REMOTE_OUTPUT_DIR", "/home/ubuntu/remote-work-results")
    os.makedirs(kept, exist_ok=True)
    shutil.copy(DST, os.path.join(kept, "Ball_v8.FCStd"))
    shutil.copy(DST, "/home/ubuntu/remote-work-results/Ball_v8_shell.FCStd")
    print("v8 shell refit saved", flush=True)


main()
