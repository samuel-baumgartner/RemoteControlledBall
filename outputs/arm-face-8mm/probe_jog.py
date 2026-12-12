import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

arm, ext, gear = world("GArmR"), world("GSideExtR"), world("GArmGearR")
V = App.Vector

def tag(s, x, y, z):
    return "Y" if s.isInside(V(x, y, z), 0.03, True) else "."

print("arm / ext / gear near the jog", flush=True)
for x in (97.6, 97.9, 98.2, 98.6, 99.2, 100.5, 102, 103.5, 105):
    bits = []
    for y, z in ((0, 3.2), (0, 3.6), (0, 2.6), (0.3, 0.2), (0, 0)):
        bits.append(f"({y},{z}){tag(arm,x,y,z)}{tag(ext,x,y,z)}{tag(gear,x,y,z)}")
    print(f"x{x:5.1f} " + " ".join(bits), flush=True)
print("DONE", flush=True)
