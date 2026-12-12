"""Read-only inventory of the elbow file and the printed V2 shell seat."""
import FreeCAD as App
import Part

DOC = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
STL = "/home/cybersaemi/projects/RemoteControlledBall/CAD/print_v2/shell_right.stl"
doc = App.openDocument(DOC)
V = App.Vector

def world(o):
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

keys = ("Shell", "Pole", "Adapt", "Arm", "Elbow", "Ext", "Cap", "Gear", "Shield", "Spacer", "Frame")
print("--- objects ---", flush=True)
for o in doc.Objects:
    n = o.Name
    if not any(k.lower() in n.lower() or k.lower() in (o.Label or "").lower() for k in keys):
        continue
    if not hasattr(o, "Shape") or o.Shape.isNull():
        print(n, "NO SHAPE", o.Label, flush=True)
        continue
    s = world(o)
    b = s.BoundBox
    print(
        f"{n:22} vol={s.Volume:10.1f} faces={len(s.Faces):5d} "
        f"X {b.XMin:7.1f}..{b.XMax:7.1f} Y {b.YMin:7.1f}..{b.YMax:7.1f} Z {b.ZMin:7.1f}..{b.ZMax:7.1f}  {o.Label}",
        flush=True,
    )

print("--- params ---", flush=True)
p = doc.getObject("Params")
if p:
    for k in (
        "bearing_bore", "bearing_od", "bearing_width", "pole_bearing_x", "pole_bearing_width",
        "pole_bearing_od", "bearing_shaft_fit", "bearing_seat_fit", "ext_od", "arm_shaft_end",
        "outer_ball_radius", "housing_wall",
    ):
        if hasattr(p, k):
            v = getattr(p, k)
            print(k, getattr(v, "Value", v), flush=True)

shell = world(doc.getObject("ShellRightJ"))
print("--- shell seat samples ---", flush=True)
for x in (88, 89, 90, 91, 92, 93, 94, 95, 96, 97):
    for r in (0, 7.4, 8.4, 8.6, 11.9, 12.1, 12.3, 14.9, 15.1):
        inside = shell.isInside(V(x, r, 0), 0.02, True)
        if inside:
            print(f"  shell solid ({x},{r})", flush=True)

print("--- v2 stl ---", flush=True)
stl = Part.Mesh() if False else None
import Mesh
mesh = Mesh.Mesh(STL)
shape = Part.Shape()
shape.makeShapeFromMesh(mesh.Topology, 0.1)
# Mesh to solid is heavy. Probe with mesh facets near axis instead via points.
# Use the mesh bounding and a few ray tests through Part.makePolygon? 
# Convert only the pole region.
pts = []
for pnt in mesh.Points:
    x, y, z = pnt.Vector
    if x > 86 and (y * y + z * z) < 900:
        pts.append((x, y, z))
print("stl pole points", len(pts), flush=True)
print("DONE", flush=True)
