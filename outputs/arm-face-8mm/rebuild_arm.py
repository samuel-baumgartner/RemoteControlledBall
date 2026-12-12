"""Rebuild the external arm on the 7:1 shoulder.

The shoulder is the existing 105:15 internal ring. Its shaft is the axle at
y=0, z=0. The old paddle is only the hub on that shaft plus a new upper arm
that runs out to an elbow. A short NEMA 17 stays inside the shell. Its shaft
leaves through a round hole, a small pulley drives a belt, and the larger
pulley turns the forearm. CNC shield solids are not edited.
"""
import json
import math
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
ARMFACE = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_armface8.FCStd"
DENS = 0.85e-6
MOTOR_KG = 0.22
Y_M = 22.0
DROP = 48.0
F0 = [0.004287932313769741, -22.400881429099528, -9.368433052247847]
A = [0.0, 17.452387645065482, -13.421791320105669]
OLD_ARM_M = 0.003610235320677436
OLD_ARM_Y = 0.0
OLD_ARM_Z = -11.666043103472523

doc = App.openDocument(PATH)


def world(obj):
    s = obj.Shape.copy()
    s.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * s.Placement
    return s


def set_world(obj, shape):
    s = shape.copy()
    s.Placement = obj.getGlobalPlacement().inverse() * s.Placement
    obj.Shape = s
    obj.purgeTouched()


def com_of(shape):
    solids = shape.Solids if shape.Solids else [shape]
    vol = sum(s.Volume for s in solids)
    if vol < 1e-6:
        return V(), 0.0
    c = sum((s.CenterOfMass * s.Volume for s in solids), V()) * (1.0 / vol)
    return c, vol


def cyl(r, p0, p1):
    axis = p1 - p0
    return Part.makeCylinder(r, axis.Length, p0, axis)


def pulley(r_flange, r_core, x0, width, y, z):
    core = Part.makeCylinder(r_core, width - 2.4, V(x0 + 1.2, y, z), V(1, 0, 0))
    f1 = Part.makeCylinder(r_flange, 1.2, V(x0, y, z), V(1, 0, 0))
    f2 = Part.makeCylinder(r_flange, 1.2, V(x0 + width - 1.2, y, z), V(1, 0, 0))
    return core.fuse(f1).fuse(f2)


def external_tangents(c1, r1, c2, r2):
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    dist = math.hypot(dx, dy)
    vx, vy = dx / dist, dy / dist
    c = max(-1.0, min(1.0, (r1 - r2) / dist))
    h = math.sqrt(max(0.0, 1.0 - c * c))
    out = []
    for sgn in (1.0, -1.0):
        nx = vx * c - sgn * h * vy
        ny = vy * c + sgn * h * vx
        p1 = (c1[0] + r1 * nx, c1[1] + r1 * ny)
        p2 = (c2[0] + r2 * nx, c2[1] + r2 * ny)
        out.append((p1, p2))
    return out


def belt_spans(c1, r1, c2, r2, x0, x1, thick=1.3):
    spans = []
    for p1, p2 in external_tangents(c1, r1, c2, r2):
        y1, z1 = p1
        y2, z2 = p2
        length = math.hypot(y2 - y1, z2 - z1)
        box = Part.makeBox(x1 - x0, length, thick, V(x0, -length / 2.0, -thick / 2.0))
        box.rotate(V(0, 0, 0), V(1, 0, 0), math.degrees(math.atan2(z2 - z1, y2 - y1)))
        box.translate(V(0, (y1 + y2) / 2.0, (z1 + z2) / 2.0))
        spans.append(box)
    return Part.makeCompound(spans)


def separated(a, b):
    ba, bb = a.BoundBox, b.BoundBox
    return (ba.XMax < bb.XMin - 0.01 or ba.XMin > bb.XMax + 0.01
            or ba.YMax < bb.YMin - 0.01 or ba.YMin > bb.YMax + 0.01
            or ba.ZMax < bb.ZMin - 0.01 or ba.ZMin > bb.ZMax + 0.01)


def build(z_m):
    z_e = z_m - DROP
    # Motor, 34 mm long, 42 mm face. Outboard face stays inboard of the ring (x=66).
    motor = Part.makeBox(34, 42, 42, V(24, Y_M - 21, z_m - 21))
    boss = Part.makeCylinder(5, 2.5, V(56.5, Y_M, z_m), V(1, 0, 0))
    motor = motor.fuse(boss)
    shaft = Part.makeCylinder(2.5, 58, V(56, Y_M, z_m), V(1, 0, 0))
    x_p = 108.5
    w_p = 6.0
    small = pulley(7.2, 5.5, x_p, w_p, Y_M, z_m)
    large = pulley(17.0, 14.0, x_p, w_p, Y_M, z_e)
    belt = belt_spans((Y_M, z_m), 5.5, (Y_M, z_e), 14.0, x_p + 1.5, x_p + w_p - 1.5)
    pin = Part.makeCylinder(2.8, 16, V(100, Y_M, z_e), V(1, 0, 0))
    forearm = Part.makeBox(5.2, 14, 62, V(x_p + 0.4, Y_M - 7, z_e - 58))
    foot = Part.makeBox(8, 18, 7, V(x_p - 0.6, Y_M - 4, z_e - 64))
    # Upper arm: bar from the 7:1 hub to the elbow, plus the elbow boss.
    hub_pt = V(103, 0, -6)
    elbow_pt = V(103, Y_M, z_e)
    link = cyl(5.0, hub_pt, elbow_pt)
    boss_e = Part.makeCylinder(8.0, 8.0, V(100, Y_M, z_e), V(1, 0, 0))
    hole = Part.makeCylinder(3.5, 12, V(98, Y_M, z_e), V(1, 0, 0))
    stop = Part.makeBox(6, 5, 6, V(101, Y_M + 6, z_e - 3))
    named = [
        ("motor", motor, (230, 110, 15)),
        ("shaft", shaft, (176, 184, 192)),
        ("motor_pulley", small, (35, 35, 38)),
        ("elbow_pulley", large, (210, 40, 40)),
        ("belt", belt, (20, 20, 22)),
        ("pin", pin, (176, 184, 192)),
        ("forearm", forearm.fuse(foot), (230, 170, 30)),
    ]
    return named, link.fuse(boss_e).fuse(stop).cut(hole), z_e


def plastic_moment(named, arm_shape):
    ey = ez = em = 0.0
    for name, shape, _rgb in named:
        if name == "motor":
            continue
        c, vol = com_of(shape)
        m = vol * DENS
        em += m
        ey += m * c.y
        ez += m * c.z
    c, vol = com_of(arm_shape)
    m = vol * DENS
    return em, ey, ez, m, c


def score(ey, ez, arm_m, arm_c):
    add_y = 2 * MOTOR_KG * Y_M + 2 * ey + 2 * (arm_m * arm_c.y - OLD_ARM_M * OLD_ARM_Y)
    add_z = 2 * MOTOR_KG * 0 + 2 * ez + 2 * (arm_m * arm_c.z - OLD_ARM_M * OLD_ARM_Z)
    # motor z is added by the caller via ez's companion; handle motor z outside
    return add_y, add_z


def lean_of(add_y, add_z):
    ff = [F0[0], F0[1] + add_y, F0[2] + add_z]
    s = math.hypot(ff[1] + A[1], ff[2] + A[2])

    def lean(deg):
        t = math.radians(deg)
        x = ff[0] + A[0] * math.cos(t) - A[2] * math.sin(t)
        zz = ff[2] + A[0] * math.sin(t) + A[2] * math.cos(t)
        return math.degrees(math.atan2(x, math.hypot(ff[1] + A[1], zz)))

    vals = [lean(-90 + i * 0.5) for i in range(361)]
    return s, min(vals), max(vals)


# CNC shields must stay the split of the original board.
src = App.openDocument(ARMFACE)
board = world(src.getObject("GBoard_cnc"))
original = sorted(board.Solids, key=lambda s: (s.CenterOfMass.y, s.CenterOfMass.x))
print("ORIGINAL BOARD SOLIDS", flush=True)
for i, s in enumerate(original):
    b = s.BoundBox
    print(f"  {i} vol {s.Volume:.1f} X {b.XLength:.2f} Y {b.YLength:.2f} Z {b.ZLength:.2f} "
          f"at {b.XMin:.1f}..{b.XMax:.1f} {b.YMin:.1f}..{b.YMax:.1f} {b.ZMin:.1f}..{b.ZMax:.1f}", flush=True)
App.closeDocument(src.Name)

shields = []
for name in ("GCncShield1", "GCncShield2"):
    s = world(doc.getObject(name))
    b = s.BoundBox
    shields.append((name, s.Volume, b.XLength, b.YLength, b.ZLength))
    print(f"{name} vol {s.Volume:.1f} {b.XLength:.2f} x {b.YLength:.2f} x {b.ZLength:.2f}", flush=True)

best = None
for step in range(-4, 12):
    z_m = step * 0.5
    named, _link, _ze = build(z_m)
    # Arm shape for the moment is the new link only plus the kept hub.
    # The hub is scored with the full new arm after the cut, so search with the link
    # and add the hub estimate after one real cut. Use link+existing hub approximation:
    # measure link now and add the uncut hub as the part of GArmR with Z>=-12.
    em, ey, ez, _lm, _lc = plastic_moment(named, Part.makeBox(1, 1, 1, V(0, 0, 200)))
    # placeholder replaced below once the real arm exists; this loop only places the motor
    add_y = 2 * MOTOR_KG * Y_M + 2 * ey
    add_z = 2 * MOTOR_KG * z_m + 2 * ez
    # ignore arm delta during the search; it is a few grams
    s, lo, hi = lean_of(add_y, add_z)
    err = abs(s - 23.32) + abs((hi - lo) / 2 - 51.70)
    print(f"z {z_m:5.1f}  S {s:6.2f}  lean {lo:+6.2f} {hi:+6.2f}  err {err:.2f}", flush=True)
    if best is None or err < best[0]:
        best = (err, z_m, s, lo, hi)
z_m = best[1]
print(f"CHOOSE z {z_m:.1f}", flush=True)

named, link, z_e = build(z_m)
arm = world(doc.getObject("GArmR"))
old_arm_vol = arm.Volume
paddle = Part.makeBox(40, 40, 80, V(90, -20, -90))
arm = arm.cut(paddle).fuse(link)
if not arm.isValid():
    raise SystemExit("upper arm invalid")
c_arm, v_arm = com_of(arm)
print(f"arm vol {old_arm_vol:.0f} -> {v_arm:.0f} com {c_arm.x:.1f} {c_arm.y:.1f} {c_arm.z:.1f}", flush=True)

em, ey, ez, _ignore, _ic = plastic_moment(named, Part.makeBox(1, 1, 1, V(0, 0, 200)))
add_y = 2 * MOTOR_KG * Y_M + 2 * ey + 2 * (v_arm * DENS * c_arm.y - OLD_ARM_M * OLD_ARM_Y)
add_z = 2 * MOTOR_KG * z_m + 2 * ez + 2 * (v_arm * DENS * c_arm.z - OLD_ARM_M * OLD_ARM_Z)
s, lo, hi = lean_of(add_y, add_z)
print(f"RESULT S {s:.2f} lean {lo:+.2f} / {hi:+.2f}  (target 23.32, ±51.7)", flush=True)
print(f"elbow plastic {em*1000:.1f} g at y {ey/em:.1f} z {ez/em:.1f}" if em else "no plastic", flush=True)

# Blockers. The arm and the elbow are replaced, so they are not blockers.
block_names = [
    "PendulumFrame", "ShellRightJ", "ShellLeftJ", "SideMotorR", "SideMotorL",
    "MainMotor", "GArmGearR", "GArmGearL", "Battery", "WSMotor", "GCoins",
    "GCncShield1", "GCncShield2", "GBoard_steck", "GBoard_stepdown", "CapR", "CapL",
    "GSideExtR", "GSideExtL", "GArmPinionR", "GArmPinionL",
]
blocks = {n: world(doc.getObject(n)) for n in block_names if doc.getObject(n)}

drive = Part.makeCompound([shape for _n, shape, _c in named])
# What the new parts hit, before the clearance cuts.
watch = {
    "motor": named[0][1],
    "shaft": named[1][1],
    "small": named[2][1],
    "large": named[3][1],
    "belt": named[4][1],
    "forearm": named[6][1],
    "link": link,
}
print("INTERSECTIONS before cuts", flush=True)
for label, shape in watch.items():
    hits = []
    for n, other in blocks.items():
        if separated(shape, other):
            continue
        vol = shape.common(other).Volume
        if vol > 2:
            hits.append(f"{n}:{vol:.0f}")
    print(f"  {label} {', '.join(hits) if hits else 'clear'}", flush=True)

# Clearance: pocket so the motor is not buried, a round shaft tunnel, a window
# through the frame toward the shell.
motor = named[0][1]
mb = motor.BoundBox
pocket = Part.makeBox(mb.XLength + 4, mb.YLength + 4, mb.ZLength + 4,
                      V(mb.XMin - 2, mb.YMin - 2, mb.ZMin - 2))
tunnel = Part.makeCylinder(5.0, 70, V(50, Y_M, z_m), V(1, 0, 0))
window = Part.makeBox(26, 70, 34, V(30, 16, z_m - 16))
right_cut = pocket.fuse(tunnel).fuse(window)
left_cut = right_cut.mirror(V(0, 0, 0), V(1, 0, 0))
cutter = right_cut.fuse(left_cut)

for shield in ("GCncShield1", "GCncShield2"):
    vol = cutter.common(blocks[shield]).Volume
    if vol > 1:
        raise SystemExit(f"clearance cutter hits {shield} by {vol:.0f} mm3")

frame = blocks["PendulumFrame"].cut(cutter)
print(f"frame valid {frame.isValid()} solids {len(frame.Solids)} "
      f"{blocks['PendulumFrame'].Volume:.0f} -> {frame.Volume:.0f}", flush=True)
if (not frame.isValid()) or len(frame.Solids) != 1:
    raise SystemExit("frame cut failed")

def open_hole(name, tool):
    shape = blocks[name].cut(tool)
    print(f"{name} cut valid {shape.isValid()} solids {len(shape.Solids)} "
          f"removed {blocks[name].Volume - shape.Volume:.0f}", flush=True)
    if not shape.isValid():
        raise SystemExit(f"{name} cut invalid")
    return shape

shell_r = open_hole("ShellRightJ", tunnel)
shell_l = open_hole("ShellLeftJ", tunnel.mirror(V(0, 0, 0), V(1, 0, 0)))
cap_r = open_hole("CapR", tunnel)
cap_l = open_hole("CapL", tunnel.mirror(V(0, 0, 0), V(1, 0, 0)))

def gear_hole(name, tool):
    inter = blocks[name].common(tool)
    if inter.Volume < 2:
        print(f"{name} shaft misses the gear", flush=True)
        return None
    c, _v = com_of(inter)
    radius = math.hypot(c.y, c.z)
    print(f"{name} shaft opening {inter.Volume:.0f} mm3 at r {radius:.1f}", flush=True)
    if radius > 34:
        raise SystemExit(f"{name} shaft would cut the teeth")
    shape = blocks[name].cut(tool)
    if not shape.isValid():
        raise SystemExit(f"{name} cut invalid")
    return shape

gear_r = gear_hole("GArmGearR", tunnel)
gear_l = gear_hole("GArmGearL", tunnel.mirror(V(0, 0, 0), V(1, 0, 0)))

# Confirm the motor and the belt are clear of the edited solids.
edited = {
    "PendulumFrame": frame,
    "ShellRightJ": shell_r,
    "ShellLeftJ": shell_l,
    "CapR": cap_r,
    "CapL": cap_l,
}
if gear_r:
    edited["GArmGearR"] = gear_r
if gear_l:
    edited["GArmGearL"] = gear_l
print("INTERSECTIONS after cuts", flush=True)
bad = False
for label, shape in watch.items():
    hits = []
    for n, other in list(blocks.items()):
        other = edited.get(n, other)
        if n in ("GSideExtR", "GSideExtL") and label == "link":
            continue
        if separated(shape, other):
            continue
        vol = shape.common(other).Volume
        if vol > 5:
            hits.append(f"{n}:{vol:.0f}")
            bad = True
    print(f"  {label} {', '.join(hits) if hits else 'clear'}", flush=True)
if bad:
    raise SystemExit("mechanism still intersects the ball")

# The motor has to be visible: a point just outside its +Y face must have left the frame.
probe = V((mb.XMin + mb.XMax) / 2, mb.YMax + 1.0, z_m)
print(f"motor +Y side still inside frame? {frame.isInside(probe, 0.5, True)}", flush=True)

faces = []
shapes = []
for name, shape, rgb in named:
    shapes.append(shape)
    faces.append({"name": name, "faces": len(shape.Faces), "rgb": list(rgb)})
drive = Part.makeCompound(shapes)
if len(drive.Faces) != sum(item["faces"] for item in faces):
    raise SystemExit("face count does not add up; colors would land on the wrong parts")
print("FACES", json.dumps(faces), flush=True)

left_drive = drive.mirror(V(0, 0, 0), V(1, 0, 0))
left_arm = arm.mirror(V(0, 0, 0), V(1, 0, 0))

# Shields one more time, untouched.
for name, vol, sx, sy, sz in shields:
    s = world(doc.getObject(name))
    b = s.BoundBox
    if abs(s.Volume - vol) > 1 or abs(b.XLength - sx) > 0.05:
        raise SystemExit(f"{name} changed")
print("shields unchanged", flush=True)

set_world(doc.getObject("PendulumFrame"), frame)
set_world(doc.getObject("ShellRightJ"), shell_r)
set_world(doc.getObject("ShellLeftJ"), shell_l)
set_world(doc.getObject("CapR"), cap_r)
set_world(doc.getObject("CapL"), cap_l)
if gear_r:
    set_world(doc.getObject("GArmGearR"), gear_r)
if gear_l:
    set_world(doc.getObject("GArmGearL"), gear_l)
set_world(doc.getObject("GArmR"), arm)
set_world(doc.getObject("GArmL"), left_arm)
doc.getObject("GArmR").Label = "Right upper arm, on the 7:1 shaft"
doc.getObject("GArmL").Label = "Left upper arm, on the 7:1 shaft"
set_world(doc.getObject("GElbowR"), drive)
set_world(doc.getObject("GElbowL"), left_drive)
doc.getObject("GElbowR").Label = "Right elbow belt, NEMA 17 inside the shell"
doc.getObject("GElbowL").Label = "Left elbow belt, NEMA 17 inside the shell"
if hasattr(doc, "purgeTouched"):
    doc.purgeTouched()
doc.saveAs(PATH)
App.closeDocument(doc.Name)
json.dump({"faces": faces, "z_m": z_m, "S": s, "lean": [lo, hi]},
          open("/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbow_faces.json", "w"),
          indent=2)
print("SAVED", flush=True)
