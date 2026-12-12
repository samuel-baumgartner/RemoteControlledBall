import sys
import FreeCAD as App, Mesh, Part
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
out = open(ROOT + "_out_slice.txt", "w")
V = App.Vector
for f in ("print_v6/ws_motor_cradle.stl", "print_v6_A2/ws_motor_cradle.stl"):
    m = Mesh.Mesh(ROOT + f)
    sh = Part.Shape(); sh.makeShapeFromMesh(m.Topology, 0.05)
    sol = Part.makeSolid(Part.makeShell(sh.Faces)).removeSplitter()
    bb = sol.BoundBox
    out.write(f"{f}: z {bb.ZMin:.2f}..{bb.ZMax:.2f}, solid valid {sol.isValid()}\n")
    prev = None
    z = bb.ZMin + 0.1
    n = 0
    while z < bb.ZMax:
        cut = Part.Face(Part.Plane(V(0, 0, z), V(0, 0, 1))).copy()
        big = Part.makeBox(bb.XLength + 20, bb.YLength + 20, 0.001, V(bb.XMin - 10, bb.YMin - 10, z))
        sec = sol.common(big)
        faces = [s for s in sec.Solids]
        if prev is not None:
            for s in faces:
                below = s.translated(V(0, 0, -0.2))
                ov = below.common(prev).Volume if prev.Volume > 0 else 0
                if ov < 1e-6:
                    c = s.BoundBox
                    out.write(f"  island at z {z:.1f}: area {s.Volume / 0.001:.1f} mm2, x {c.XMin:.1f}..{c.XMax:.1f} y {c.YMin:.1f}..{c.YMax:.1f}\n")
                    n += 1
        prev = Part.makeCompound(faces) if faces else Part.Shape()
        z += 0.2
    out.write(f"  islands {n}\n")
    out.flush()
out.close()
