"""Find frame material the side-motor lip can grow from, and a lid plate that joins."""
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


doc = App.openDocument(PATH)
frame = shown(doc.getObject("PendulumFrame"))
motor = shown(doc.getObject("SideMotorR"))
lid = shown(doc.getObject("GArmLidR"))
plate = box(10, 43, -44, -4, -4.6, 1.2)
print(
    f"plate lid {plate.common(lid).Volume:.0f} frame {plate.common(frame).Volume:.0f} "
    f"motor {plate.common(motor).Volume:.0f}",
    flush=True,
)
for x in range(28, 56, 2):
    slab = box(x, x + 1.6, -50, 6, -20, 8)
    hit = frame.common(slab)
    b = hit.BoundBox
    if hit.Volume < 1:
        print(f"x {x} empty", flush=True)
        continue
    print(
        f"x {x} {hit.Volume:.0f} y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}",
        flush=True,
    )
