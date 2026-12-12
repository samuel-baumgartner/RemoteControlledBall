"""Find the arm-sweep boundary around the main-coil pocket."""
import FreeCAD as App

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector
obj = doc.getObject("GArmSweep")
sweep = obj.Shape.copy()
sweep.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * sweep.Placement
print("    " + "".join(f"{y:4d}" for y in range(0, 36, 2)), flush=True)
for z in (8, 14, 20, 26, 32, 38, 46, 54):
    row = []
    for y in range(0, 36, 2):
        # x=0 and x=16
        a = "S" if sweep.isInside(V(0, y, z), 0.2, True) else "."
        b = "S" if sweep.isInside(V(16, y, z), 0.2, True) else "."
        row.append(a + b)
    print(f"z={z:3d} " + " ".join(row), flush=True)
print("DONE", flush=True)
