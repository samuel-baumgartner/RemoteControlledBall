"""Where the new side-lid cap hits the frame on the way off."""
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
top = box(12, 42, -42, -6, -4.6, -2.0)
span = box(38, 49.0, -40, -8, -4.6, -2.0)
stop = box(46.2, 49.0, -40, -8, -14.8, -4.6)
cap = top.fuse(span).fuse(stop).cut(motor).cut(frame)
for dist in (4, 8, 10, 16):
    moved = cap.copy()
    moved.translate(V(0, 0, dist))
    hit = moved.common(frame)
    b = hit.BoundBox
    print(
        f"lift {dist} {hit.Volume:.0f} x {b.XMin:.1f}..{b.XMax:.1f} "
        f"y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}",
        flush=True,
    )
old = lid.copy()
old.translate(V(0, 0, 10))
print("old lid lift 10", old.common(frame).Volume, flush=True)
