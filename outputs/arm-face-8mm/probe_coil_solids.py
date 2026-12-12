"""Per-spool bounds and clearance to the shell, frame, and boards."""
import FreeCAD as App

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(name):
    o = doc.getObject(name)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

ribs = world("GCableRibs")
frame = world("PendulumFrame")
shell = world("ShellRightJ").fuse(world("ShellLeftJ"))
boards = world("GCncShield1").fuse(world("GCncShield2"))
print("frame overlap", round(ribs.common(frame).Volume, 1), flush=True)
print("shell overlap", round(ribs.common(shell).Volume, 1), flush=True)
print("board overlap", round(ribs.common(boards).Volume, 1), flush=True)
for i, s in enumerate(ribs.Solids):
    b = s.BoundBox
    c = s.CenterOfMass
    print(f"solid {i} vol {s.Volume:.0f} COM {c.x:.1f},{c.y:.1f},{c.z:.1f} "
          f"X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f}", flush=True)
    # how far can this spool grow before the shell, sampled above its COM
    for dz in (2, 6, 10, 14, 18):
        p = V(c.x, c.y, b.ZMax + dz)
        print(f"  above +{dz} shell {shell.isInside(p, 0.2, True)} r {p.Length:.1f}", flush=True)
print("DONE", flush=True)
