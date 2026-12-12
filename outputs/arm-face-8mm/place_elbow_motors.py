import math
import FreeCAD as App
import Part
V = App.Vector
path = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc = App.openDocument(path)

def world(obj):
    s = obj.Shape.copy()
    s.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * s.Placement
    return s

# Baseline moments from the practical V8, no elbow motors.
f0 = [0.004287932313769741, -22.400881429099528, -9.368433052247847]
a = [0.0, 17.452387645065482, -13.421791320105669]
MOTOR = 0.22  # short NEMA 17, kg

old = world(doc.getObject("GElbowR"))
# Keep the elbow joint, pin, forearm and foot. Drop the outside motor, its pulley and the belt.
arm_parts = [old.Solids[i] for i in (3, 4, 5, 6)]
arm_vol = sum(s.Volume for s in arm_parts)
arm_m = arm_vol * 0.85e-6
ac = sum((s.CenterOfMass * s.Volume for s in arm_parts), V()) * (1 / arm_vol)
print(f"arm plastic {arm_m*1000:.1f} g at {ac.x:.1f} {ac.y:.1f} {ac.z:.1f}", flush=True)

def score(y, z):
    ff = f0[:]
    ff[1] += 2 * MOTOR * y + 2 * arm_m * ac.y
    ff[2] += 2 * MOTOR * z + 2 * arm_m * ac.z
    S = math.hypot(ff[1] + a[1], ff[2] + a[2])
    def lean(deg):
        t = math.radians(deg)
        x = ff[0] + a[0] * math.cos(t) - a[2] * math.sin(t)
        zz = ff[2] + a[0] * math.sin(t) + a[2] * math.cos(t)
        return math.degrees(math.atan2(x, math.hypot(ff[1] + a[1], zz)))
    vals = [lean(-90 + i * 0.25) for i in range(721)]
    return S, min(vals), max(vals)

best = None
for z10 in range(-20, 40):
    z = z10 / 2
    S, lo, hi = score(22.0, z)
    err = abs(S - 23.32) + abs((hi - lo) / 2 - 51.70)
    if best is None or err < best[0]:
        best = (err, z, S, lo, hi)
print(f"best z {best[1]:.1f} S {best[2]:.2f} lean {best[3]:+.2f} / {best[4]:+.2f}", flush=True)
z = best[1]
y = 22.0
# 34 mm along X, face 42. Outboard face stays inboard of the arm gear (x=66).
body = Part.makeBox(34, 42, 42, V(24, y - 21, z - 21))
bb = body.BoundBox
print(f"motor X {bb.XMin:.1f}..{bb.XMax:.1f} Y {bb.YMin:.1f}..{bb.YMax:.1f} Z {bb.ZMin:.1f}..{bb.ZMax:.1f}", flush=True)
# Drum on the outboard face, still inside the shell.
drum = Part.makeCylinder(8, 6, V(bb.XMax, y, z), V(1, 0, 0))
shaft = Part.makeCylinder(2.5, 8, V(bb.XMax - 2, y, z), V(1, 0, 0))
right = Part.makeCompound([body, drum, shaft] + arm_parts)
left = right.mirror(V(0, 0, 0), V(1, 0, 0))

names = ["PendulumFrame", "ShellRightJ", "ShellLeftJ", "SideMotorR", "SideMotorL",
         "MainMotor", "GArmGearR", "GArmGearL", "Battery", "WSMotor", "GCoins",
         "GCncShield1", "GCncShield2", "GBoard_steck", "GBoard_stepdown", "GArmR", "GArmL"]
blocks = {n: world(doc.getObject(n)) for n in names}

def hits(shape, skip):
    out = []
    for n, other in blocks.items():
        if n in skip:
            continue
        if shape.BoundBox.intersect(other.BoundBox) is False:
            continue
        # BoundBox.intersect returns a bool in some builds and a box in others.
        bb, ob = shape.BoundBox, other.BoundBox
        sep = (bb.XMax < ob.XMin or bb.XMin > ob.XMax or bb.YMax < ob.YMin or bb.YMin > ob.YMax
               or bb.ZMax < ob.ZMin or bb.ZMin > ob.ZMax)
        if sep:
            continue
        vol = shape.common(other).Volume
        if vol > 1:
            out.append((n, vol))
    return out

print("RIGHT", hits(right, {"PendulumFrame", "ShellLeftJ", "SideMotorL", "GArmGearL"}), flush=True)
print("LEFT", hits(left, {"PendulumFrame", "ShellRightJ", "SideMotorR", "GArmGearR"}), flush=True)

# Corners of both motor bodies must stay inside the outer shell.
def farthest(shape):
    b = shape.BoundBox
    r = 0
    for x in (b.XMin, b.XMax):
        for yy in (b.YMin, b.YMax):
            for zz in (b.ZMin, b.ZMax):
                r = max(r, math.sqrt(x*x + yy*yy + zz*zz))
    return r
print(f"motor corner r {farthest(body):.1f} shell outer 97.5", flush=True)

pocket = Part.makeBox(37, 45, 45, V(22.5, y - 22.5, z - 22.5))
pocket = pocket.fuse(pocket.mirror(V(0, 0, 0), V(1, 0, 0)))
frame = blocks["PendulumFrame"]
cut = frame.cut(pocket)
print(f"frame cut valid {cut.isValid()} solids {len(cut.Solids)} vol {frame.Volume:.0f} -> {cut.Volume:.0f}", flush=True)
print(f"frame left in motors {cut.common(body).Volume + cut.common(body.mirror(V(0,0,0), V(1,0,0))).Volume:.2f}", flush=True)

frame_obj = doc.getObject("PendulumFrame")
frame_obj.Shape = cut
frame_obj.purgeTouched()
for name, shape, label in (
    ("GElbowR", right, "Right elbow winch, short NEMA 17 inside the shell"),
    ("GElbowL", left, "Left elbow winch, short NEMA 17 inside the shell"),
):
    obj = doc.getObject(name)
    obj.Shape = shape
    obj.Label = label
    obj.purgeTouched()
doc.purgeTouched() if hasattr(doc, "purgeTouched") else None
doc.saveAs(path)
print("SAVED", flush=True)
print("DONE", flush=True)
