"""Locate the three cable spools and the free space around them."""
import FreeCAD as App

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(name):
    o = doc.getObject(name)
    if o is None or not hasattr(o, "Shape") or o.Shape.isNull():
        return None
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

ribs = world("GCableRibs")
b = ribs.BoundBox
print("ribs", round(ribs.Volume, 1), "solids", len(ribs.Solids),
      "X", round(b.XMin, 1), round(b.XMax, 1),
      "Y", round(b.YMin, 1), round(b.YMax, 1),
      "Z", round(b.ZMin, 1), round(b.ZMax, 1), ribs and doc.getObject("GCableRibs").Label, flush=True)
p = doc.getObject("Params")
for k in ("stepper_wire_diameter", "winder_radius", "winder_flare", "winder_lip",
          "side_winder_x", "side_winder_length", "main_winder_x", "main_winder_y0", "main_winder_y1",
          "side_holder_radius", "raceway_clearance"):
    if p and hasattr(p, k):
        v = getattr(p, k)
        print(k, getattr(v, "Value", v), flush=True)

# Occupancy of the rib solid on a coarse grid, to see the three spools.
print("--- rib occupancy ---", flush=True)
for x in range(-60, 61, 4):
    hits = []
    for y in range(-5, 45, 5):
        for z in range(10, 70, 5):
            if ribs.isInside(V(x, y, z), 0.2, True):
                hits.append(f"{y},{z}")
    if hits:
        print(f"x={x:4d}", " ".join(hits[:18]), flush=True)

near = []
for o in doc.Objects:
    if not hasattr(o, "Shape") or o.Shape.isNull() or o.Name == "GCableRibs":
        continue
    s = world(o.Name)
    if s is None or s.Volume < 1:
        continue
    bb = s.BoundBox
    if bb.XMax < -70 or bb.XMin > 70 or bb.ZMax < 5 or bb.ZMin > 80:
        continue
    if bb.YMax < -10 or bb.YMin > 50:
        continue
    near.append((o.Name, round(s.Volume, 0), round(bb.XMin, 1), round(bb.XMax, 1),
                 round(bb.YMin, 1), round(bb.YMax, 1), round(bb.ZMin, 1), round(bb.ZMax, 1)))
print("--- nearby ---", flush=True)
for row in near:
    print(row, flush=True)
print("DONE", flush=True)
