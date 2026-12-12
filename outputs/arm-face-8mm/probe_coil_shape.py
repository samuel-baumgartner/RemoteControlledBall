"""Check the U housing before it goes into the ball."""
import sys
sys.path.insert(0, "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm")
import FreeCAD as App
from coil_shape import bundle_length, side_coil, main_coil, WIND, OUTER_R, CAVITY_R, CORE_R

V = App.Vector
length, layers, radii = bundle_length(WIND)
print(f"bundle {length:.0f} mm  layers {layers}  radii {['%.1f' % r for r in radii]}", flush=True)

def inside(shape, point):
    return shape.isInside(point, 0.05, True)

def inspect(name, shape, y, z_thick, z_thin, x_wind, x_bore, inlet, thin_y=None):
    if thin_y is None:
        thin_y = y
    print(f"{name} vol {shape.Volume:.0f} solids {len(shape.Solids)} valid {shape.isValid()}", flush=True)
    b = shape.BoundBox
    print(f"  X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f}", flush=True)
    samples = [
        ("core", V(x_wind, y, z_thick), True),
        ("wrap", V(x_wind, y + 6.0, z_thick), False),
        ("wall", V(x_wind, y + (CAVITY_R + OUTER_R) / 2, z_thick), True),
        ("outside", V(x_wind, y + OUTER_R + 2, z_thick), False),
        ("thin bore", V(x_bore, thin_y, z_thin), False),
        ("thin wall", V(x_bore, thin_y + 3.0, z_thin), True),
        ("inlet", inlet, False),
        ("exit", V(x_wind, y, z_thick + OUTER_R + 0.5), False),
    ]
    ok = True
    for label, point, want in samples:
        got = inside(shape, point)
        flag = "ok" if got == want else "BAD"
        if got != want:
            ok = False
        print(f"  {flag} {label} solid={got} {point.x:.1f},{point.y:.1f},{point.z:.1f}", flush=True)
    return ok

side, box = side_coil(1)
print("side", {k: round(box[k], 1) for k in ("x0", "x1", "wind0", "wind1")}, flush=True)
x_wind = (box["wind0"] + box["wind1"]) / 2
ok = inspect("side", side, 12, 46.5, 28.8, x_wind, 38, V(34, 12, 22))
main, mbox = main_coil()
print("main", {k: round(mbox[k], 1) for k in ("x0", "x1", "wind0", "wind1")}, flush=True)
x_wind = (mbox["wind0"] + mbox["wind1"]) / 2
ok = inspect("main", main, 14, 20.0, 20.0, x_wind, -8, V(-12, 30.5, 14), thin_y=30.5) and ok
left, _ = side_coil(-1)
print("side/main", round(side.common(main).Volume, 1), "side/left", round(side.common(left).Volume, 1),
      "main/left", round(main.common(left).Volume, 1), flush=True)
print("PASS" if ok else "FAIL", flush=True)
print("DONE", flush=True)
