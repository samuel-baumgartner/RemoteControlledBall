import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
P = doc.getObject("Params")
for k in ["bearing_bore","bearing_od","bearing_width","pole_bearing_x","pole_bearing_width","pole_bearing_od","bearing_shaft_fit","ext_od","arm_shaft_end","side_stepper_position","motor_length"]:
    if k in P.PropertiesList:
        print(f"{k}={getattr(P,k)}", flush=True)

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    b = s.BoundBox
    print(f"{n:16} X {b.XMin:7.1f}..{b.XMax:6.1f} Y {b.YMin:6.1f}..{b.YMax:5.1f} Z {b.ZMin:6.1f}..{b.ZMax:5.1f} vol {s.Volume:.0f}", flush=True)
    return s

ext = world("GSideExtR")
brg = world("PoleBearingR")
gear = world("GArmGearR")
print("ext solids", len(ext.Solids), "faces", len(ext.Faces), flush=True)

def occ(shape, x, y, z):
    return shape.isInside(App.Vector(x, y, z), 0.05, True)

print("--- axis occupancy ext/bearing/gear/shell ---", flush=True)
shell = world("ShellRightJ")
cap = world("CapR")
for x in range(70, 120, 2):
    flags = []
    for name, sh in (("E", ext), ("B", brg), ("G", gear), ("S", shell), ("C", cap)):
        flags.append(name if occ(sh, x, 0, 0) else ".")
    # also just off axis in the split (z=0 is the split plane, try z=0.3 and y=0)
    print(f"x{x:3} axis {''.join(flags)}  z0.4 { 'E' if occ(ext,x,0,0.4) else '.'}  y1.5 {'E' if occ(ext,x,1.5,0) else '.'}", flush=True)
print("DONE", flush=True)
