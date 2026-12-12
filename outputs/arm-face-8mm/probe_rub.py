"""Which main-motor plate rubs during the slide, and how far the tongue must move."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def shown(obj):
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    return raw.transformGeometry(obj.getGlobalPlacement().toMatrix())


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


doc = App.openDocument(PATH)
motor = shown(doc.getObject("MainMotor"))
frame = shown(doc.getObject("PendulumFrame"))
n = unit(V(0, -0.7660, 0.6428))
g = unit(V(0, -0.6428, -0.7660))
up = unit(V(0, 0.6428, 0.7660))
back = unit(V(0, 0.7660, -0.6428))
side = slab(V(-0.2, -17.0, 41.9), up, V(1, 0, 0), 15, 12, 1.0, 2.6)
end = slab(V(-0.2, -14.4, 12.1), back, V(1, 0, 0), 15, 12, 1.0, 2.6)
moved = motor.copy()
moved.translate(n * 20)
print("side", side.common(moved).Volume, "end", end.common(moved).Volume, "frame", frame.common(moved).Volume, flush=True)
mouth = V(1.3, -46.8, 39.3)
pulled = motor.copy()
pulled.translate(n * 2)
# Inner edge near the mouth-face edge, root running out into the frame.
hook = slab(mouth + g * 24 + n * 0.9, n, V(1, 0, 0), 17, 8, 0.0, 1.8)
print(
    f"hook seated {hook.common(motor).Volume:.0f} hold {hook.common(pulled).Volume:.0f} "
    f"frame {hook.common(frame).Volume:.0f}",
    flush=True,
)
for shift in (3, 5, 7, 9):
    bent = hook.copy()
    bent.translate(g * shift)
    print(f"  aside {shift} slide {bent.common(moved).Volume:.0f}", flush=True)
