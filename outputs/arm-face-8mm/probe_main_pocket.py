"""Try a long main-coil envelope along Y, between the side housings."""
import FreeCAD as App
import Part

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(name):
    obj = doc.getObject(name)
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape

# 2-layer envelope: radius 10, axis along Y.
body = Part.makeCylinder(10.0, 58.0, V(0, 6, 35.5), V(0, 1, 0))
print("envelope", body.BoundBox, flush=True)
for name in ("GArmSweep", "GBoard_stepdown", "GCncShield1", "GCncShield2",
             "ShellRightJ", "CapR", "MainMotor", "BatteryCase", "GElbowR"):
    other = world(name)
    hit = body.common(other).Volume
    print(f"{name} {hit:.1f}", flush=True)
print("DONE", flush=True)
