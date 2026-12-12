"""Clearance bore in the weight-shift pinion for the motor shaft that is actually fitted."""
import FreeCAD as App
import Part

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd")
V = App.Vector
shaft = d.getObject("WSMotorShaft")
print("shaft place", shaft.Placement, flush=True)
sb = shaft.Shape.BoundBox
print(f"shaft bb x {sb.XMin:.2f}..{sb.XMax:.2f} y {sb.YMin:.2f}..{sb.YMax:.2f} "
      f"z {sb.ZMin:.2f}..{sb.ZMax:.2f}", flush=True)
motor = d.getObject("WSMotor")
print("motor place", motor.Placement.Base, flush=True)
mb = motor.Shape.BoundBox
print(f"motor bb z {mb.ZMin:.2f}..{mb.ZMax:.2f} y {mb.YMin:.2f}..{mb.YMax:.2f}", flush=True)

# World shaft: child placement is local to the fuse, and the fuse carries the z shift.
world = shaft.Shape.copy()
world.Placement = motor.Placement.multiply(shaft.Placement)
wb = world.BoundBox
print(f"world shaft x {wb.XMin:.2f}..{wb.XMax:.2f} y {wb.YMin:.2f}..{wb.YMax:.2f} "
      f"z {wb.ZMin:.2f}..{wb.ZMax:.2f}", flush=True)

gear = d.getObject("WSGearPrint")
# 0.3 mm radial clearance on the real shaft, a little longer than the gear.
r = max(wb.XLength, wb.ZLength) / 2 + 0.3
y0 = min(wb.YMin, gear.Shape.BoundBox.YMin) - 1
y1 = max(wb.YMax, gear.Shape.BoundBox.YMax) + 1
axis = V((wb.XMin + wb.XMax) / 2, y0, (wb.ZMin + wb.ZMax) / 2)
bore = Part.makeCylinder(r, y1 - y0, axis, V(0, 1, 0))
print(f"bore r {r:.2f} axis {axis}", flush=True)
new = gear.Shape.cut(bore)
left = new.common(motor.Shape).Volume
print(f"gear {gear.Shape.Volume:.1f} -> {new.Volume:.1f} solids {len(new.Solids)} "
      f"valid {new.isValid()} motor left {left:.3f}", flush=True)
if left > 0.05 or len(new.Solids) != 1:
    raise SystemExit("bore did not clear the motor")
gear.Shape = new
d.save()
print("saved", flush=True)
