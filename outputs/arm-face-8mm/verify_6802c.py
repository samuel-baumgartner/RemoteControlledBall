import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(name):
    o = doc.getObject(name)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

elbow = world("GElbowR")
print("elbow solids", len(elbow.Solids), "bbox",
      round(elbow.BoundBox.XMin,1), round(elbow.BoundBox.XMax,1),
      round(elbow.BoundBox.YMin,1), round(elbow.BoundBox.YMax,1),
      round(elbow.BoundBox.ZMin,1), round(elbow.BoundBox.ZMax,1), flush=True)
for i, s in enumerate(elbow.Solids):
    b = s.BoundBox
    print(f"{i:02d} vol={s.Volume:8.1f} X {b.XMin:7.1f}..{b.XMax:7.1f} "
          f"Y {b.YMin:6.1f}..{b.YMax:6.1f} Z {b.ZMin:7.1f}..{b.ZMax:7.1f}", flush=True)
print("DONE", flush=True)
