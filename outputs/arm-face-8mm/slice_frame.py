import FreeCAD as App
import Part
V = App.Vector
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

frame = world("PendulumFrame")
print("frame solids", len(frame.Solids), "vol", round(frame.Volume), flush=True)

def raster(shape, x, y0, y1, z0, z1, step=8):
    # occupancy of an 8mm cube whose min corner is the sample
    rows = []
    z = z1
    while z >= z0:
        row = ""
        y = y0
        while y <= y1:
            cube = Part.makeBox(6, step-1, step-1, V(x, y, z))
            vol = cube.common(shape).Volume
            row += "#" if vol > 20 else "."
            y += step
        rows.append(f"z{z:4.0f} {row}")
        z -= step
    print(f"\nslice x={x} y {y0}..{y1}", flush=True)
    print("     " + "".join(f"{y:>3.0f}"[-1] for y in range(y0, y1+1, step)))
    print("\n".join(rows), flush=True)

raster(frame, 40, -40, 56, -48, 56, 8)
print("DONE", flush=True)
