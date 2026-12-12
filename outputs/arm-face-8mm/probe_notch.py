"""Where the new floor hits the motor and the battery, and which main plate is loose."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def shown(obj):
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    return raw.transformGeometry(obj.getGlobalPlacement().toMatrix())


def box(xa, xb, ya, yb, za, zb):
    return Part.makeBox(xb - xa, yb - ya, zb - za, V(xa, ya, za))


def report(name, shape):
    if shape.Volume < 0.1:
        print(f"{name} empty", flush=True)
        return
    b = shape.BoundBox
    print(
        f"{name} {shape.Volume:.0f} x {b.XMin:.1f}..{b.XMax:.1f} "
        f"y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}",
        flush=True,
    )


doc = App.openDocument(PATH)
motor = shown(doc.getObject("WSMotor"))
battery = shown(doc.getObject("Battery"))
frame = shown(doc.getObject("PendulumFrame"))
case = shown(doc.getObject("BatteryCase"))
floor = box(-23.4, 23.4, 23.0, 54.0, -58.0, -55.15)
report("floor x motor", floor.common(motor))
report("floor x battery", floor.common(battery))
report("battery", battery)
low = motor.common(box(-30, 30, 10, 70, -80, -54.4))
report("motor below -54.4", low)

main = shown(doc.getObject("MainMotor"))
n = V(0, -0.7660, 0.6428)
g = V(0, -0.6428, -0.7660)
up = V(0, 0.6428, 0.7660)
back = V(0, 0.7660, -0.6428)


def unit(vector):
    out = V(vector)
    out.normalize()
    return out


def slab(center, normal, along, half_u, half_v, gap, thick):
    normal = unit(normal)
    along = unit(along)
    other = unit(normal.cross(along))
    origin = center + normal * gap
    corners = [
        origin - along * half_u - other * half_v,
        origin + along * half_u - other * half_v,
        origin + along * half_u + other * half_v,
        origin - along * half_u + other * half_v,
    ]
    return Part.Face(Part.makePolygon(corners + [corners[0]])).extrude(normal * thick)


plates = {
    "side": slab(V(-0.2, -17.0, 41.9), up, V(1, 0, 0), 16, 14, 0.55, 2.6),
    "end": slab(V(-0.2, -14.4, 12.1), back, V(1, 0, 0), 16, 14, 0.55, 2.6),
    "tail": slab(V(-19.9, -31.9, 26.8), V(-1, 0, 0), V(0, 1, 0), 12, 12, 0.55, 2.4),
}
shape = frame
for name, plate in plates.items():
    report(name, plate)
    report(name + " x frame", plate.common(frame))
    shape = shape.fuse(plate)
    print(f"  after {name} solids {len(shape.Solids)}", flush=True)
hook = slab(V(1.3, -46.8, 39.3) + unit(g) * 16 + unit(n) * 0.45, n, V(1, 0, 0), 17, 8, 0.0, 2.2)
report("hook closer", hook)
report("hook x frame", hook.common(frame))
report("hook x motor", hook.common(main))
moved = main.copy()
moved.translate(unit(n) * 2)
report("hook x pull", hook.common(moved))
