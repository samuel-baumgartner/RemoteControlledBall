"""A shaft-end lip that joins the holder and still lets the motor drop in."""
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
stop = box(46.3, 48.8, -48.5, 0.8, -16.5, -5.6)
stop = stop.cut(box(45.5, 51, -36, -12, -42, 15)).cut(motor)
print(f"stop {stop.Volume:.0f} solids {len(stop.Solids)} motor {stop.common(motor).Volume:.0f} frame {stop.common(frame).Volume:.0f}", flush=True)
fused = frame.fuse(stop)
print(f"fused solids {len(fused.Solids)}", flush=True)
for dist in (0, 10, 25, 45):
    moved = motor.copy()
    moved.translate(V(0, 0, dist))
    print(f"drop {dist} {moved.common(fused).Volume:.0f}", flush=True)
out = motor.copy()
out.translate(V(2, 0, 0))
print(f"out {out.common(fused).Volume:.0f}", flush=True)
