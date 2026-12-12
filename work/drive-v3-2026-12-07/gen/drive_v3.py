"""Drive v3 for u-track-v2: motors from the user's stock (4x long NEMA17, measured body 39.2 mm, 5x 34 mm NEMA17),
single-stage direct pitch drive, higher shoulder and hand ratios for walking on the hands, rail-plate screws re-anchored.

  pitch     34 mm    15T(+0.5) / 103T(-0.5) m0.8   6.87:1  front-top (a 47.2, square bottom z 9.6 above the main boss), direct
  shoulder  34 mm    12T(+0.3) / 109T(-0.3) m0.8   9.08:1  rear-high, a 48.4 (its stage is outboard at x 69.5, free of the MR105)
  hand      39.2 mm  GT2 14T / 88T, 218 mm (109T) closed belt  6.29:1  rear-low, slotted for tension
  main      39.2 mm  13T m2 (unchanged), weight shift 34 mm (unchanged)
The heavy long motors sit low (hands) and front-centre (main), which keeps the frame bottom-heavy and front/back
balanced (see masses_v3). The main motor body spans x -19.6..19.6 between the two pitch motor tails (x +-20.25).

Every part is a stack of x-slabs (features (x0, x1, add|cut, YZ polygon)), built on YZ sketches.  Left = mirror x.
Writes <out>.json (SolidCraft batch) and <out>_meta.json."""
import json, math, sys
import numpy as np
from shapely.geometry import Point, Polygon, MultiPolygon, LineString, box
from shapely.ops import unary_union
from shapely import affinity

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gearlib import involute_gear_x, gt2_pulley, place, towards, dxf  # noqa: E402

OUT = sys.argv[1]
ENV = np.load(sys.argv[2])
REMOVE = json.load(open(sys.argv[3]))      # bodies of the previous drive build to remove first
MAIN_EXTRA_V2 = 360 / 13 * 11 / 12

C = lambda c, r, n=48: Point(c).buffer(r, quad_segs=n)          # noqa: E731
FACE = 54.25                                  # all bulkhead motor faces
L_LONG = 39.2                                 # measured body length of the four long NEMA17 (sold as 38 mm)
MFACE = 19.6                                  # main motor face: 0.65 mm to each pitch motor tail (was 18.0 for 38 mm)
A_S = (12 + 109) * 0.8 / 2                    # 48.4
PM_Z = 25.15                                  # was 22.65: raised 2.5 mm so the square clears the lowered main boss
PM = (math.sqrt(47.2 ** 2 - PM_Z ** 2), PM_Z)    # front-top, r 47.2 = (15+103)*0.4
SH = (-45.5, math.sqrt(A_S ** 2 - 45.5 ** 2))   # (-45.5, 16.50): square edge y -24.35, 0.5 to the rack plate
HA = (-45.65, -26.1)                          # modelled at mid-slot; slot y -45.4..-45.9 tensions the 218 mm belt
HSLOT = 0.25                                  # +-0.25 mm along y
R_MN = math.hypot(46.96, 2.0)                 # main pinion centre radius (13T m2 in the 60T ring)
MN_Z = -7.4                                   # was -2.0: lowered 5.4 mm on the ring circle for the 39.2 mm main motor
MN = (math.sqrt(R_MN ** 2 - MN_Z ** 2), MN_Z)
_dth = math.degrees(math.atan2(MN_Z, MN[0]) - math.atan2(-2.0, 46.96))
MAIN_EXTRA = (MAIN_EXTRA_V2 - _dth * 60 / 13) % (360 / 13)
PL0, PL1 = FACE, FACE + 2.0
TK1 = 59.0
PG0, PG1 = 56.75, 59.25
SG0, SG1 = 69.5, 72.5
HP0, HP1 = 59.5, 65.5
SP0, SP1, SPB = 73.5, 76.0, 79.0
BR0, BR1 = 74.0, 79.0
SL0, SL1, CO1 = 69.0, 79.0, 82.0
BRK_SCREWS = [(56.8, -4.25), (63.5, -4.25)]           # y 55.0 -> 56.8: the arm face moved out for the D14 coupler
SHAFT_34, SHAFT_39 = 20.0, 22.0                        # measured shaft length beyond the Ø22 boss (2 mm boss)
CPL0, CPL1, CPL_R = 29.0, 54.0, 7.0                    # main 5-5 mm rigid coupler D14 L25
ROD0 = 43.8                                            # Ø5 extension rod 43.8..65.5 (21.7 mm, cut from Ø5 rod)
PILLAR_R, PILLAR_A = 49.0, (55.0, 125.0, -40.0, -125.0)
RING_TIP = 58.05                              # shell ring gear tooth tips, x 59.5..66
Z_HP, Z_HG = 14, 88
LUG_Y0, LUG_Y1 = -27.45, -23.85               # rear lugs lie on the rack plate's outer face
LUG_LO = (33.5, box(LUG_Y0, -61.5, LUG_Y1, -51.5))
LUG_HI = (43.5, box(LUG_Y0, 48.0, LUG_Y1, 56.5))
RACK_SCREWS = {"lo": (38.0, -56.5), "hi": (46.75, 52.25)}
LOBE = [(38.0, -56.5, 4.5), (32.0, -58.5, 2.5)]                # rack-plate lobe outside its rim, below the hand motor   # (x, z) of the y-axis M3 screws, right side
EAR = dict(x0=43.5, x1=50.0, z0=14.0, z1=56.5)               # rack-plate ear up to the high lug

def sq(c, s=42.3):
    return box(c[0] - s / 2, c[1] - s / 2, c[0] + s / 2, c[1] + s / 2)

def holes4(c, d=15.5):
    return [(c[0] + i * d, c[1] + j * d) for i in (-1, 1) for j in (-1, 1)]

def rr(p):
    return math.hypot(*p)

def yslot(c, r, h=HSLOT, n=16):
    return unary_union([C((c[0] - h, c[1]), r, n), C((c[0] + h, c[1]), r, n)]).convex_hull

env = np.maximum(ENV[0], ENV[1])
iy, iz = np.nonzero(env > FACE - 3.0)
KEEP_CARR = unary_union([box(y - 110, z - 160, y - 109, z - 159) for y, z in zip(iy, iz)]).buffer(0.6)
KEEP_RAIL = box(19.6, -95, 24.4, 0.9)
KEEP_AXIS = C((0, 0), 6.5)

# motor screws: button head where the head clears the 103T tips (r 41.6) by 0.5, else countersunk flush
def split_screws(c):
    bh = [p for p in holes4(c) if rr(p) >= 45.0]
    return bh, [p for p in holes4(c) if rr(p) < 45.0]
SCREWS = {"shoulder": (SH, *split_screws(SH)), "hand": (HA, *split_screws(HA)), "pitch": (PM, *split_screws(PM))}
TAB_SCREWS = [(-20.0, 65.0), (20.0, 65.0)]
PILLARS = [(PILLAR_R * math.cos(math.radians(a)), PILLAR_R * math.sin(math.radians(a))) for a in PILLAR_A]

# ---------------------------------------------------------------- belt (pitch-line length -> 200 mm)
r1, r2 = Z_HP / math.pi, Z_HG / math.pi
def belt_len(Cd):
    b = math.asin((r2 - r1) / Cd); return 2 * Cd * math.cos(b) + math.pi * (r1 + r2) + 2 * b * (r2 - r1)
p14, pd14, ro14 = gt2_pulley(Z_HP)
pHG, pdHG, roHG = gt2_pulley(Z_HG)
LAND = 0.63
BELT_OUT = unary_union([C((0, 0), roHG + LAND, 128), C(HA, ro14 + LAND)]).convex_hull
BELT_IN = unary_union([C((0, 0), roHG + 0.02, 128), C(HA, ro14 + 0.02)]).convex_hull
BELT = BELT_OUT.difference(BELT_IN)

CHECKS = {}
def chk(name, val, lim):
    CHECKS[name] = (round(val, 3), lim, val >= lim)

chk("shoulder motor to rack plate (y gap)", -23.85 - (SH[0] + 21.15), 0.45)
chk("hand motor to rack plate (y gap, slot end)", -23.85 - (HA[0] + HSLOT + 21.15), 0.35)
chk("hand to shoulder motor square gap", (SH[1] - 21.15) - (HA[1] + 21.15), 0.25)
chk("hand belt to ring tips (slot outer end)", RING_TIP - (math.hypot(HA[0] - HSLOT, HA[1]) + ro14 + LAND), 0.4)
chk("hand 88T OD to main pinion tips", (rr(MN) - 15.0) - roHG, 2.0)
chk("belt to main pinion tips", C(MN, 15.0).distance(BELT_OUT), 1.0)
chk("belt to pillar 125", C(PILLARS[1], 3.0).distance(BELT_OUT), 1.0)
chk("belt to pillar -125", C(PILLARS[3], 3.0).distance(BELT_OUT), 1.0)
chk("belt to shoulder shaft", C(SH, 2.5).distance(BELT_OUT), 1.0)
chk("shoulder 12T to pillars", min(C(p, 3.0).distance(C(SH, 5.84)) for p in PILLARS), 1.0)
chk("shoulder 109T tip (44.16) to pillars (r 46)", PILLAR_R - 3.0 - 44.16, 1.0)
chk("main coupler to bracket arm (y)", 54.0 - (MN[0] + CPL_R), 0.5)
chk("bracket screw 0 hole to arm face (wall)", (BRK_SCREWS[0][0] - 1.7) - 54.0, 0.8)
chk("bracket screw counterbores apart", (BRK_SCREWS[1][0] - BRK_SCREWS[0][0]) - 6.6, 0.0)
chk("coupler grip on motor shaft", MFACE + 2.0 + SHAFT_39 - CPL0, 10.0)
chk("coupler grip on rod", CPL1 - ROD0, 10.0)
chk("coupler to bulkhead face (x)", FACE - CPL1, 0.2)
chk("pitch 15T to MR105", C(MN, 5.0).distance(C(PM, 7.2)), 1.0)
chk("103T tip (41.6) to MR105 (r 42)", (rr(MN) - 5.0) - 41.6, 0.3)
chk("main boss top to pitch square bottom", (PM[1] - 21.15) - (MN[1] + 11.0), 0.3)
chk("main square bottom to step-down top (moved to z -29)", (MN[1] - 21.15) - (-29.0), 0.3)
chk("main body to pitch motor tails (x)", (FACE - 34.0) - MFACE, 0.4)
chk("main tail to pitch L tail (x)", (MFACE - L_LONG) - (-(FACE - 34.0)), 0.4)
chk("shoulder motor top to hi lug", 48.0 - (SH[1] + 21.15), 0.4)
chk("hand motor bottom to lo lug", (HA[1] - 21.15) - (-51.5), 0.4)
CHECKS["belt pitch length at slot ends (mm)"] = (round(belt_len(math.hypot(HA[0] + HSLOT, HA[1])), 2),
                                                  round(belt_len(math.hypot(HA[0] - HSLOT, HA[1])), 2), "218 mm loop (109T)")


def outline(main):
    parts = [sq(SH), sq(HA), sq(PM),
             box(HA[0] - 21.15, HA[1] + 21.0, HA[0] + 21.15, SH[1] - 21.0),    # web over the 0.3 mm seam
             box(26, -40, 66, 1.5), box(26, 1.0, 63, 10.5),                # front-low tab, joined to the raised pitch square
             box(-30, 44, 30, 69), box(20.26, 43.0, 30, 69), box(-30, 35.0, -24.55, 44.5),
             box(-26, 8, 21, 20),
             box(-33.1, -61.5, LUG_Y1, -37.0), C(PILLARS[3], 5.0),            # low lug + pillar -125
             C(PILLARS[2], 5.0)]
    o = unary_union(parts).difference(KEEP_CARR).difference(KEEP_RAIL).difference(KEEP_AXIS)
    assert not isinstance(o, MultiPolygon), [(round(g.area), [round(v, 1) for v in g.bounds]) for g in o.geoms]
    return o


def bulkhead(main):
    o = outline(main)
    ring = o.intersection(C((0, 0), 56.0, 128).difference(C((0, 0), 43.0, 128)))
    bh_all = [p for k in SCREWS for p in (SCREWS[k][1] if k != "hand" else [])]
    hand_bh, hand_csk = SCREWS["hand"][1], SCREWS["hand"][2]
    csk_all = SCREWS["shoulder"][2] + SCREWS["pitch"][2]
    F = [(PL0, PL1, "add", o),
         (PL1, TK1, "add", ring),
         (52.5, PL0, "add", box(-28, 61.5, 28, 68.5)),
         (TK1, SP0, "add", unary_union([C(p, 3.0) for p in PILLARS])),
         (LUG_LO[0], PL0, "add", LUG_LO[1]), (LUG_HI[0], PL0, "add", LUG_HI[1]),
         # holes
         (PL0, PL1, "cut", unary_union([C(SH, 11.3), yslot(HA, 11.3, n=48), C(PM, 11.3)])),
         (PL1, TK1, "cut", unary_union([C(SH, 3.3), yslot(HA, 3.3), C(PM, 7.8)])),   # shafts, 15T pitch pinion
         (PL0, TK1, "cut", unary_union([C(p, 1.7, 16) for p in bh_all + csk_all + TAB_SCREWS] +
                                        [yslot(p, 1.7) for p in hand_bh + hand_csk])),
         (52.5, PL0, "cut", unary_union([C(p, 1.7, 16) for p in TAB_SCREWS])),
         (PL1, TK1, "cut", unary_union([C(p, 3.3, 16) for p in bh_all] + [yslot(p, 3.3) for p in hand_bh])),
         (PL1 - 1.65, PL1, "cut", unary_union([C(p, 3.05, 16) for p in csk_all] + [yslot(p, 3.05) for p in hand_csk])),
         (66.0, SP0, "cut", unary_union([C(p, 1.5, 16) for p in PILLARS])),
         ]
    if main:
        F += [(PL0, 55.0, "cut", C(MN, 3.0)), (55.0, TK1, "cut", C(MN, 5.0)),
              (PL0, PL1, "cut", unary_union([C(p, 1.7, 16) for p in BRK_SCREWS])),
              (PL1, TK1, "cut", unary_union([C(p, 3.3, 16) for p in BRK_SCREWS]))]
    return F


_HA_OUT = (HA[0] * 60.0 / rr(HA), HA[1] * 60.0 / rr(HA))
SHAFT_CLR = unary_union([C(SH, 3.25, 24), C(PM, 3.25, 24), yslot(HA, 3.5),
                         LineString([HA, _HA_OUT]).buffer(3.5, quad_segs=16)])   # hand: open notch to the rim


def gear_poly(z, m, c, rot, bore, x=0.0):
    return place(involute_gear_x(z, m, x), c, rot).difference(C(c, bore, 24))


def build(side):
    main = side == "R"
    B = {}

    def add(name, feats, role, color, density=None, mass=None, note=""):
        B[name] = dict(features=feats, role=role, color=color, density=density, mass=mass, note=note)

    cg = (0.0, 0.0)
    add(f"Shoulder_{side}_motor_34mm", [(FACE - 34, FACE, "add", sq(SH)), (FACE, FACE + 2, "add", C(SH, 11.0))],
        "bought", "sh_rotor", mass=220)
    add(f"Hand_{side}_motor_39mm", [(FACE - L_LONG, FACE, "add", sq(HA)), (FACE, FACE + 2, "add", C(HA, 11.0))],
        "bought", "hand_rotor", mass=270)
    add(f"Pitch_{side}_motor_34mm", [(FACE - 34, FACE, "add", sq(PM)), (FACE, FACE + 2, "add", C(PM, 11.0))],
        "bought", "pitch_rotor", mass=220)
    add(f"Shoulder_{side}_shaft", [(FACE + 2, FACE + 2 + SHAFT_34, "add", C(SH, 2.5, 24))], "envelope", "sh_rotor", mass=0)
    add(f"Hand_{side}_shaft", [(FACE + 2, FACE + 2 + SHAFT_39, "add", C(HA, 2.5, 24))], "envelope", "hand_rotor", mass=0)
    add(f"Pitch_{side}_shaft", [(FACE + 2, FACE + 2 + SHAFT_34, "add", C(PM, 2.5, 24))], "envelope", "pitch_rotor", mass=0)
    add(f"Shoulder_{side}_pinion_12T", [(SG0, SG1, "add", gear_poly(12, .8, SH, towards(SH, cg) + 90 + 180 / 12, 2.5, 0.3))],
        "envelope", "sh_rotor", mass=1.5)
    add(f"Pitch_{side}_pinion_15T", [(PG0, PG1, "add", gear_poly(15, .8, PM, towards(PM, cg) + 90 + 180 / 15, 2.5, 0.5))],
        "envelope", "pitch_rotor", mass=2.0)
    add(f"Hand_{side}_pulley_14T", [(HP0, HP1, "add", place(p14, HA, 0).difference(C(HA, 2.5, 24)))],
        "envelope", "hand_rotor", mass=3)
    add(f"Hand_belt_GT2_218mm_{side}", [(HP0, HP1, "add", BELT)], "bought", "hand", mass=1.5)
    # 88T on the hand tube: bonded (Loctite 638), Ø5.8 bore over 9 mm incl. the outboard hub
    add(f"Hand_pulley_88T_belt_{side}", [(HP0, HP1, "add", place(pHG, cg, 0)), (HP1, HP1 + 3.0, "add", C(cg, 7.0)),
                                         (HP0, HP1 + 3.0, "cut", C(cg, 2.9, 32))], "envelope", "hand", mass=None)
    add(f"Pitch_gear_103T_{side}", [(PG0, PG1, "add", place(involute_gear_x(103, .8, -0.5), cg, towards(cg, PM) + 90)),
                                     (55.9, PG0, "add", C(cg, 5.0)),
                                     (55.9, 58.45, "cut", C(cg, 2.02, 32)), (58.45, PG1, "cut", C(cg, 3.1, 32))],
        "envelope", "pitch", mass=None)
    add(f"Shoulder_gear_109T_{side}", [(SG0, SG1, "add", place(involute_gear_x(109, .8, -0.3), cg, towards(cg, SH) + 90)),
                                        (SL0, SL1, "add", C(cg, 7.5, 64)), (SL1, CO1, "add", C(cg, 8.2, 64)),
                                        (SL0, 73.55, "cut", C(cg, 3.1, 32)), (73.55, 76.55, "cut", C(cg, 5.45, 48)),
                                        (76.55, CO1, "cut", C(cg, 5.05, 48)), (80.0, 81.0, "cut", box(-0.5, 5.0, 0.5, 8.3))],
        "envelope", "shoulder", mass=None)
    add(f"M3x3_set_screw_sleeve_{side}", [(80.0, 81.0, "add", box(-0.5, 5.1, 0.5, 8.1))], "bought", "shoulder", mass=0.2)
    add(f"Side_bearing_plate_{side}", [(SP0, SP1, "add", C(cg, 56.0, 128)), (SP1, SPB, "add", C(cg, 14.5, 64)),
                                        (SP0, BR0, "cut", C(cg, 10.0, 64)), (BR0, SPB, "cut", C(cg, 12.0, 64)),
                                        (SP0, SP1, "cut", unary_union([C(p, 1.7, 16) for p in PILLARS])),
                                        (SP0, SP1, "cut", SHAFT_CLR)],
        "printed", "frame", density=0.992)
    add(f"Bearing_6802ZZ_side_{side}", [(BR0, BR1, "add", C(cg, 12.0, 64).difference(C(cg, 7.5, 64)))],
        "bought", "bearing", mass=7.0)
    add(f"Drive_bulkhead_{side}", bulkhead(main), "printed", "frame", density=0.992)

    def bh(name, c, L=6.0, m=0.5):
        add(name, [(PL1 - L, PL1, "add", C(c, 1.5, 16)), (PL1, PL1 + 1.65, "add", C(c, 2.85, 16))], "bought", "screw", mass=m)

    def csk(name, c):
        add(name, [(PL1 - 6.0, PL1 - 1.65, "add", C(c, 1.5, 16)), (PL1 - 1.65, PL1, "add", C(c, 3.0, 16))],
            "bought", "screw", mass=0.4)
    for k in ("shoulder", "hand", "pitch"):
        _, bhs, csks = SCREWS[k]
        for i, p in enumerate(bhs):
            bh(f"M3x6_bh_{k}_motor_{side}{i}", p)
        for i, p in enumerate(csks):
            csk(f"M3x6_csk_{k}_motor_{side}{i}", p)
    for i, p in enumerate(TAB_SCREWS):
        bh(f"M3x8_bh_rail_tab_{side}{i}", p, 8.0, 0.6)
    for i, p in enumerate(PILLARS):
        add(f"M3x10_sh_pillar_{side}{i}", [(SP1, SP1 + 3.0, "add", C(p, 2.75, 16)), (SP1 - 10.0, SP1, "add", C(p, 1.5, 16))],
            "bought", "screw", mass=0.9)
    if main:
        add("Main_motor_39mm", [(MFACE - L_LONG, MFACE, "add", sq(MN)), (MFACE, MFACE + 2.0, "add", C(MN, 11.0))],
            "bought", "main", mass=270)
        add("Main_motor_shaft", [(MFACE + 2.0, MFACE + 2.0 + SHAFT_39, "add", C(MN, 2.5, 24))], "envelope", "main", mass=0)
        add("Main_coupler_5-5_D14L25", [(CPL0, CPL1, "add", C(MN, CPL_R, 48).difference(C(MN, 2.5, 24)))],
            "bought", "main", mass=10)
        add("Main_extension_rod_5x21.7", [(ROD0, HP1, "add", C(MN, 2.5, 24))], "bought", "main", mass=3.4)
        add("Main_pinion_13T_m2", [(59.5, 65.5, "add", gear_poly(13, 2.0, MN, towards(MN, cg) + 90 + 180 / 13 + MAIN_EXTRA, 2.5))],
            "envelope", "main", mass=10)
        add("Bearing_MR105ZZ_main", [(55.0, 59.0, "add", C(MN, 5.0, 32).difference(C(MN, 2.5, 24)))], "bought", "bearing", mass=1.2)
        lower = [(MN[0] - 15.5, MN[1] - 15.5), (MN[0] + 15.5, MN[1] - 15.5)]
        plate = box(25.9, MN[1] - 15.5 - 3.5, 68.0, 1.0)
        b0, b1 = MFACE, MFACE + 2.5
        add("Main_motor_bracket", [(b0, b1, "add", plate), (b1, FACE, "add", box(54.0, -9.0, 66.0, 0.5)),
                                   (b0, b1, "cut", unary_union([C(MN, 11.3), C(MN, 2.9)])),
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
REAR_OLD = [f"{k}_rear_{s}{h}" for k in ("Plate_standoff", "M3x12_plate_screw") for s in "RL" for h in ("hi", "lo")]
cmds.append(dict(command="solid.remove", params=dict(bodies=REMOVE + REAR_OLD)))
for side in ("R", "L"):
    B = build(side)
    for name, d in B.items():
        feats = d["features"] if side == "R" else mirror_feats(d["features"])
        vol = 0.0
        com = np.zeros(3)
        SL = slabs(feats)
        assert connected(SL), f"{name} is not one connected solid"
        for k, (x0, x1, g) in enumerate(SL):
            g = g.simplify(0.002)
            skn += 1
            sk = f"V3_{name}_{k}"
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
                                                               name=f"V3_{name}_{k}_x"))]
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
# ---------------------------------------------------------------- rear rack plate: ears, inserts, y-axis screws
def ycyl(base, r, h, op, body=None, targets=None, name=None):
    p = dict(base=[round(v, 4) for v in base], axis="Y", radius=r, height=h, operation=op, name=name)
    if body: p["body_name"] = body
    if targets: p["targets"] = targets
    return dict(command="solid.cylinder", params=p)
for side, sx in (("R", 1), ("L", -1)):
    x0, x1 = (EAR["x0"], EAR["x1"]) if sx > 0 else (-EAR["x1"], -EAR["x0"])
    cmds.append(dict(command="solid.box", params=dict(corner=[x0, -23.85, EAR["z0"]], length=x1 - x0, width=3.68,
                     height=EAR["z1"] - EAR["z0"], operation="join", targets=["Rail_plate_rear_rack"], name=f"Rack_ear_{side}")))
    for i, (lx, lz, lr) in enumerate(LOBE):
        cmds.append(ycyl([sx * lx, -23.85, lz], lr, 3.68, "join", targets=["Rail_plate_rear_rack"], name=f"Rack_lobe_{side}{i}"))
    bx0, bx1 = sorted((sx * LOBE[1][0], sx * LOBE[0][0]))
    cmds.append(dict(command="solid.box", params=dict(corner=[bx0, -23.85, -60.5], length=bx1 - bx0, width=3.68, height=6.0,
                     operation="join", targets=["Rail_plate_rear_rack"], name=f"Rack_lobe_web_{side}")))
    cmds.append(ycyl([sx * 16.0, 20.17, -36.0], 1.6, 3.68, "cut", targets=["Rail_plate_front_roller_tracks"], name=f"Front_plate_hole_hi_{side}"))
    for k, (x, z) in RACK_SCREWS.items():
        x *= sx
        cmds += [ycyl([x, -23.85, z], 2.1, 3.0, "cut", targets=["Rail_plate_rear_rack"], name=f"Rack_insert_hole_{k}_{side}"),
                 ycyl([x, LUG_Y0, z], 1.7, LUG_Y1 - LUG_Y0, "cut", targets=[f"Drive_bulkhead_{side}"], name=f"Rack_lug_hole_{k}_{side}"),
                 ycyl([x, -23.85, z], 2.1, 3.0, "new", body=f"M3_insert_rack_{k}_{side}", name=f"M3_insert_rack_{k}_{side}"),
                 ycyl([x, -23.85, z], 1.5, 3.0, "cut", targets=[f"M3_insert_rack_{k}_{side}"], name=f"M3_insert_rack_{k}_{side}_bore"),
                 ycyl([x, LUG_Y0 - 1.65, z], 2.85, 1.65, "new", body=f"M3x6_bh_rack_{k}_{side}", name=f"M3x6_bh_rack_{k}_{side}"),
                 ycyl([x, LUG_Y0, z], 1.5, 6.0, "join", targets=[f"M3x6_bh_rack_{k}_{side}"], name=f"M3x6_bh_rack_{k}_{side}_shank")]
        meta.append(dict(body=f"M3_insert_rack_{k}_{side}", side=side, role="bought", color="screw", density=None, mass=0.3,
                         volume=math.pi * (2.1 ** 2 - 1.5 ** 2) * 3.0, com=[x, -22.35, z], bbox=None))
        meta.append(dict(body=f"M3x6_bh_rack_{k}_{side}", side=side, role="bought", color="screw", density=None, mass=0.5,
                         volume=math.pi * (2.85 ** 2 * 1.65 + 1.5 ** 2 * 6), com=[x, -25.0, z], bbox=None))
# front plate: the upper standoff/screw pair moves below the main motor onto the driver boards' upper edge
cmds.append(dict(command="solid.move", params=dict(bodies=[f"{k}_front_{s}hi" for k in ("Plate_standoff", "M3x12_plate_screw") for s in "RL"],
                                                   translate=[0, 0, -24.0], name="Front_plate_hi_screws_down_24")))
print("checks:")
for k, v in CHECKS.items():
    print(f"  {k:45s} {v}")
assert all(v[2] for v in CHECKS.values() if len(v) == 3 and isinstance(v[2], bool)), "clearance check failed"
json.dump(cmds, open(OUT + ".json", "w"))
json.dump(meta, open(OUT + "_meta.json", "w"), indent=1)
print(len(meta), "bodies,", len(cmds), "commands,", skn, "slabs")
for m in meta:
    if m["side"] == "R":
        print(f'{m["body"]:36s} {m["volume"]:10.1f}  com {np.round(m["com"], 2) if m["com"] else None}')
