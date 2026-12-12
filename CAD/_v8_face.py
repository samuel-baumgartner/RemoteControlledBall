"""Why the internal-gear face is invalid: wire checks and a cut-from-disc rebuild."""
import math
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import Part
import ballgen6 as bg

z, m = 105, 0.8
face = bg.internal_gear_face(z, m, 0.0, 0.05, 3.2)
print("face valid", face.isValid(), "area", round(face.Area, 1), "wires", len(face.Wires))
w = face.Wires
for i, wire in enumerate(w):
    print(f"  wire {i} valid {wire.isValid()} closed {wire.isClosed()} edges {len(wire.Edges)} len {wire.Length:.1f}")

# gap angles
al = math.radians(20)
rp = m * z / 2
rf = rp + 1.25 * m
gaps = []
for k in range(z):
    c = 2 * math.pi * k / z
    a0 = c + bg._internal_half(z, m, rf, 0.05)
    a1 = c + 2 * math.pi / z - bg._internal_half(z, m, rf, 0.05)
    gaps.append(a1 - a0)
print("gap angle min/max deg", round(min(gaps) * 180 / math.pi, 3), round(max(gaps) * 180 / math.pi, 3))
print("half tip deg", round(bg._internal_half(z, m, rp - m, 0.05) * 180 / math.pi, 3))
print("half root deg", round(bg._internal_half(z, m, rf, 0.05) * 180 / math.pi, 3))
print("done")
