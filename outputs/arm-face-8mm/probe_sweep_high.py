"""Is the forward pocket above the side spools inside the arm sweep?"""
import FreeCAD as App

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
obj = doc.getObject("GArmSweep")
sweep = obj.Shape.copy()
sweep.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * sweep.Placement
V = App.Vector
print("y\\z", flush=True)
for y in (26, 30, 34, 38, 42, 46):
    row = []
    for z in (26, 30, 34, 38, 42):
        flags = ""
        for x in (0, 20, 36):
            flags += "S" if sweep.isInside(V(x, y, z), 0.15, True) else "."
        row.append(flags)
    print(f"y={y:3d} " + " ".join(row), flush=True)
print("DONE", flush=True)
