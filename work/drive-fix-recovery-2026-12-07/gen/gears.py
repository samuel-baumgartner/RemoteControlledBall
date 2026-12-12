"""Toothed replacements for the disc envelopes (same centre, width and tip radius). Writes a SolidCraft batch."""
import json, math, sys
import numpy as np
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

def involute_gear(z, m, alpha=20.0, backlash=0.05):
    # same construction as u-track-v2/geom.py, tooth 0 centred on the -v axis
    rp = z*m/2; rb = rp*math.cos(math.radians(alpha)); ra = rp+m; rf = rp-1.25*m
    inv = lambda a: math.tan(a)-a
    half = math.pi/(2*z) - backlash/(2*rp) + inv(math.radians(alpha))
    psi = lambda r: half if r <= rb else half - inv(math.acos(rb/r))
    radii = np.linspace(max(rf, rb), ra, 12)
    pts = []
    for k in range(z):
        c = 2*math.pi*k/z
        seq = [(rf, c-math.pi/z+1e-4), (rf, c-half)] + [(r, c-psi(r)) for r in radii] + \
              [(r, c+psi(r)) for r in radii[::-1]] + [(rf, c+half)]
        pts += [(r*math.sin(a), -r*math.cos(a)) for r, a in seq]
    return Polygon(pts).buffer(0)

def gt2_pulley(z):
    pd = z*2.0/math.pi; ro = pd/2-0.254
    g = Point(0, 0).buffer(ro, quad_segs=64)
    grooves = [Point(ro*math.sin(2*math.pi*(k+.5)/z), -ro*math.cos(2*math.pi*(k+.5)/z)).buffer(0.55, quad_segs=12)
               for k in range(z)]
    return g.difference(unary_union(grooves)), pd, ro

def place(poly, centre, rot_deg):
    return affinity.translate(affinity.rotate(poly, rot_deg, origin=(0, 0)), *centre)

def towards(a, b):
    return math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))

def dxf(poly):
    L = ["0", "SECTION", "2", "ENTITIES"]
    for ring in [poly.exterior] + list(poly.interiors):
        pts = list(ring.coords)[:-1]
        L += ["0", "LWPOLYLINE", "8", "0", "90", str(len(pts)), "70", "1"]
        for u, v in pts:
            L += ["10", f"{u:.4f}", "20", f"{v:.4f}"]
    return "\n".join(L + ["0", "ENDSEC", "0", "EOF"]) + "\n"

main_extra = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
items = []   # (body, poly in world (y,z), x0, h)
for s, sx in (("R", 1), ("L", -1)):
    # shoulder: 15T pinion <-> 103T, m0.8, plane x = ±71, h 3
    cp, cg = (41.41, 22.65), (0.0, 0.0)
    a = towards(cg, cp)            # 103T: tooth towards pinion; pinion: gap towards gear
    items.append((f"Shoulder_gear_103T_{s}", place(involute_gear(103, .8), cg, a+90), sx*71-1.5, 3.0))
    items.append((f"Shoulder_{s}_pinion_15T", place(involute_gear(15, .8), cp, towards(cp, cg)+90+180/15), sx*71-1.5, 3.0))
    # pitch: 15T pinion <-> 103T at x ±67.5
    cp = (-44.17, -16.65)
    a = towards(cg, cp)
    items.append((f"Pitch_gear_103T_{s}", place(involute_gear(103, .8), cg, a+90), sx*67.5-1.5, 3.0))
    items.append((f"Pitch_{s}_pinion_15T", place(involute_gear(15, .8), cp, towards(cp, cg)+90+180/15), sx*67.5-1.5, 3.0))
    # pitch motor 13T <-> lay 13T, m1, x ±51, h 4
    cm, cl = (-46.96, -29.3), (-44.17, -16.65)
    items.append((f"Pitch_{s}_motor_gear_13T", place(involute_gear(13, 1.0), cm, towards(cm, cl)+90), sx*51-2.0, 4.0))
    items.append((f"Pitch_{s}_lay_gear_13T", place(involute_gear(13, 1.0), cl, towards(cl, cm)+90+180/13), sx*51-2.0, 4.0))
    # hand: GT2 14T and 66T pulleys + belt band, x ±62.5, h 6
    c14, c66 = (-46.96, 14.0), (0.0, 0.0)
    p14, pd14, ro14 = gt2_pulley(14); p66, pd66, ro66 = gt2_pulley(66)
    items.append((f"Hand_{s}_pulley_14T", place(p14, c14, 0), sx*62.5-3.0, 6.0))
    items.append((f"Hand_pulley_66T_belt_{s}", place(p66, c66, 0), sx*62.5-3.0, 6.0))
    outer = unary_union([Point(c14).buffer(pd14/2+0.63, quad_segs=48), Point(c66).buffer(pd66/2+0.63, quad_segs=128)]).convex_hull
    inner = unary_union([Point(c14).buffer(ro14+0.05, quad_segs=48), Point(c66).buffer(ro66+0.05, quad_segs=128)]).convex_hull
    items.append((f"Hand_belt_GT2_92T_{s}", outer.difference(inner), sx*62.5-3.0, 6.0))
# main 13T m2 pinion meshing the shell's 60T internal ring, x 59.5..65.5
cmn = (46.96, -2.0)
items.append(("Main_pinion_13T_m2", place(involute_gear(13, 2.0), cmn, towards(cmn, (0, 0))+90+180/13+main_extra), 59.5, 6.0))

cmds, meta = [], []
for i, (name, poly, x0, h) in enumerate(items):
    assert isinstance(poly, Polygon) and poly.is_valid, name
    poly = poly.simplify(0.003)
    sk = f"Teeth_{name}"
    rp = poly.representative_point()
    cmds += [dict(command="solid.remove", params=dict(bodies=[name])),
             dict(command="sketch.create", params=dict(plane="YZ", name=sk, offset=x0)),
             dict(command="sketch.insert_dxf", params=dict(text=dxf(poly), sketch=sk)),
             dict(command="sketch.finish", params={}),
             dict(command="solid.extrude", params=dict(sketch=sk, distance=h, body_name=name,
                                                       profiles=[{"point": [rp.x, rp.y]}], exact_regions=True))]
    meta.append(dict(body=name, area=poly.area, volume=poly.area*h, x0=x0, h=h, bounds=poly.bounds))
out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/solidcraft-mcp-693312-1a93954c/gears.json"
json.dump(cmds, open(out, "w"))
json.dump(meta, open(out.replace(".json", "_meta.json"), "w"), indent=1)
print(len(items), "bodies;", len(cmds), "commands; total new volume", round(sum(m["volume"] for m in meta), 1))
