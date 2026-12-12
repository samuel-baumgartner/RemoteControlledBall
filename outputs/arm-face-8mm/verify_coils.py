"""Confirm the enclosed coils survived the colour restore."""
import zipfile
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
z = zipfile.ZipFile(PATH)
print("comment", z.comment, flush=True)
names = z.namelist()
print("entries", len(names), "first", names[0], "gui", names.index("GuiDocument.xml"), flush=True)

doc = App.openDocument(PATH)
V = App.Vector

def world(name):
    obj = doc.getObject(name)
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape

frame = world("PendulumFrame")
print(f"frame {frame.Volume:.0f} solids {len(frame.Solids)} valid {frame.isValid()}", flush=True)
print("shell", round(world("ShellRightJ").Volume, 1), round(world("ShellLeftJ").Volume, 1), flush=True)
for name in ("GCncShield1", "GCncShield2"):
    s = world(name)
    print(name, round(s.Volume, 1), round(s.BoundBox.XLength, 2), round(s.BoundBox.YLength, 2), round(s.BoundBox.ZLength, 2), flush=True)
# Core of the right spool, and the open wrap beside it.
print("right core", frame.isInside(V(32, 12, 46.5), 0.05, True), flush=True)
print("right wrap", frame.isInside(V(32, 18, 46.5), 0.05, True), flush=True)
print("main core", frame.isInside(V(-2, 36, 35.4), 0.05, True), flush=True)
print("main wrap", frame.isInside(V(-2, 36, 41.4), 0.05, True), flush=True)
print("label", doc.getObject("GCableRibs").Label, flush=True)
print("DONE", flush=True)
