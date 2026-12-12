"""Chamfer the side-motor bodies to the real NEMA17 corners, then check the parts can be assembled.

The document models each side stepper as a sharp 42.3 mm box. A NEMA17 has 4.5 mm chamfers on the
long edges. Those corners are what meet the right shell.
"""
import os
import struct
import zipfile

import FreeCAD as App
import Part

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
DST = ROOT + "Ball_v8.FCStd"
V = App.Vector

PRINTED = {
    "PendulumFrame", "BatteryCase", "GArmPlateR", "WSGearPrint", "MainGear",
    "GSideExtR", "GSideExtL", "GArmR", "GArmL", "CapR", "CapL",
    "ShellRightJ", "ShellLeftJ", "GStriker",
    "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL",
    "GArmLidR", "GArmLidL",
}
HARDWARE = {
    "SideMotorR", "SideMotorL", "MainMotor", "WSMotor",
    "GBoard_cnc", "GBoard_steck", "GBoard_stepdown",
    "Battery", "PoleBearingR", "PoleBearingL",
    "GSwitchA", "GSwitchB", "GXT60", "GCoins",
}
KEEP = PRINTED | HARDWARE | {"Pendulum", "ShellAssembly"}

logf = open(ROOT + "_out_v8_asm.txt", "w")


def log(s):
    print(s, flush=True)
    logf.write(s + "\n")
    logf.flush()


def vol(a, b):
    try:
        return a.common(b).Volume
    except Exception as e:
        return f"err {e}"


def dist(a, b):
    try:
        return a.distToShape(b)[0]
    except Exception as e:
        return f"err {e}"


def moved(shape, x=0, y=0, z=0):
    s = shape.copy()
    s.translate(V(x, y, z))
    return s


d = App.openDocument(DST)

# Headless saveAs replaces the part colours. Keep each visible part's own material first.
_gui_before = {}
with zipfile.ZipFile(DST) as _z:
    _gui_xml = _z.read("GuiDocument.xml")
    for _n in _z.namelist():
        if _n == "GuiDocument.xml" or _n.startswith("ShapeAppearance"):
            _gui_before[_n] = _z.read(_n)


def chamfer_long_edges(body_name, fuse_name):
    body = d.getObject(body_name)
    ch = d.addObject("Part::Chamfer", body_name + "Chamfer")
    ch.Base = body
    edges = []
    for i, e in enumerate(body.Shape.Edges):
        p0, p1 = e.Vertexes[0].Point, e.Vertexes[1].Point
        if abs(p1.x - p0.x) > 1.0 and abs(p1.y - p0.y) < 1e-4 and abs(p1.z - p0.z) < 1e-4:
            edges.append((i + 1, 4.5, 4.5))
    ch.Edges = edges
    fuse = d.getObject(fuse_name)
    fuse.Shapes = [ch if s.Name == body_name else s for s in fuse.Shapes]
    log(f"{body_name}: chamfer {len(edges)} long edges")
    return ch


chamfer_long_edges("SideMotorRBody", "SideMotorR")
chamfer_long_edges("SideMotorLBody", "SideMotorL")
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log(f"invalid {bad}")

motor_r = d.getObject("SideMotorR").Shape
motor_l = d.getObject("SideMotorL").Shape
shell_r = d.getObject("ShellRightJ").Shape
shell_l = d.getObject("ShellLeftJ").Shape
frame = d.getObject("PendulumFrame").Shape
log(f"motor R vs shell {vol(motor_r, shell_r)}  dist {dist(motor_r, shell_r)}")
log(f"motor L vs shell {vol(motor_l, shell_l)}  dist {dist(motor_l, shell_l)}")
log(f"motor R vs frame {vol(motor_r, frame)}  motor L vs frame {vol(motor_l, frame)}")

# Everything that is in the ball together. Cutters and keep-outs are not fitted parts.
fitted = [
    "PendulumFrame", "BatteryCase", "GArmPlateR", "WSGearPrint", "MainGear",
    "GSideExtR", "GSideExtL", "GArmR", "GArmL", "CapR", "CapL",
    "ShellRightJ", "ShellLeftJ", "GStriker",
    "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL",
    "GArmLidR", "GArmLidL",
    "SideMotorR", "SideMotorL", "MainMotor", "WSMotor",
    "GBoard_cnc", "GBoard_steck", "GBoard_stepdown",
    "Battery", "PoleBearingR", "PoleBearingL",
    "GSwitchA", "GSwitchB", "GXT60", "GCoins", "RingGear",
]
shapes = {}
for n in fitted:
    o = d.getObject(n)
    shapes[n] = o.Shape if o else None
    if o is None:
        log(f"missing {n}")

# Mated pairs that are meant to touch, and the shell halves that meet at the joint.
allow = {
    ("ShellRightJ", "ShellLeftJ"),
    ("GArmPinionR", "GArmGearR"), ("GArmPinionL", "GArmGearL"),
    ("MainGear", "RingGear"),
    ("GArmLidR", "PendulumFrame"), ("GArmLidL", "PendulumFrame"),
    ("CapR", "PendulumFrame"), ("CapL", "PendulumFrame"),
    ("GSideExtR", "GArmGearR"), ("GSideExtL", "GArmGearL"),
    ("GSideExtR", "GArmR"), ("GSideExtL", "GArmL"),
    ("PoleBearingR", "PendulumFrame"), ("PoleBearingL", "PendulumFrame"),
    ("GArmR", "GSideExtR"), ("GArmL", "GSideExtL"),
}
log("-- collisions --")
hit = False
for i, a in enumerate(fitted):
    if shapes[a] is None:
        continue
    for b in fitted[i + 1:]:
        if shapes[b] is None:
            continue
        if (a, b) in allow or (b, a) in allow:
            continue
        if not shapes[a].BoundBox.intersect(shapes[b].BoundBox):
            continue
        v = vol(shapes[a], shapes[b])
        if isinstance(v, float) and v > 0.05:
            c = shapes[a].common(shapes[b])
            bb = c.BoundBox
            log(f"  {a} x {b} = {v:.2f}  "
                f"x {bb.XMin:.1f}..{bb.XMax:.1f} y {bb.YMin:.1f}..{bb.YMax:.1f} z {bb.ZMin:.1f}..{bb.ZMax:.1f}")
            hit = True
if not hit:
    log("  none")

log("-- gaps that have to stay open --")
for a, b, lo in (
    ("SideMotorR", "ShellRightJ", 0.3),
    ("SideMotorL", "ShellLeftJ", 0.3),
    ("GArmGearR", "ShellRightJ", 0.4),
    ("GArmGearL", "ShellLeftJ", 0.4),
    ("GArmGearR", "PendulumFrame", 0.2),
    ("GArmGearL", "PendulumFrame", 0.2),
    ("GArmGearR", "CapR", 0.15),
    ("GArmGearL", "CapL", 0.15),
    ("GArmPinionR", "PendulumFrame", 0.2),
    ("GArmPinionL", "PendulumFrame", 0.2),
    ("SideMotorR", "PendulumFrame", 0.2),
    ("SideMotorL", "PendulumFrame", 0.2),
    ("GArmLidR", "SideMotorR", 0.2),
    ("GArmLidL", "SideMotorL", 0.2),
):
    g = dist(shapes[a], shapes[b])
    flag = ""
    if isinstance(g, float) and g < lo:
        flag = "  TIGHT"
    log(f"  {a} to {b}: {g}{flag}")


def path(name, shape, blocker, steps):
    """Volume of shape translated along steps against one fitted part."""
    worst = 0
    where = None
    for dx, dy, dz in steps:
        v = vol(moved(shape, dx, dy, dz), blocker)
        if isinstance(v, float) and v > worst:
            worst = v
            where = (dx, dy, dz, v)
    log(f"  {name} worst {worst:.2f} at {where}")


log("-- motor drop, shell off, pinion already on the shaft --")
pin_r = shapes["GArmPinionR"]
pin_l = shapes["GArmPinionL"]
gear_r = shapes["GArmGearR"]
gear_l = shapes["GArmGearL"]
drops = [(0, 0, z) for z in (8, 16, 28, 40)]
path("motor R up vs frame", motor_r, frame, drops)
path("pinion R up vs frame", pin_r, frame, drops)
path("pinion R up vs gear", pin_r, gear_r, drops)
path("motor L up vs frame", motor_l, frame, [(0, 0, z) for z in (8, 16, 28, 40)])
path("pinion L up vs gear", pin_l, gear_l, [(0, 0, z) for z in (8, 16, 28, 40)])

log("-- pinion slid in from inboard, then the motor follows --")
path("pinion R -x vs frame", pin_r, frame, [(-dx, 0, 0) for dx in (2, 4, 8)])
path("pinion R -x vs gear", pin_r, gear_r, [(-dx, 0, 0) for dx in (2, 4, 8)])
path("motor R -x vs frame", motor_r, frame, [(-dx, 0, 0) for dx in (2, 4, 8)])

log("-- gear on from outboard, cap off --")
path("gear R +x vs frame", gear_r, frame, [(dx, 0, 0) for dx in (3, 8, 16)])
path("gear L -x vs frame", gear_l, frame, [(-dx, 0, 0) for dx in (3, 8, 16)])

log("-- cap on from outboard, over the shaft --")
path("cap R +x vs gear", shapes["CapR"], gear_r, [(dx, 0, 0) for dx in (3, 8, 16)])
path("cap L -x vs gear", shapes["CapL"], gear_l, [(-dx, 0, 0) for dx in (3, 8, 16)])

d.saveAs(DST)
log("saved")
logf.close()


def single_appearance(data):
    """One material, the part's own diffuse colour, so a rebuilt shape still shows it."""
    rec = data[4:28]
    if len(rec) != 24:
        return data
    return struct.pack("<I", 1) + rec + b"\x00" * 12


def recolor(path):
    """Put back the colours from before the headless save, one material per part.

    A per-face list belongs to the old face count. One material paints the whole rebuilt shape
    in that part's colour. New objects, the chamfers, stay hidden.
    """
    import re
    with zipfile.ZipFile(path) as zin:
        gui = zin.read("GuiDocument.xml").decode("utf-8")
        doc = zin.read("Document.xml").decode("utf-8")
        files = {n: zin.read(n) for n in zin.namelist()}
    # The saved GUI has default colours. The snapshot still maps each part to its material.
    old = _gui_before["GuiDocument.xml"].decode("utf-8")
    old_of = {}
    for m in re.finditer(r'<ViewProvider name="([^"]+)"[\s\S]*?</ViewProvider>', old):
        sm = re.search(r'<MaterialList file="([^"]+)"', m.group(0))
        if sm:
            old_of[m.group(1)] = sm.group(1)
    changed = 0
    for m in re.finditer(r'(<ViewProvider name="([^"]+)"[\s\S]*?</ViewProvider>)', gui):
        name = m.group(2)
        src = old_of.get(name)
        raw = _gui_before.get(src) if src else None
        sm = re.search(r'<MaterialList file="([^"]+)"', m.group(1))
        if not raw or not sm or name not in KEEP:
            continue
        files[sm.group(1)] = single_appearance(raw)
        changed += 1
    # Hide anything that is not a fitted part, including the new chamfers.
    template = re.search(r'(<ViewProvider name="GStriker".*?</ViewProvider>)', gui, re.S)
    if template:
        template = template.group(1)
        have = set(re.findall(r'<ViewProvider name="([^"]+)"', gui))
        names = re.findall(r'<Object type="[^"]+" name="([^"]+)"', doc)

        def vis(block, nm):
            want = "true" if nm in KEEP else "false"
            return re.sub(r'(<Property name="Visibility"[\s\S]*?<Bool value=")(true|false)(")',
                          rf'\g<1>{want}\3', block, count=1)

        gui = re.sub(r'<ViewProvider name="([^"]+)"[\s\S]*?</ViewProvider>',
                     lambda mm: vis(mm.group(0), mm.group(1)), gui)
        blocks = []
        for i, nm in enumerate(n for n in names if n not in have):
            block = template.replace('name="GStriker"', f'name="{nm}"', 1)
            block = re.sub(r'treeRank="\d+"', f'treeRank="{900 + i}"', block, count=1)
            blocks.append(vis(block, nm))
        if blocks:
            gui = gui.replace("</ViewProviderData>",
                              "\n        " + "\n        ".join(blocks) + "\n    </ViewProviderData>")
        count = len(re.findall(r'<ViewProvider name="', gui))
        gui = re.sub(r'(<ViewProviderData Count=")\d+(")', rf'\g<1>{count}\2', gui, count=1)
        files["GuiDocument.xml"] = gui.encode("utf-8")
    tmp = path + ".col_tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for n, data in files.items():
            zout.writestr(n, data, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp, path)
    print(f"recolored {changed} materials", flush=True)


recolor(DST)
print("asm done", flush=True)
