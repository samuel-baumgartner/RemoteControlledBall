import math, FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s
for n in ("GElbowR", "GElbowL"):
    s = world(n)
    b = s.BoundBox
    r = max(math.sqrt(x*x+y*y+z*z) for x in (b.XMin,b.XMax) for y in (b.YMin,b.YMax) for z in (b.ZMin,b.ZMax))
    # motor body is the largest solid
    body = max(s.Solids, key=lambda q: q.Volume)
    bb = body.BoundBox
    br = max(math.sqrt(x*x+y*y+z*z) for x in (bb.XMin,bb.XMax) for y in (bb.YMin,bb.YMax) for z in (bb.ZMin,bb.ZMax))
    print(f"{n} body X {bb.XMin:.0f}..{bb.XMax:.0f} Y {bb.YMin:.0f}..{bb.YMax:.0f} Z {bb.ZMin:.0f}..{bb.ZMax:.0f} corner r {br:.1f}", flush=True)
shell = world("ShellRightJ").fuse(world("ShellLeftJ"))
print("shell overlap R", world("GElbowR").common(shell).Volume, "L", world("GElbowL").common(shell).Volume, flush=True)
print("DONE", flush=True)
