"""Drive fix for u-track-v2 gears-motors-v2: coaxial gear order, motor mounts, motor shafts, lay/main/side bearings.

Every part is a stack of x-slabs: features (x0, x1, add|cut, YZ polygon).  Built on YZ sketches (sketch x = world y,
sketch y = world z, extrude +x).  Left side = mirror x -> -x (no main-drive parts).
Writes <out>.json (SolidCraft batch) and <out>_meta.json (bodies, volumes, masses, colours)."""
import json, math, sys
import numpy as np
from shapely.geometry import Point, Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gearlib import involute_gear, gt2_pulley, place, towards, dxf  # noqa: E402

OUT = sys.argv[1]
ENV = np.load(sys.argv[2])            # carriage envelope: [R maxx, L max(-x)] per (y,z) 1 mm cell, y -110.., z -160..
EXISTING = set(json.load(open(sys.argv[3]))) if len(sys.argv) > 3 else set()
MAIN_EXTRA = 360 / 13 * 11 / 12       # main pinion phase (dry-run clean against the ring, previous build)

C = lambda c, r, n=48: Point(c).buffer(r, quad_segs=n)          # noqa: E731
# ---------------------------------------------------------------- layout (right side, x > 0)
FACE = 54.25          # shoulder + hand motor faces (were 55.0): motors 0.75 mm back so the NEMA pilot (2 mm) clears the pitch gear
PFACE = 48.0          # pitch motor face (unchanged)
SH, HA, PM, LAY, MN = (41.41, 22.65), (-46.96, 14.0), (-46.96, -29.3), (-44.17, -16.65), (46.96, -2.0)
PL0, PL1 = FACE, FACE + 2.0                  # bulkhead plate
TK1 = 59.0                                   # bulkhead thick ring (r 43..56) to here
PG0, PG1 = 56.75, 59.25                      # pitch 103T disc + its 15T pinion (2.5 mm; slot between front rail plate 56.3 and main pinion 59.5)
SG0, SG1 = 69.5, 72.5                        # shoulder 103T + 15T (unchanged)
HP0, HP1 = 59.5, 65.5                        # hand pulleys (unchanged)
MG0, MG1 = 50.2, 53.7                        # pitch motor 13T + lay 13T (were 49..53, 4 mm)
LA0, LA1 = 53.75, 56.25                      # lay bearing A (MR85ZZ 5x8x2.5)
LB0, LB1 = 59.6, 62.1                        # lay bearing B
SP0, SP1, SPB = 73.5, 76.0, 79.0             # side plate, its bearing boss to SPB
BR0, BR1 = 74.0, 79.0                        # 6802ZZ 15x24x5 in the side plate
SL0, SL1, CO1 = 69.0, 79.0, 82.0             # shoulder sleeve (with the 103T) and its set-screw collar
MX0 = -20.0                                  # main motor body x -20..18 (was -19..19), its 2 mm pilot to x 20: 0.25 mm to both shoulder motors
BRK_SCREWS = [(55.0, -4.25), (63.5, -4.25)]  # main-motor bracket beam end -> bulkhead
PILLAR_R, PILLAR_A = 49.0, (55.0, 125.0, -40.0, -125.0)
PB = (LAY[0] + 12 * 0.3528, LAY[1] - 12 * 0.9358)   # lay-bearing-B pillar, tangential 12 mm from the lay axis

def sq(c, s=42.3):
    return box(c[0] - s / 2, c[1] - s / 2, c[0] + s / 2, c[1] + s / 2)

def holes4(c, d=15.5):
    return [(c[0] + i * d, c[1] + j * d) for i in (-1, 1) for j in (-1, 1)]

def rr(p):
    return math.hypot(*p)

# carriage keep-out (3 mm) at the bulkhead start x: cells whose swept max |x| > FACE - 3
env = np.maximum(ENV[0], ENV[1])
iy, iz = np.nonzero(env > FACE - 3.0)
KEEP_CARR = unary_union([box(y - 110, z - 160, y - 109, z - 159) for y, z in zip(iy, iz)]).buffer(0.6)
KEEP_RAIL = box(19.6, -95, 24.4, 0.9)      # front rail plate (y 20.17..23.85, z <= 0.4, x <= 56.3)
KEEP_AXIS = C((0, 0), 6.5)                 # pitch gear hub r5 at x 55.9..56.75, core end

SH_SCREWS = [p for p in holes4(SH) if rr(p) > 45]                     # 3: heads clear the 103T tip (r42)
HA_SCREWS = [p for p in holes4(HA) if rr(p) > 43]                     # 3; the r43.1 one countersunk
PM_SCREWS = [p for p in holes4(PM) if rr(p) > 45]                     # 3 long screws through standoff columns
TAB_SCREWS = [(-20.0, 65.0), (20.0, 65.0)]
PILLARS = [(PILLAR_R * math.cos(math.radians(a)), PILLAR_R * math.sin(math.radians(a))) for a in PILLAR_A]


def outline(main):
    parts = [sq(SH), sq(HA), sq(PM), box(26, -40, 66, 1.5),            # motor faces, front-low pad (main bearing, pillar -40)
             box(-30, 44, 30, 69), box(20.26, 43.0, 30, 69), box(-30, 35.0, -25.81, 44.5),   # top band to the upper rail
             box(-26, 8, 21, 20),                                       # bridge shoulder <-> hand above the axis
             box(-68.11, -9.0, -25.81, -6.5),                           # join pitch-motor face area to the hand-motor one
             C(PILLARS[3], 5.0)]
    o = unary_union(parts).difference(KEEP_CARR).difference(KEEP_RAIL).difference(KEEP_AXIS)
    assert not isinstance(o, MultiPolygon), [round(g.area) for g in o.geoms]
    return o


def bulkhead(main):
    o = outline(main)
    ring = o.intersection(C((0, 0), 56.0, 128).difference(C((0, 0), 43.0, 128)))
    F = [(PL0, PL1, "add", o),
         (TK1 - (TK1 - PL1), TK1, "add", ring),                          # thick ring 56.25..59
         (LA0, PL0, "add", C(LAY, 5.5)),                                 # lay bearing A boss (inboard)
         (PFACE, PL0, "add", unary_union([C(p, 3.0) for p in PM_SCREWS])),   # pitch motor standoff columns
         (52.5, PL0, "add", box(-28, 61.5, 28, 68.5)),                  # tab onto Upper_frame_rail (x 47.5..52.5)
         (TK1, SP0, "add", unary_union([C(p, 3.0) for p in PILLARS])),  # pillars to the side plate
         (PL1, LB1, "add", C(PB, 3.0)),                                 # lay-B pillar
         (LB0, LB1, "add", unary_union([C(LAY, 5.5), unary_union([C(LAY, 3.5), C(PB, 3.0)]).convex_hull])),
         # holes
         (PL0, PL1, "cut", unary_union([C(SH, 11.3), C(HA, 11.3)])),     # NEMA pilots (shafts pass)
         (PL1, TK1, "cut", unary_union([C(SH, 3.3), C(HA, 3.3), C(LAY, 7.6)])),   # shafts, 15T pitch pinion
         (LA0, PL1, "cut", C(LAY, 4.0)), (LB0, LB1, "cut", C(LAY, 4.0)),  # MR85 seats
         (PFACE, TK1, "cut", unary_union([C(p, 1.7, 16) for p in SH_SCREWS + HA_SCREWS + PM_SCREWS + TAB_SCREWS])),
         (52.5, PL0, "cut", unary_union([C(p, 1.7, 16) for p in TAB_SCREWS])),
         (PL1, TK1, "cut", unary_union([C(p, 3.3, 16) for p in SH_SCREWS + HA_SCREWS + PM_SCREWS])),  # head counterbores
         (PL1 - 1.65, PL1, "cut", C(HA_SCREWS_CSK, 3.05, 16)),          # countersunk head (as a counterbore)
         (66.0, SP0, "cut", unary_union([C(p, 1.5, 16) for p in PILLARS])),     # M3 insert/tap holes
         ]
    if main:
        F += [(PL0, 55.0, "cut", C(MN, 3.0)), (55.0, TK1, "cut", C(MN, 5.0)),   # MR105ZZ 5x10x4 seat
              (PL0, PL1, "cut", unary_union([C(p, 1.7, 16) for p in BRK_SCREWS])),
              (PL1, TK1, "cut", unary_union([C(p, 3.3, 16) for p in BRK_SCREWS]))]
    return F


HA_SCREWS_CSK = min(HA_SCREWS, key=rr)


def gear_poly(z, m, c, rot, bore):
    return place(involute_gear(z, m), c, rot).difference(C(c, bore, 24))


def build(side):
    s = 1 if side == "R" else -1
    main = side == "R"
    B = {}   # name -> dict(features, role, mass/density, colour key)

    def add(name, feats, role, color, density=None, mass=None, note=""):
        B[name] = dict(features=feats, role=role, color=color, density=density, mass=mass, note=note)

    cg = (0.0, 0.0)
    # motors (moved / with the NEMA 22x2 pilot) - catalogue masses unchanged
    add(f"Shoulder_{side}_motor_34mm", [(FACE - 34, FACE, "add", sq(SH)), (FACE, FACE + 2, "add", C(SH, 11.0))],
        "bought", "sh_rotor", mass=220)
    add(f"Hand_{side}_motor_34mm", [(FACE - 34, FACE, "add", sq(HA)), (FACE, FACE + 2, "add", C(HA, 11.0))],
        "bought", "hand_rotor", mass=220)
    add(f"Pitch_{side}_motor_34mm_low", [(PFACE - 34, PFACE, "add", sq(PM)), (PFACE, PFACE + 2, "add", C(PM, 11.0))],
        "bought", "pitch_motor_gear", mass=220)
    # motor shafts (part of the motor's mass); cut lengths in the BOM
    add(f"Shoulder_{side}_shaft", [(FACE + 2, SG1, "add", C(SH, 2.5, 24))], "envelope", "sh_rotor", mass=0)
    add(f"Hand_{side}_shaft", [(FACE + 2, HP1, "add", C(HA, 2.5, 24))], "envelope", "hand_rotor", mass=0)
    add(f"Pitch_{side}_shaft", [(PFACE + 2, MG1, "add", C(PM, 2.5, 24))], "envelope", "pitch_motor_gear", mass=0)
    add(f"Pitch_{side}_lay_shaft", [(MG0, LB1, "add", C(LAY, 2.5, 24))], "bought", "pitch_lay", density=7.85)
    # gears (same tooth phases as gears.py, now with bores)
    add(f"Shoulder_{side}_pinion_15T", [(SG0, SG1, "add", gear_poly(15, .8, SH, towards(SH, cg) + 90 + 180 / 15, 2.5))],
        "envelope", "sh_rotor", mass=2)
    add(f"Pitch_{side}_pinion_15T", [(PG0, PG1, "add", gear_poly(15, .8, LAY, towards(LAY, cg) + 90 + 180 / 15, 2.5))],
        "envelope", "pitch_lay", mass=2)
    add(f"Pitch_{side}_motor_gear_13T", [(MG0, MG1, "add", gear_poly(13, 1.0, PM, towards(PM, LAY) + 90, 2.5))],
        "envelope", "pitch_motor_gear", mass=3.5)
    add(f"Pitch_{side}_lay_gear_13T", [(MG0, MG1, "add", gear_poly(13, 1.0, LAY, towards(LAY, PM) + 90 + 180 / 13, 2.5))],
        "envelope", "pitch_lay", mass=3.5)
    p14, pd14, ro14 = gt2_pulley(14)
    p66, pd66, ro66 = gt2_pulley(66)
    add(f"Hand_{side}_pulley_14T", [(HP0, HP1, "add", place(p14, HA, 0).difference(C(HA, 2.5, 24)))],
        "envelope", "hand_rotor", mass=3)
    # 66T on the hand tube (Ø5.7, 0.65 mm wall running 0.2 mm over the core): bonded, not clamped - a clamp or
    # set screw would squeeze the thin tube onto the core and bind the hand joint.  Ø5.8 bore (0.05 mm radial gap,
    # inside Loctite 638's range) over 9 mm: the 66T face plus an outboard hub (x 65.5..68.5, r7).
    add(f"Hand_pulley_66T_belt_{side}", [(HP0, HP1, "add", place(p66, cg, 0)), (HP1, HP1 + 3.0, "add", C(cg, 7.0)),
                                         (HP0, HP1 + 3.0, "cut", C(cg, 2.9, 32))], "envelope", "hand", mass=None)
    # pitch 103T on the bare pitch core (x 55.68..58.56, Ø4): disc 56.75..59.25 + hub to 55.9; Ø4 D-bore, Ø6.2 over the hand tube end
    a = towards(cg, LAY)
    add(f"Pitch_gear_103T_{side}", [(PG0, PG1, "add", place(involute_gear(103, .8), cg, a + 90)),
                                     (55.9, PG0, "add", C(cg, 5.0)),
                                     (55.9, 58.45, "cut", C(cg, 2.02, 32)), (58.45, PG1, "cut", C(cg, 3.1, 32))],
        "envelope", "pitch", mass=None)
    # shoulder 103T with its sleeve over the shoulder tube (x13 001/125): runs in the side-plate 6802, set screw on the tube
    a = towards(cg, SH)
    add(f"Shoulder_gear_103T_{side}", [(SG0, SG1, "add", place(involute_gear(103, .8), cg, a + 90)),
                                        (SL0, SL1, "add", C(cg, 7.5, 64)), (SL1, CO1, "add", C(cg, 8.2, 64)),
                                        (SL0, 73.55, "cut", C(cg, 3.1, 32)), (73.55, 76.55, "cut", C(cg, 5.45, 48)),
                                        (76.55, CO1, "cut", C(cg, 5.05, 48)), (80.0, 81.0, "cut", box(-0.5, 5.0, 0.5, 8.3))],
        "envelope", "shoulder", mass=None)
    add(f"M3x3_set_screw_sleeve_{side}", [(80.0, 81.0, "add", box(-0.5, 5.1, 0.5, 8.1))], "bought", "shoulder", mass=0.2)
    # side plate (frame): disc r56 + 6802 boss
    add(f"Side_bearing_plate_{side}", [(SP0, SP1, "add", C(cg, 56.0, 128)), (SP1, SPB, "add", C(cg, 14.5, 64)),
                                        (SP0, BR0, "cut", C(cg, 10.0, 64)), (BR0, SPB, "cut", C(cg, 12.0, 64)),
                                        (SP0, SP1, "cut", unary_union([C(p, 1.7, 16) for p in PILLARS]))],
        "printed", "frame", density=0.992)
    add(f"Bearing_6802ZZ_side_{side}", [(BR0, BR1, "add", C(cg, 12.0, 64).difference(C(cg, 7.5, 64)))],
        "bought", "bearing", mass=7.0)
    # bulkhead (frame)
    add(f"Drive_bulkhead_{side}", bulkhead(main), "printed", "frame", density=0.992)
    add(f"Bearing_MR85ZZ_lay_A_{side}", [(LA0, LA1, "add", C(LAY, 4.0, 32).difference(C(LAY, 2.5, 24)))],
        "bought", "bearing", mass=0.6)
    add(f"Bearing_MR85ZZ_lay_B_{side}", [(LB0, LB1, "add", C(LAY, 4.0, 32).difference(C(LAY, 2.5, 24)))],
        "bought", "bearing", mass=0.6)
    # screws (frame): shank + head, heads on the bulkhead face x 56.25 / side plate face 76
    def screw(name, c, x_head, L, head_r=2.85, head_h=1.65, inward=True, m=0.6):
        if inward:   # head at x_head..x_head+head_h, shank x_head-L..x_head
            f = [(x_head - L, x_head, "add", C(c, 1.5, 16)), (x_head, x_head + head_h, "add", C(c, head_r, 16))]
        else:
            f = [(x_head - head_h, x_head, "add", C(c, head_r, 16)), (x_head, x_head + L, "add", C(c, 1.5, 16))]
        add(name, f, "bought", "screw", mass=m)
    for i, p in enumerate(SH_SCREWS):
        screw(f"M3x6_bh_shoulder_motor_{side}{i}", p, PL1, 6.0, m=0.5)
    for i, p in enumerate(HA_SCREWS):
        if p == HA_SCREWS_CSK:
            add(f"M3x6_csk_hand_motor_{side}{i}", [(PL1 - 6.0, PL1 - 1.65, "add", C(p, 1.5, 16)),
                                                   (PL1 - 1.65, PL1, "add", C(p, 3.0, 16))], "bought", "screw", mass=0.4)
        else:
            screw(f"M3x6_bh_hand_motor_{side}{i}", p, PL1, 6.0, m=0.5)
    for i, p in enumerate(PM_SCREWS):
        screw(f"M3x12_bh_pitch_motor_{side}{i}", p, PL1, 12.0, m=0.8)
    for i, p in enumerate(TAB_SCREWS):
        screw(f"M3x8_bh_rail_tab_{side}{i}", p, PL1, 8.0, m=0.6)
    for i, p in enumerate(PILLARS):
        screw(f"M3x10_sh_pillar_{side}{i}", p, SP1, 10.0, head_r=2.75, head_h=3.0, inward=False, m=0.9)
        B[f"M3x10_sh_pillar_{side}{i}"]["features"] = [(SP1, SP1 + 3.0, "add", C(p, 2.75, 16)), (SP1 - 10.0, SP1, "add", C(p, 1.5, 16))]
    if main:
        add("Main_motor_38mm", [(MX0, MX0 + 38.0, "add", box(MN[0] - 21.15, MN[1] - 21.15, MN[0] + 21.15, MN[1] + 21.15)),
                                (MX0 + 38.0, MX0 + 40.0, "add", C(MN, 11.0))], "bought", "main", mass=270)
        add("Main_extension_shaft", [(MX0 + 40.0, HP1, "add", C(MN, 2.5, 24))], "envelope", "main", mass=6)
        add("Main_pinion_13T_m2", [(59.5, 65.5, "add", gear_poly(13, 2.0, MN, towards(MN, cg) + 90 + 180 / 13 + MAIN_EXTRA, 2.5))],
            "envelope", "main", mass=10)
        add("Bearing_MR105ZZ_main", [(55.0, 59.0, "add", C(MN, 5.0, 32).difference(C(MN, 2.5, 24)))], "bought", "bearing", mass=1.2)
        lower = [(MN[0] - 15.5, MN[1] - 15.5), (MN[0] + 15.5, MN[1] - 15.5)]
        plate = box(25.9, -23.0, 68.0, 1.0)
        b0, b1 = MX0 + 38.0, MX0 + 40.5      # bracket plate on the main motor face (pilot boss in its hole)
        add("Main_motor_bracket", [(b0, b1, "add", plate), (b1, FACE, "add", box(52.0, -9.0, 66.0, 0.5)),
                                   (b0, b1, "cut", unary_union([C(MN, 11.3), C(MN, 2.9)])),   # pilot + shaft
                                   (b0, b1, "cut", unary_union([C(p, 1.7, 16) for p in lower])),
                                   (FACE - 8.0, FACE, "cut", unary_union([C(p, 1.5, 16) for p in BRK_SCREWS]))],
            "printed", "frame", density=0.992)
        for i, p in enumerate(lower):
            add(f"M3x8_bh_main_motor_{i}", [(b1 - 8.0, b1, "add", C(p, 1.5, 16)),
                                             (b1, b1 + 1.65, "add", C(p, 2.85, 16))], "bought", "screw", mass=0.6)
        for i, p in enumerate(BRK_SCREWS):
            add(f"M3x10_bh_bracket_bulkhead_{i}", [(PL1 - 10.0, PL1, "add", C(p, 1.5, 16)),
                                                   (PL1, PL1 + 1.65, "add", C(p, 2.85, 16))], "bought", "screw", mass=0.7)
    return B


def mirror_feats(feats):
    return [(-x1, -x0, op, poly) for x0, x1, op, poly in feats]


def slabs(feats):
    xs = sorted({round(v, 4) for f in feats for v in f[:2]})
    out = []
    for a, b in zip(xs, xs[1:]):
        m = 0.5 * (a + b)
        adds = [p for x0, x1, op, p in feats if op == "add" and x0 < m < x1]
        if not adds:
            continue
        g = unary_union(adds)
        cuts = [p for x0, x1, op, p in feats if op == "cut" and x0 < m < x1]
        if cuts:
            g = g.difference(unary_union(cuts))
        g = g.buffer(0)
        if g.is_empty or g.area < 1e-3:
            continue
        out.append((a, b, g))
    # merge consecutive slabs with identical geometry
    merged = []
    for a, b, g in out:
        if merged and abs(merged[-1][1] - a) < 1e-9 and merged[-1][2].symmetric_difference(g).area < 1e-6:
            merged[-1] = (merged[-1][0], b, merged[-1][2])
        else:
            merged.append((a, b, g))
    return merged


def connected(sl):
    nodes = [(i, p) for i, (a, b, g) in enumerate(sl) for p in polys(g)]
    adj = {k: set() for k in range(len(nodes))}
    for u, (i, p) in enumerate(nodes):
        for v, (j, q) in enumerate(nodes):
            if j == i + 1 and p.intersection(q).area > 1e-3:
                adj[u].add(v); adj[v].add(u)
    seen, st = {0}, [0]
    while st:
        u = st.pop()
        for v in adj[u] - seen:
            seen.add(v); st.append(v)
    return len(seen) == len(nodes)


def polys(g):
    return list(g.geoms) if isinstance(g, MultiPolygon) else [g]


cmds, meta = [], []
skn = 0
for side in ("R", "L"):
    B = build(side)
    for name, d in B.items():
        feats = d["features"] if side == "R" else mirror_feats(d["features"])
        if name in EXISTING:
            cmds.append(dict(command="solid.remove", params=dict(bodies=[name])))
        vol = 0.0
        com = np.zeros(3)
        SL = slabs(feats)
        assert connected(SL), f"{name} is not one connected solid"
        for k, (x0, x1, g) in enumerate(SL):
            g = g.simplify(0.002)
            skn += 1
            sk = f"DF_{name}_{k}"
            pts = []
            for p in polys(g):
                rp = p.representative_point()
                pts.append({"point": [round(rp.x, 4), round(rp.y, 4)]})
            text = "0\nSECTION\n2\nENTITIES\n" + "".join(dxf(p).split("ENTITIES\n", 1)[1].rsplit("0\nENDSEC", 1)[0] for p in polys(g)) + "0\nENDSEC\n0\nEOF\n"
            eps = 0.0
            cmds += [dict(command="sketch.create", params=dict(plane="YZ", name=sk, offset=round(x0, 5))),
                     dict(command="sketch.insert_dxf", params=dict(text=text, sketch=sk)),
                     dict(command="sketch.finish", params={}),
                     dict(command="solid.extrude", params=dict(sketch=sk, distance=round(x1 - x0 + eps, 5), profiles=pts, exact_regions=True,
                                                               **({"body_name": name, "operation": "new"} if k == 0 else
                                                                  {"operation": "join", "targets": [name]}),
                                                               name=f"DF_{name}_{k}_x"))]
            if k > 0:   # face-only contact does not fuse reliably: a 0.04 mm bridge where both slabs have material
                gb = g.intersection(SL[k - 1][2].simplify(0.002)).buffer(-0.05).buffer(0)
                if not gb.is_empty and gb.area > 1e-2:
                    skb = sk + "_b"
                    tb = "0\nSECTION\n2\nENTITIES\n" + "".join(dxf(p).split("ENTITIES\n", 1)[1].rsplit("0\nENDSEC", 1)[0] for p in polys(gb)) + "0\nENDSEC\n0\nEOF\n"
                    cmds += [dict(command="sketch.create", params=dict(plane="YZ", name=skb, offset=round(x0 - 0.02, 5))),
                             dict(command="sketch.insert_dxf", params=dict(text=tb, sketch=skb)),
                             dict(command="sketch.finish", params={}),
                             dict(command="solid.extrude", params=dict(sketch=skb, distance=0.04, exact_regions=True,
                                  profiles=[{"point": [round(q.representative_point().x, 4), round(q.representative_point().y, 4)]} for q in polys(gb)],
                                  operation="join", targets=[name], name=skb + "_x"))]
            v = g.area * (x1 - x0)
            vol += v
            com += v * np.array([0.5 * (x0 + x1), g.centroid.x, g.centroid.y])
        meta.append(dict(body=name, side=side, role=d["role"], color=d["color"], density=d["density"], mass=d["mass"],
                         volume=vol, com=(com / vol).tolist() if vol else None,
                         bbox=None))
json.dump(cmds, open(OUT + ".json", "w"))
json.dump(meta, open(OUT + "_meta.json", "w"), indent=1)
print(len(meta), "bodies,", len(cmds), "commands,", skn, "slabs")
for m in meta:
    if m["side"] == "R":
        print(f'{m["body"]:36s} {m["volume"]:10.1f}  com {np.round(m["com"], 2) if m["com"] else None}')
