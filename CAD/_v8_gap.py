import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd")
cnc = d.getObject("GBoard_cnc").Shape
trays = d.getObject("GElectronicsTrays").Shape
dist, pts, _ = trays.distToShape(cnc)
print("tray gap", dist, flush=True)
for a, b in pts[:6]:
    print(f"  tray {a}  board {b}", flush=True)
print("done", flush=True)
