"""What is left of the CNC-board overlap, and did the saddle cut leave a scrap?"""
import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd")
frame = d.getObject("PendulumFrame").Shape
cnc = d.getObject("GBoard_cnc").Shape
c = frame.common(cnc)
print(f"frame x cnc {c.Volume:.2f} solids {len(c.Solids)}", flush=True)
if c.Volume > 0:
    b = c.BoundBox
    print(f"  x {b.XMin:.2f}..{b.XMax:.2f} y {b.YMin:.2f}..{b.YMax:.2f} z {b.ZMin:.2f}..{b.ZMax:.2f}", flush=True)
sad = d.getObject("GArmSaddle").Shape
print("saddle solids", [(round(s.Volume, 1), len(s.Faces)) for s in sad.Solids], flush=True)
print("frame solids", len(frame.Solids), "vol", round(frame.Volume, 1), flush=True)
# which frame child still hits the cnc board
for name in ("GArmSaddle", "GCableRibs", "GElectronicsTrays", "MainHolderBox", "HolderCylL",
             "HolderCylR", "Spine", "GWebMain", "GRack", "GSledBlock"):
    o = d.getObject(name)
    if not o.Shape.BoundBox.intersect(cnc.BoundBox):
        continue
    v = o.Shape.common(cnc).Volume
    if v > 0.05:
        print(f"  child {name} {v:.2f}", flush=True)
esp = d.getObject("GBoard_steck").Shape
motor = d.getObject("SideMotorL").Shape
print("motor-esp dist", motor.distToShape(esp)[0], flush=True)
print("done", flush=True)
