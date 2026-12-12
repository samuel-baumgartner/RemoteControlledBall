"""The centre housing has to be one solid, with the cable space open."""
import sys
sys.path.insert(0, "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm")
import FreeCAD as App
from coil_shape import main_coil, side_coil

V = App.Vector
shape, info = main_coil()
print(info["length"], info["layers"], info["radii"], flush=True)
print(f"vol {shape.Volume:.0f} solids {len(shape.Solids)} valid {shape.isValid()}", flush=True)
b = shape.BoundBox
print(f"X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f}", flush=True)
samples = [
    ("core", V(-2, 36, 35.4), True),
    ("wrap", V(-2, 36, 35.4 + 6), False),
    ("roof", V(8, 36, 35.4), True),
    ("outside", V(12.5, 36, 35.4), False),
]
ok = True
for label, point, want in samples:
    got = shape.isInside(point, 0.05, True)
    print(f"  {'ok' if got == want else 'BAD'} {label} solid={got}", flush=True)
    ok = ok and got == want
right, _ = side_coil(1)
left, _ = side_coil(-1)
print("hits", round(shape.common(right).Volume, 1), round(shape.common(left).Volume, 1), flush=True)
print("PASS" if ok else "FAIL", flush=True)
