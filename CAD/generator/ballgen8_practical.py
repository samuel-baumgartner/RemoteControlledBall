"""Parametric generator for Ball_v8.FCStd, copied from ballgen6. The pole adapters are the v2
printed-shell seats: they pop into the 24x5 pocket and hold the 608 that is actually used.
The weight shift is the weight-shift motor
itself, orbiting the ball centre in a cradle that turns on a stub from the battery bay (swing from -swing_max_neg
to +swing_max). Layout "A": the motor lies along y and its spur pinion rolls round a fixed sun gear on the stub's
end; layout "A2": the motor stands and a bevel pinion rolls round a fixed bevel gear. The battery stands upright
in the middle, optional 5 CHF ballast sits in a tube under the main motor, end-stop heads on the frame
take the cradle's hard stops.

Every generated part reads its dimensions from the document's `Params` VarSet
on each recompute, so changing a parameter updates the geometry.
"""
import math
import hashlib
import FreeCAD as App
import Part

V = App.Vector
with open(__file__, "rb") as _generator_source:
    _GENERATOR_REVISION = hashlib.sha256(_generator_source.read()).hexdigest()
_CACHE_SCHEMA = 1
SOCKET_PHASE = 0.0   # tooth phase of the arm socket relative to the coupler's InvoluteGear profile
# used when the document's Params lack them
DEFAULTS = dict(switch_pin_pitch=6.5, switch_pin_spacing=4.5, switch_leg_clear=0.5, switch_joint_room=1.6,
                switch_rib=3.2, switch_bay=6.0, swing_overshoot=1.5, ws_switch_tilt=0.0, ws_side_bottom=0.0,
                arm_pack=0, arm_gear_teeth=0, arm_pinion_teeth=15, arm_module=1.0, arm_gear_width=6.0,
                arm_gear_gap=2.6, arm_motor_x=20.5, arm_axis_y=4.5, arm_axis_z=-44.78, arm_pinion_phase=0.0,
                arm_shaft_end=97.7, arm_internal=0)


class P:
    def __init__(self, vs):
        self.__dict__["_vs"] = vs

    def __getattr__(self, k):
        if k == "swing":
            motion=self._vs.Document.getObject("Motion")
            if motion is not None and hasattr(motion,"swing"):
                return motion.swing.Value
        if k in DEFAULTS and not hasattr(self._vs, k):
            return DEFAULTS[k]
        v = getattr(self._vs, k)
        return v.Value if hasattr(v, "Value") else v


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def fuse(shapes):
    shapes = [s for s in shapes if s is not None and not s.isNull()]
    if len(shapes) == 1:
        return shapes[0]
    vols = [x.Volume for x in shapes]
    big = max(vols)
    s = shapes[0].fuse(shapes[1:]).removeSplitter()
    if s.Volume < big - 0.01:
        order = [x.copy() for _, x in sorted(zip(vols, shapes), key=lambda q: -q[0])]
        s = order[0]
        for x in order[1:]:
            s = s.fuse(x)
        s = s.removeSplitter()
        if s.Volume < 0.95 * big:
            raise RuntimeError(f"fuse lost volume: {s.Volume:.1f} < largest input {big:.1f}")
    return s


def prism(pts_2d, plane, a0, a1):
    """Extrude a polygon. plane 'xz': pts are (x, z), extruded along y from a0 to a1, etc."""
    if plane == "xz":
        pts = [V(p[0], a0, p[1]) for p in pts_2d]; d = V(0, a1 - a0, 0)
    elif plane == "yz":
        pts = [V(a0, p[0], p[1]) for p in pts_2d]; d = V(a1 - a0, 0, 0)
    else:
        pts = [V(p[0], p[1], a0) for p in pts_2d]; d = V(0, 0, a1 - a0)
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(d)


def sector(r0, r1, a0, a1, x0, x1):
    """Annular sector around the x axis; angles in degrees measured from +y towards +z."""
    ring = Part.makeCylinder(r1, x1 - x0, V(x0, 0, 0), V(1, 0, 0)).cut(Part.makeCylinder(r0, x1 - x0, V(x0, 0, 0), V(1, 0, 0)))
    big = 3 * r1
    pts = [(0, 0)]
    n = max(2, int(abs(a1 - a0) / 10) + 2)
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((big * math.cos(a), big * math.sin(a)))
    wedge = prism(pts, "yz", x0 - 1, x1 + 1)
    return ring.common(wedge)


def yz_point(r, a_deg):
    a = math.radians(a_deg)
    return r * math.cos(a), r * math.sin(a)


def rx(s, a_deg):
    """Rotate about the x axis (the axle); positive turns -y downwards."""
    if a_deg:
        s = s.copy()
        s.rotate(V(0, 0, 0), V(1, 0, 0), a_deg)
    return s


def main_roof_z(p, y):
    """World z of the tilted main-motor holder's roof top at world y."""
    a = math.radians(p.main_tilt)
    return (frame_refs(p)["main_top"] + y * math.sin(a)) / math.cos(a)


# ---------------------------------------------------------------- side cap clip
# Skirt segments on the cap (degrees from +y towards +z): clear of the connector slit on top and of the XT60
# cradle on the right holder's +y flank.
CLIP_SEGMENTS = ((44.0, 72.0), (110.0, 305.0))
CLIP_ARM_ANGLE = 32.5
CLIP_ROOT_ANGLE = 6.0


def holder_end(p):
    return p.side_stepper_position + p.motor_length + p.motor_clearance


def wedge(a0, a1, x0, x1, r):
    """Prism around the x axis covering the angles a0..a1 (degrees from +y towards +z) out to radius r."""
    pts = [(0, 0)]
    n = max(2, int(abs(a1 - a0) / 10) + 2)
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return prism(pts, "yz", x0, x1)


def clip_x(p):
    """Right side, world x: skirt free edge, arm band top, circumferential slit top, hook ramp start, hook tip
    (the retaining face starts there)."""
    he = holder_end(p)
    x_edge = he - p.clip_length
    xg = x_edge + 1.4 + 0.8
    return x_edge, he - 2.6, he - 2.0, xg - 0.8, xg


def clip_hooks(p, a0, a1, grow=0.0):
    """Ridge on the arm insides: 45 deg lead-in towards the free edge (it faces the bed in print), a steeper
    retaining face towards the cap disc."""
    R, cf, hd = p.side_holder_radius, p.clip_fit, p.clip_hook_depth
    x_edge, xa, xs, x0, xt = clip_x(p)
    rt = R + cf - hd - grow
    k = math.tan(math.radians(p.clip_hook_angle))
    xr = xt + 0.3 + grow
    pts = [(x0 - grow, R + cf + 0.05), (xt - grow, rt), (xr, rt), (xr + (R + cf + 0.05 - rt) * k, R + cf + 0.05)]
    if grow:
        pts = [(pts[0][0] - 0.5, R + cf + 0.5)] + pts + [(pts[-1][0] + 0.5 * k, R + cf + 0.5)]
    ring = Part.Face(Part.makePolygon([V(x, r, 0) for x, r in pts] + [V(pts[0][0], pts[0][1], 0)])).revolve(V(0, 0, 0), V(1, 0, 0), 360)
    return ring.common(wedge(a0, a1, x_edge - 2, xr + 3, 3 * R))


def cap_clip(p, sx):
    """Not used. The v2 side cap was thin snap arms into a groove in the holder. That groove is a closed
    hole, so the support stays in it, and the arms are too thin to hold. The cap is a plain disc."""
    return Part.makeSphere(0.01, V(0, 0, 200))
    he = holder_end(p); R, cf, t = p.side_holder_radius, p.clip_fit, p.clip_thickness
    x_edge, xa, xs, x0, xt = clip_x(p)
    ri, ro = R + cf, R + cf + t
    parts, cuts = [], []
    for a0, a1 in CLIP_SEGMENTS:
        parts += [sector(ri, ro, a0, a1, x_edge, he + 0.01), sector(R - 1.0, ro, a0, a1, he, he + p.side_cap_thickness)]
        n = max(1, int(round((a1 - a0) / CLIP_ARM_ANGLE)))
        da = (a1 - a0) / n
        gap = math.degrees(p.clip_slit / ro)
        for i in range(n):
            b0, b1 = a0 + i * da, a0 + (i + 1) * da
            cuts.append(sector(ri - 1, ro + 1, b0 + CLIP_ROOT_ANGLE, b1 + 0.01, xa, xs))
            if i + 1 < n:
                cuts.append(sector(ri - 1, ro + 1, b1 - gap, b1, x_edge - 1, xs))
            parts.append(clip_hooks(p, b0 + CLIP_ROOT_ANGLE, b1 - gap))
    w = 8.1 + p.motor_clearance - cf
    s = fuse(parts).cut(fuse(cuts)).fuse(box(he - 2.0, he + 0.01, -w, w, 21.15 + p.motor_clearance + 0.5, R))
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def clip_groove(p, sx):
    """Not used. The holder end is not slotted. A groove there is the closed hole the v2 cap snapped into."""
    return Part.makeSphere(0.01, V(0, 0, 200))
    he = holder_end(p); R = p.side_holder_radius
    x_edge = clip_x(p)[0]
    c = 0.8
    ch = Part.Face(Part.makePolygon([V(he - c, R + 0.01, 0), V(he + 0.1, R - c - 0.1, 0), V(he + 0.1, R + 1, 0),
                                     V(he - c, R + 1, 0), V(he - c, R + 0.01, 0)])).revolve(V(0, 0, 0), V(1, 0, 0), 360)
    parts = []
    for a0, a1 in CLIP_SEGMENTS:
        parts += [clip_hooks(p, a0 - 2, a1 + 2, grow=p.clip_groove_fit), ch.common(wedge(a0, a1, x_edge - 3, he + 3, 3 * R))]
    s = fuse(parts)
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


# ---------------------------------------------------------------- main motor snap latch
def main_geom(p):
    mr, c, w = p.main_motor_radius, p.motor_clearance, p.motor_wall
    zi = 21.15 + c
    yo = -mr - 21.15
    return mr, c, w, zi, zi + w, yo, yo - c - w


def main_latch_cuts(p):
    """Motor slides in from -y: flexing tongues in the top and bottom walls, connector slit in the top wall."""
    mr, c, w, zi, zo, yo, yedge = main_geom(p)
    xc = p.main_latch_x; tw = p.latch_tongue_width; sl = p.latch_slit
    x0, x1 = xc - tw / 2, xc + tw / 2
    y0, y1 = yedge - 1, yedge + p.latch_length
    t = p.latch_tongue_thickness
    parts = []
    for s in (1, -1):
        za, zb = sorted((s * (zi - 0.1), s * (zo + 0.1)))
        parts.append(box(x0 - sl, x0, y0, y1, za, zb))
        parts.append(box(x1, x1 + sl, y0, y1, za, zb))
        ta, tb = sorted((s * (zi + t), s * (zo + 0.1)))
        parts.append(box(x0, x1, y0, y1, ta, tb))
    xm = p.main_motor_front_x - p.motor_length
    # The connector stands on the motor's top face and is taller than the body. The slot
    # only clears the body, so the connector needs its own channel for the whole slide.
    conn_top = 21.15 + 8.0 + c
    parts.append(box(xm - c, xm + 9.4 + c, -150, -mr + 8.1 + c, zi - 0.1, conn_top))
    return fuse(parts)


def main_latch_hooks(p):
    mr, c, w, zi, zo, yo, yedge = main_geom(p)
    xc = p.main_latch_x; tw = p.latch_tongue_width
    x0, x1 = xc - tw / 2 + 0.5, xc + tw / 2 - 0.5
    h = p.latch_hook_depth
    # Stay outside the motor body. The tongue catches the face; it does not bury itself in the motor.
    yc = yo - c - 0.5
    ya = max(yc - 3.5, yedge + 0.05)
    parts = [prism([(yc, s * (zi + 0.05)), (yc, s * (zi - h)), (ya, s * (zi + 0.05))], "yz", x0, x1) for s in (1, -1)]
    return fuse(parts)


# ---------------------------------------------------------------- webs
def rounded_plate(x0, x1, y0, y1, z0, z1, r, axis="z"):
    b = box(x0, x1, y0, y1, z0, z1)
    d = {"z": V(0, 0, 1), "y": V(0, 1, 0), "x": V(1, 0, 0)}[axis]
    edges = [e for e in b.Edges if abs(abs((e.Vertexes[1].Point - e.Vertexes[0].Point).normalize().dot(d)) - 1) < 1e-6]
    try:
        return b.makeFillet(r, edges)
    except Exception:
        return b


def web_main(p):
    x0 = p.main_motor_front_x - p.motor_length - p.motor_clearance - p.motor_back_wall + 1.45
    x1 = p.main_motor_front_x - 0.4
    y0 = -(p.main_motor_radius - 21.15 - p.motor_clearance - p.motor_wall) - 2.05
    t = p.web_thickness / 2
    return rounded_plate(x0, x1, y0, -1.85, -t, t, 3.0)


def ry(s, a_deg):
    """Turn about the y axis (the weight-shift shaft) by the swing angle: positive swings the arm towards +x."""
    if a_deg:
        s = s.copy()
        s.rotate(V(0, 0, 0), V(0, 1, 0), -a_deg)
    return s


# ---------------------------------------------------------------- weight-shift drive: the motor orbits the axle
# Layout "A": the motor lies along y under the axle (shaft +y) in a cradle that turns on a stub from the battery
# bay; a spur pinion on its shaft rolls round a fixed sun gear on the stub's front end. Layout "A2": the motor
# stands under the stub (shaft up) and a bevel pinion rolls round a fixed bevel gear on the stub end.
def bevel(p):
    return str(p.ws_layout) == "A2"


def swing_neg(p):
    """Swing limit towards -x (positive number)."""
    return p.swing_max_neg if hasattr(p._vs, "swing_max_neg") else p.swing_max


def ws_geom(p):
    """Motor and cradle at swing 0. Cradle inner/outer half width hi/ho, stub radius rs, hub bore rb and outer
    radius rh, plate thickness tp, motor back y0 and front y1. A: motor axis depth d, face y yf, pinion teeth y
    range gy0..gy1. A2: motor centre y yc, face z zf, bevel gear / pinion pitch radii Rg / rp, the gear's big end
    y ygb (the pinion's big end is at z = -Rg)."""
    c, t, tp = p.motor_clearance, p.ws_side_wall, p.ws_plate
    rs = p.ws_stub_radius
    hi = 21.15 + c
    y0 = p.ws_motor_y0
    g = dict(c=c, t=t, tp=tp, rs=rs, rb=rs + p.ws_stub_fit, rh=rs + p.ws_stub_fit + p.ws_hub_wall, hi=hi,
             ho=hi + t, y0=y0)
    if bevel(p):
        zg, zp, m = int(p.ws_bevel_gear_teeth), int(p.ws_bevel_pinion_teeth), p.ws_module
        Rg, rp = m * zg / 2, m * zp / 2
        yc = y0 + 21.15
        g.update(y1=y0 + 42.3, zg=zg, zp=zp, Rg=Rg, rp=rp, yc=yc, zf=-Rg - 3.5 - tp, ygb=yc - rp)
    else:
        yf = y0 + p.motor_length
        gy0 = yf + tp + 0.5
        g.update(y1=yf, d=p.ws_depth, yf=yf, gy0=gy0, gy1=gy0 + p.ws_gear_width, zs=int(p.ws_sun_teeth))
    return g


def involute_gear_face(z, m, phase_deg, y):
    """Spur gear outline in the x-z plane at y (axis y), a tooth centred at phase_deg from +x towards -z."""
    al = math.radians(20)
    rp = m * z / 2; rb = rp * math.cos(al); ra = rp + m; rf = rp - 1.25 * m
    inv = lambda a: math.tan(a) - a
    half = lambda r: math.pi / (2 * z) + inv(al) - inv(math.acos(min(1.0, rb / r)))
    rs = [max(rb, rf) + (ra - max(rb, rf)) * i / 8 for i in range(9)]
    pts = []
    for k in range(z):
        c = math.radians(phase_deg) + 2 * math.pi * k / z
        side = [(r, c - half(r)) for r in rs]
        if rf < rb:
            side = [(rf, c - half(rb))] + side
        other = [(r, c + half(r)) for r, _ in reversed(side)]
        tip = [(ra, c - half(ra) + (2 * half(ra)) * i / 4) for i in range(1, 4)]
        pts += side + tip + other
    poly = [V(r * math.cos(a), y, -r * math.sin(a)) for r, a in pts]
    return Part.Face(Part.makePolygon(poly + [poly[0]]))


def gear_y0(p):
    """Back face of the fixed gear: the stub's shoulder."""
    g = ws_geom(p)
    return g["ygb"] - p.ws_bevel_back if bevel(p) else g["gy0"]


def d_section_cyl(r, y0, y1, f=0.0):
    """Cylinder along y with a flat at x = -r cos45 (the frame prints x-up: the flat bridges instead of hanging),
    grown by f."""
    c = Part.makeCylinder(r + f, y1 - y0, V(0, y0, 0), V(0, 1, 0))
    return c.cut(box(-50, -r * math.sqrt(0.5) - f, y0 - 1, y1 + 1, -50, 50))


def stub(p):
    """Axle stub rooted in the bay's front wall: round where the cradle hub turns, a D key for the fixed gear
    beyond the shoulder. The key stops just short of the gear's closed front web, so the gear is trapped
    between the shoulder and that web. Press the gear on."""
    B = bay_geom(p)
    ys = gear_y0(p)
    w = p.ws_gear_width if not bevel(p) else p.ws_bevel_back + p.ws_bevel_face * 0.5
    ye = ys + w - 1.65
    return fuse([d_section_cyl(p.ws_stub_radius, B["yo1"] - 1.0, ys), d_section_cyl(p.ws_key_radius, ys - 0.01, ye)])


def fixed_gear_bore(p, y0, y1):
    """Blind D bore for the stub key. The front web is closed, so the key cannot walk out through it."""
    return d_section_cyl(p.ws_key_radius, y0 - 1, y1 - 1.5, 0.08)


def bevel_gear0(z, m, mate, F, back, phase, rhub=None):
    """Straight bevel gear (90 deg shafts) on the +y axis with its pitch apex at the origin: teeth from the big end
    (pitch radius m*z/2 in the plane y = -m*mate/2) towards the apex over the face width F (every section scaled
    towards the apex), a body `back` thick behind the big end."""
    yb = -m * mate / 2
    L = math.hypot(m * z / 2, yb)
    k = (L - F) / L
    w0 = involute_gear_face(z, m, phase, yb).OuterWire
    w1 = involute_gear_face(z, m * k, phase, yb * k).OuterWire
    teeth = Part.makeLoft([w0, w1], True, True)
    rr = m * z / 2 - 1.25 * m if rhub is None else rhub
    body = Part.makeCylinder(rr, back + 0.01, V(0, yb - back, 0), V(0, 1, 0))
    return fuse([teeth, body])


def fixed_gear(p):
    """The gear the motor rolls round, pressed onto the stub's D key until the key meets the closed front web.
    A: spur sun gear; A2: bevel gear. Prints back face down."""
    g = ws_geom(p)
    if bevel(p):
        s = bevel_gear0(g["zg"], p.ws_module, g["zp"], p.ws_bevel_face, p.ws_bevel_back, p.ws_sun_phase)
        s.translate(V(0, g["yc"], 0))
        y0 = gear_y0(p)
        return s.cut(fixed_gear_bore(p, y0, y0 + p.ws_bevel_back + p.ws_bevel_face * 0.5))
    gy0, gy1 = g["gy0"], g["gy1"]
    s = involute_gear_face(g["zs"], p.ws_module, p.ws_sun_phase, gy0).makeOffset2D(-p.gear_backlash / 4, 0)
    s = s.extrude(V(0, gy1 - gy0, 0))
    return s.cut(fixed_gear_bore(p, gy0, gy1))


def pinion_self(p):
    """Pinion turn relative to the cradle for the current swing (it rolls round the fixed gear)."""
    g = ws_geom(p)
    return p.swing * (g["zg"] / g["zp"] if bevel(p) else g["zs"] / p.ws_gear_teeth)


def bevel_pinion0(p):
    """A2 bevel pinion at swing 0 on the motor shaft (axis z at y = yc), with a hub down to the cradle plate."""
    g = ws_geom(p)
    s = bevel_gear0(g["zp"], p.ws_module, g["zg"], p.ws_bevel_face, 3.0, p.ws_gear_phase - pinion_self(p),
                    rhub=g["rp"] - 1.25 * p.ws_module)
    s.rotate(V(0, 0, 0), V(1, 0, 0), 90)
    s.translate(V(0, g["yc"], 0))
    return s


def ws_bore(p):
    """Pinion bore on the motor's D shaft."""
    g = ws_geom(p)
    if bevel(p):
        z0 = g["zf"] + g["tp"]
        s = d_bore(p, V(0, z0, 0), (0, 1, 0), g["Rg"] + 2, g["zf"])
        s.rotate(V(0, 0, 0), V(0, 1, 0), p.ws_gear_phase - pinion_self(p))
        s.rotate(V(0, 0, 0), V(1, 0, 0), 90)
        s.translate(V(0, g["yc"], 0))
    else:
        s = d_bore(p, V(0, g["gy0"] - 1, 0), (0, 1, 0), p.ws_gear_width + p.ws_hub_length + 2, g["yf"])
        s.rotate(V(0, 0, 0), V(0, 1, 0), 180.0 - pinion_self(p))
        s.translate(V(0, 0, -g["d"]))
    return ry(s, p.swing)


def ws_hub(p):
    """A: hub in front of the pinion teeth (more grip on the shaft). A2: the whole bevel pinion."""
    g = ws_geom(p)
    if bevel(p):
        return ry(bevel_pinion0(p), p.swing)
    s = Part.makeCylinder(p.ws_hub_radius, p.ws_hub_length + 0.2, V(0, g["gy1"] - 0.2, -g["d"]), V(0, 1, 0))
    pilot=Part.makeCylinder(1.25,p.ws_hub_radius+.5,V(0,g['gy1']+p.ws_hub_length/2,-g['d']),V(0,0,-1))
    pilot.rotate(V(0,0,-g['d']),V(0,1,0),-pinion_self(p))
    return ry(s.cut(pilot), p.swing)


def chamfer_edges(b, k, axis):
    d = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[axis]
    e = [e for e in b.Edges if abs(abs((e.Vertexes[1].Point - e.Vertexes[0].Point).normalize().dot(d)) - 1) < 1e-6]
    return b.makeChamfer(k, e)


def motor_model0(p):
    """NEMA17 at swing 0 (body with 4.5 mm corner chamfers, boss, cut shaft, connector) for sweeps and checks."""
    g = ws_geom(p); L, sl = p.motor_length, p.ws_shaft_length
    if bevel(p):
        yc, zf = g["yc"], g["zf"]
        return fuse([chamfer_edges(box(-21.15, 21.15, yc - 21.15, yc + 21.15, zf - L, zf), 4.5, "z"),
                     Part.makeCylinder(11, 2.5, V(0, yc, zf), V(0, 0, 1)),
                     Part.makeCylinder(2.5, sl, V(0, yc, zf), V(0, 0, 1)),
                     box(21.1, 29.15, yc - 8.1, yc + 8.1, zf - L, zf - L + 9.4)])
    d, y0, yf = g["d"], g["y0"], g["yf"]
    return fuse([chamfer_edges(box(-21.15, 21.15, y0, yf, -d - 21.15, -d + 21.15), 4.5, "y"),
                 Part.makeCylinder(11, 2.5, V(0, yf, -d), V(0, 1, 0)),
                 Part.makeCylinder(2.5, sl, V(0, yf, -d), V(0, 1, 0)),
                 box(-8.1, 8.1, y0, y0 + 9.4, -d - 29.15, -d - 21.1)])


# ---------------------------------------------------------------- battery bay (fixed, frame), standing upright
def bay_geom(p):
    """Battery standing upright behind the cradle (length along z, width along x, thickness along y), slid in from
    below; its back cuts into the spine. Cavity half x, y and z range, outer box; the front wall is thicker (the
    stub is rooted in it). The skirt under the pack stops where the front-bottom corner would leave the shell."""
    f, w = p.battery_fit, p.bay_wall
    xb = p.battery_width / 2 + f
    y0, y1 = p.battery_y0 - f, p.battery_y0 + p.battery_height + f
    z0, z1 = p.battery_z0 - f, p.battery_z0 + p.battery_length + f
    zo0, zo1 = z0 - 3.0, z1 + w
    r = p.inner_ball_radius - p.rotation_gap
    reach = r * r - (xb + w) ** 2 - y1 ** 2
    if reach > 0:
        zo0 = max(zo0, -math.sqrt(reach))
    return dict(f=f, w=w, xb=xb, xo=xb + w, y0=y0, y1=y1, z0=z0, z1=z1, yo0=y0 - w, yo1=y1 + p.ws_front_wall,
                zo0=zo0, zo1=zo1)


def bay_box(p):
    """Sleeve around the pack. While the sleeve still crosses the axle, it is one box and its front wall roots
    the stub. A pack whose top is below the axle keeps that root as its own plate, tied to the sleeve; the deep
    front lip is only one wall thick so its bottom corner stays inside the shell. The frame prints x-up, and this
    lip is a horizontal edge in that orientation, same as the rest of the bay."""
    B = bay_geom(p)
    full = box(-B["xo"], B["xo"], B["yo0"], B["yo1"], B["zo0"], B["zo1"])
    if B["zo0"] < -4 and B["zo1"] > 4:
        return full
    sleeve = box(-B["xo"], B["xo"], B["yo0"], B["y1"], B["zo0"], B["zo1"])
    r = p.inner_ball_radius - p.rotation_gap
    y_lip = min(B["y1"] + B["w"], B["yo1"])
    reach = r * r - B["xo"] ** 2 - y_lip ** 2
    zo_lip = max(B["zo0"], -math.sqrt(reach)) if reach > 0 else B["z0"]
    lip = box(-B["xo"], B["xo"], B["y1"] - 0.2, y_lip, zo_lip, B["zo1"])
    root = box(-B["xo"], B["xo"], B["y1"] - 0.4, B["yo1"], min(B["zo1"], -6) - 0.5, max(B["zo1"], 6))
    return fuse([sleeve, lip, root])


def bay_web(p):
    """Plates tying the bay's sides to the side holders' back walls, clear of the cradle's sweep."""
    B = bay_geom(p)
    x1 = p.side_stepper_position - p.motor_clearance - p.motor_back_wall + 0.5
    return fuse([box(B["xo"] - 0.5, x1, B["yo0"], B["yo1"] - 0.01, -1.5, 1.5),
                 box(-x1, -B["xo"] + 0.5, B["yo0"], B["yo1"] - 0.01, -1.5, 1.5)])


def bay_cavity(p):
    """Battery cavity, open at the bottom; two slits free a tongue in the +x wall whose bump holds the battery."""
    B = bay_geom(p)
    tw, tl, sl = p.battery_tongue_width / 2, p.battery_tongue_length, 0.8
    ym = (B["y0"] + B["y1"]) / 2
    xa, xb = B["xb"] - 0.1, B["xo"] + 0.1
    return fuse([box(-B["xb"], B["xb"], B["y0"], B["y1"], B["zo0"] - 20, B["z1"]),
                 box(xa, xb, ym + tw, ym + tw + sl, B["zo0"] - 1, B["zo0"] + tl),
                 box(xa, xb, ym - tw - sl, ym - tw, B["zo0"] - 1, B["zo0"] + tl)])


def bay_snap(p):
    """Bump on the tongue tip under the battery: flat face against the battery's bottom, ramp below for the push-in."""
    B = bay_geom(p)
    tw = p.battery_tongue_width / 2
    ym = (B["y0"] + B["y1"]) / 2
    s = p.battery_snap; z = B["z0"] - 0.05
    return prism([(B["xb"] + 0.1, z), (B["xb"] - s, z), (B["xb"] - s, z - 0.6), (B["xb"] + 0.1, B["zo0"] + 0.2)], "xz",
                 ym - tw + 0.2, ym + tw - 0.2)


XT60_WALL = 1.5      # cradle walls and rear stop
XT60_FLOOR = 1.2     # cradle floor
XT60_HOOK = 0.7      # snap hook overlap on the housing's +x face
XT60_LIP = 1.0       # rear stop rim left beside the wire slot


def xt60_geom(p):
    """Battery XT60 male hanging in a cradle on the bay's -y wall: plug axis -z (solder cups up, the female plugs
    on from below), housing long side along x, open towards +x like the bay. Pocket x (floor, hook face, open
    end), y (outer, inner = bay side) and z (cradle bottom, housing rear) plus the housing's mating face zf."""
    B = bay_geom(p); W, T, f = p.xt60_width, p.xt60_thickness, p.xt60_fit
    xt = B["xo"]
    xh = xt - 0.2 - XT60_HOOK
    y1 = B["yo0"] - 0.2
    zr = p.xt60_z
    return dict(x0=xh - W - 2 * f, xh=xh, xt=xt, y0=y1 - T - 2 * f, y1=y1, yc=B["yo0"] + 0.5,
                zt=zr - p.xt60_hold, zr=zr, zf=zr - p.xt60_length)


def xt60_cradle(p):
    """Clip-in cradle for the battery's XT60 male, open towards +x (the top in print, so nothing needs support):
    press the housing in along -x and the outer wall flexes until its hook snaps over the housing. The rear stop
    on top takes the plugging force (open wire slot for the solder cups) and the front hangs out of the cradle so
    the female plugs on from below. The floor stands on a 45 deg wedge from the bay wall. Returns body, cuts, hook."""
    g = xt60_geom(p); t, h, lip = XT60_WALL, XT60_HOOK, XT60_LIP
    x0, xh, xt, y0, y1, yc, zr, zt = g["x0"], g["xh"], g["xt"], g["y0"], g["y1"], g["yc"], g["zr"], g["zt"]
    yo, zb, xf = y0 - t, zr + t, x0 - XT60_FLOOR
    body = fuse([box(xf, xt, yo, yc, zt, zb), prism([(xf, yo), (xf, yc), (xf - (yc - yo), yc)], "xy", zt, zb)])
    hook = prism([(xh, y0 - 0.01), (xh, y0 + h), (xh + 0.2, y0 + h), (xh + 0.2 + h, y0 - 0.01)], "xy", zt, zr - 2.3)
    cuts = [box(x0, xt + 1, y0, y1, zt - 1, zr),
            box(x0 + lip, xt + 1, y0 + lip, y1 - lip, zr - 0.01, zb + 1),
            box(x0 + 1.0, xt + 1, yo - 0.1, y0 + h + 0.1, zr - 1.5, zr - 0.7)]
    return body, fuse(cuts), hook


def xt60_model(p):
    """XT60 male in the cradle (housing with its two chamfered corners towards the bay, solder cups) and the mated
    female under it."""
    g = xt60_geom(p); W, T, f = p.xt60_width, p.xt60_thickness, p.xt60_fit
    xa, xb, ya, yb = g["x0"] + f, g["x0"] + f + W, g["y0"] + f, g["y0"] + f + T
    c = 2.0
    sec = [(xa, ya), (xb, ya), (xb, yb - c), (xb - c, yb), (xa + c, yb), (xa, yb - c)]
    xm, ym = (xa + xb) / 2, (ya + yb) / 2
    return fuse([prism(sec, "xy", g["zf"] - 6.5, g["zr"]),
                 box(xm - 6.0, xm + 6.0, ym - 2.8, ym + 2.8, g["zr"], g["zr"] + 8.0),
                 box(xm - 6.0, xm + 6.0, ym - 3.0, ym + 3.0, g["zf"] - 16.0, g["zf"] - 6.5)])


# ---------------------------------------------------------------- back ballast tube (fixed, frame)
def back_geom(p):
    """5 CHF coins stacked along x under the main motor holder, loaded from +x and closed by a plug."""
    r = p.coin_diameter / 2 + p.coin_fit
    ro = r + p.bay_wall
    x0 = p.back_x0
    xs = x0 + p.bay_wall
    x1 = xs + int(p.ballast_max) * p.coin_thickness + p.coin_fit + p.back_plug
    return dict(r=r, ro=ro, y=p.back_y, z=p.back_z, x0=x0, xs=xs, x1=x1)


def back_tube(p):
    """Tube with a flat closed -x end (in the x-up print it starts in mid-air and needs a support) and a web up into
    the main motor holder's bottom wall (the motor slot cutter trims it), clear of the latch tongue.
    Omitted while no coins are fitted, so the frame is not built around an empty coin stack."""
    if int(p.ballast_coins) <= 0:
        return None
    b = back_geom(p)
    y, z, ro = b["y"], b["z"], b["ro"]
    tube = Part.makeCylinder(ro, b["x1"] - b["x0"], V(b["x0"], y, z), V(1, 0, 0))
    web = box(b["x0"], b["x1"], y - 6.0, y + 6.0, z, -20.0)
    return fuse([tube, web])


def back_bore(p):
    if int(p.ballast_coins) <= 0:
        return None
    b = back_geom(p)
    return Part.makeCylinder(b["r"], b["x1"] - b["xs"] + 1.0, V(b["xs"], b["y"], b["z"]), V(1, 0, 0))


def ballast_model(p):
    b = back_geom(p); d, t = p.coin_diameter, p.coin_thickness
    n = int(p.ballast_coins)
    zc = b["z"] - p.coin_fit
    if n <= 0:
        return Part.makeSphere(0.01, V(b["xs"] + 1, b["y"], b["z"]))
    return Part.makeCompound([Part.makeCylinder(d / 2, t, V(b["xs"] + k * t, b["y"], zc), V(1, 0, 0)) for k in range(n)])


def back_plug(p):
    """Hollow cup behind the ballast stack up to the tube mouth (open end against the coins), held by three crush
    ribs. Print closed end down. Nothing while no coins are fitted."""
    b = back_geom(p); n = int(p.ballast_coins)
    if n <= 0:
        return Part.makeSphere(0.01, V(0, 0, 200))
    stack = n * p.coin_thickness
    x0 = b["xs"] + stack + 0.2
    L = b["x1"] - x0
    r, w = b["r"] - 0.15, 1.2
    parts = [Part.makeCylinder(r, L, V(x0, b["y"], b["z"]), V(1, 0, 0))]
    for k in range(3):
        a = math.radians(90 + 120 * k)
        cy, cz = b["y"] + r * math.cos(a), b["z"] + r * math.sin(a)
        parts.append(Part.makeCylinder(0.6, L - 1.0, V(x0 + 1.0, cy, cz), V(1, 0, 0)))
    return fuse(parts).cut(Part.makeCylinder(r - w, L - w + 0.01, V(x0 - 0.01, b["y"], b["z"]), V(1, 0, 0)))



# ---------------------------------------------------------------- cradle (turns with the motor on the stub)
def arm_snap_y_ranges(p):
    """Y ranges of the motor clip tongues, clear of the connector."""
    g = ws_geom(p)
    tw = p.latch_tongue_width
    if bevel(p):
        # A2 connector sticks out +x at the bottom over yc±8.1; tongues sit near the ±y ends
        yc = g["yc"]
        return [(yc + 10.0, yc + 10.0 + tw / 2), (yc - 10.0 - tw / 2, yc - 10.0)]
    # A: connector occupies y0..y0+9.4 on the bottom; keep the tongues forward of it
    y0, yf = g["y0"], g["yf"]
    ya = y0 + 12.0
    return [(ya, min(ya + tw, yf - 2.0))]


def arm_snap_z(p):
    """Motor free-face z (the face the hooks catch) and the side-wall bottom above it."""
    g = ws_geom(p)
    if bevel(p):
        z_face = g["zf"] - p.motor_length
        z_wall = g["zf"] - p.ws_cheek_depth
        return z_face, z_wall
    d = g["d"]
    z_face = -d - 21.15
    z_wall = min(-d, p.ws_side_bottom) if p.ws_side_bottom else -d
    return z_face, z_wall


def arm_snap_hook_depth(p):
    """How far the clip hook reaches in from the side wall. A: past the motor's 4.5 mm bottom chamfer."""
    g = ws_geom(p)
    if bevel(p):
        return p.latch_hook_depth
    return max(p.latch_hook_depth, g["hi"] - (21.15 - 5.0))


def arm_snap_fingers0(p):
    """Side-wall fingers hanging past the motor's free face (tongues cut into these by arm_snap_cuts0)."""
    g = ws_geom(p)
    hi, ho = g["hi"], g["ho"]
    z_face, z_wall = arm_snap_z(p)
    z_tip = z_face - (2.0 if bevel(p) else 1.2) * arm_snap_hook_depth(p)
    return fuse([box(*sorted((sx * hi, sx * ho)), ya, yb, z_tip, z_wall + 0.01)
                 for sx in (1, -1) for ya, yb in arm_snap_y_ranges(p)])


def arm_outer0(p):
    """A: saddle on the motor's top face and side walls down to its axis (or to ws_side_bottom, at least -42 for
    the plate's corner chamfers), a face plate (boss locates the motor; slotted below so it clips in from below)
    and the hub tube on the stub along the top.
    A2: plate on the motor's top face (the face), side cheeks, and a hub with a web behind the fixed gear.
    Both: clip fingers on the side walls (hooks in case_snap) hold the motor."""
    g = ws_geom(p)
    hi, ho, tp, rh, y0, y1 = g["hi"], g["ho"], g["tp"], g["rh"], g["y0"], g["y1"]
    fingers = arm_snap_fingers0(p)
    if bevel(p):
        zf, dch = g["zf"], p.ws_cheek_depth
        plate = chamfer_edges(box(-ho, ho, y0, y1, zf, zf + tp), 4.5, "z")
        cheeks = [box(hi, ho, y0, y1, zf - dch, zf + 0.01), box(-ho, -hi, y0, y1, zf - dch, zf + 0.01)]
        yh1 = gear_y0(p) - 0.5
        hub = Part.makeCylinder(rh, yh1 - y0, V(0, y0, 0), V(0, 1, 0))
        web = box(-5.0, 5.0, y0, yh1, zf + tp - 0.01, 0)
        return fuse([plate] + cheeks + [hub, web, fingers])
    d, yf = g["d"], g["yf"]
    zt = -d + 21.15
    zs = min(-d, p.ws_side_bottom) if p.ws_side_bottom else -d
    saddle = box(-ho, ho, y0, yf + 0.01, zt, 0)
    sides = [box(hi, ho, y0, yf + 0.01, zs, zt + 0.01), box(-ho, -hi, y0, yf + 0.01, zs, zt + 0.01)]
    # Face plate stops at the side-wall bottom. Clips under the motor hold it.
    plate = prism([(ho, zs), (ho, 0), (-ho, 0), (-ho, zs)], "xz", yf, yf + tp)
    hub = Part.makeCylinder(rh, yf + tp - y0, V(0, y0, 0), V(0, 1, 0))
    return fuse([saddle] + sides + [plate, hub, fingers, arm_coin_body(p)])


def arm_snap_cuts0(p):
    """Slits and outer thinning that turn the lower side-wall fingers into flexing clip tongues."""
    g = ws_geom(p)
    hi, ho = g["hi"], g["ho"]
    z_face, z_wall = arm_snap_z(p)
    sl, t = p.latch_slit, p.latch_tongue_thickness
    h = arm_snap_hook_depth(p)
    z0, z1 = z_face - 2 * h - 0.5, z_wall + 0.5
    cuts = []
    for sx in (1, -1):
        xa, xb = sorted((sx * (hi - 0.05), sx * (ho + 0.05)))
        ta, tb = sorted((sx * (hi + t), sx * (ho + 0.05)))
        for ya, yb in arm_snap_y_ranges(p):
            cuts += [box(xa, xb, ya - sl, ya, z0, z1), box(xa, xb, yb, yb + sl, z0, z1),
                     box(ta, tb, ya, yb, z0, z1)]
    return fuse(cuts)


def arm_cavity0(p):
    """Motor (top face against the saddle / plate), boss hole, clip-tongue slits, hub bore."""
    g = ws_geom(p)
    hi, tp, y0, y1, rb = g["hi"], g["tp"], g["y0"], g["y1"], g["rb"]
    cav = []
    if bevel(p):
        yc, zf = g["yc"], g["zf"]
        cav += [box(-hi, hi, y0 - 1, y1 + 1, zf - 60, zf),
                Part.makeCylinder(11 + g["c"], tp + 2, V(0, yc, zf - 1), V(0, 0, 1))]
        cav.append(Part.makeCylinder(rb, gear_y0(p) - y0 + 2, V(0, y0 - 1, 0), V(0, 1, 0)))
        cav.append(arm_snap_cuts0(p))
        return fuse(cav)
    d, yf = g["d"], g["yf"]
    cav += [box(-hi, hi, y0 - 1, yf, -d - 60, -d + 21.15),
            Part.makeCylinder(11 + g["c"], tp + 2, V(0, yf - 1, -d), V(0, 1, 0)),
            box(-11 - g["c"], 11 + g["c"], yf - 1, yf + tp + 1, -d - 40, -d)]
    cav.append(Part.makeCylinder(rb, yf + tp - y0 + 2, V(0, y0 - 1, 0), V(0, 1, 0)))
    cav.append(arm_snap_cuts0(p))
    cav.append(arm_coin_bore(p))
    return fuse(cav)


def arm_snaps0(p):
    """Hooks under the motor's free face (lead-in on the tip). Press the motor in from below (A) / from -z (A2);
    the tongues flex out and the hooks snap over. Clear of the connector. A's motor has its bottom ±x edges
    chamfered 4.5 mm, so the hook reaches past that onto the flat face; A2's bottom ±x edges are flat."""
    g = ws_geom(p)
    hi = g["hi"]
    z_face, _ = arm_snap_z(p)
    h = arm_snap_hook_depth(p)
    parts = []
    for sx in (1, -1):
        # Catch face sits 0.05 into the motor (preload), tip ramps down for lead-in
        sec = [(sx * (hi + 0.05), z_face + 0.05), (sx * (hi - h), z_face + 0.05),
               (sx * (hi + 0.05), z_face + 0.05 - (2.0 if bevel(p) else 1.2) * h)]
        for ya, yb in arm_snap_y_ranges(p):
            parts.append(prism(sec, "xz", ya + 0.3, yb - 0.3))
    hooks = fuse(parts)
    # The low coin stacks pass the clip ramp. The catch face is above them; only the ramp tip is opened.
    if arm_drive(p):
        bore = arm_coin_bore(p)
        if bore is not None and hooks.common(bore).Volume > 0.01:
            hooks = hooks.cut(bore)
    return hooks


def case_outer(p):
    """Cradle solid at swing 0. The document rotates BatteryCase with Params.swing (Placement), so the slider
    does not regenerate this solid on every tick."""
    return arm_outer0(p)


def case_cavity(p):
    return arm_cavity0(p)


def case_snap(p):
    return arm_snaps0(p)


def dummy(p):
    """Placeholder for a document object this layout doesn't use."""
    return Part.makeSphere(0.01, V(0, 0, 0))


def arm_pack_on(p):
    return (not bevel(p)) and int(p.arm_pack) > 0


def _swing_y_cap(p, xc, zc, ro):
    """Largest material |y| for a cup of radius ro at (xc, zc).

    Swinging about y carries a point on a circle in x-z. If that circle reaches the printed
    ring's x, the cup has to stay inside the tooth tips or it hits the shell."""
    ring0 = p.ring_x - 0.4
    bore = p.ring_pitch_radius - p.module_size - 1.2
    cap = 1e9
    samples = [(xc + ro * math.cos(2 * math.pi * i / 32.0), zc + ro * math.sin(2 * math.pi * i / 32.0))
               for i in range(32)]
    radial = math.hypot(xc, zc)
    if radial > 1e-6:
        samples.append((xc + ro * xc / radial, zc + ro * zc / radial))
    for x, z in samples:
        R = math.hypot(x, z)
        if R <= ring0:
            continue
        z_off = math.sqrt(max(0.0, R * R - ring0 * ring0))
        if z_off >= bore - 0.3:
            return None
        cap = min(cap, math.sqrt(max(0.0, bore * bore - z_off * z_off)))
    return cap


def _tube_y1(p, g, x, z):
    """Furthest coin-centre y whose cup stays inside the shell, and not past the face plate."""
    ro = p.arm_coin_diameter / 2 + p.arm_coin_fit + 1.5
    rad = math.hypot(x, z) + ro + 1.2
    R = p.inner_ball_radius - p.rotation_gap - 0.4
    bed = g["yf"] + g["tp"] - 1.6
    if rad >= R:
        y_lim = g["y0"] + 0.6
    else:
        y_lim = min(bed, math.sqrt(max(0.0, R * R - rad * rad)))
    # The printed internal ring is a narrow band. A cup that crosses it has to stay
    # inside the tooth tips; the sphere check above does not see that bore.
    if abs(x) + ro >= p.ring_x - 0.4 and abs(x) - ro <= p.ring_x + p.ring_width + 0.4:
        bore = p.ring_pitch_radius - p.module_size - 1.0
        cz = abs(z) + ro
        if cz >= bore - 0.2:
            y_lim = min(y_lim, g["y0"] + 0.6)
        else:
            y_lim = min(y_lim, math.sqrt(bore * bore - cz * cz) - ro)
    return y_lim


def _cradle_motor_tubes(p):
    """32 coins in two16-coin cups below the WS axle, clear of both side rings.

    At z=-33mm their coin mass is close to the original four-cup weighted
    z=-34.25mm. Every cup rim stays radially inboard of the side ring's first
    tooth plane throughout a full rotation. The cups bridge to the cradle
    walls; these bridges need support in the faceplate-down print orientation.
    """
    ro = p.arm_coin_diameter / 2 + p.arm_coin_fit + 1.5
    g = ws_geom(p)
    xc = g["hi"] + p.arm_coin_diameter / 2 + 2.2
    z,y0,requested_y1 = -33.0,35.0,57.65
    ring_start = arm_gear_geom(p)["xg0"]
    if math.hypot(xc, z) + ro > ring_start - 0.4:
        raise ValueError("Coin cup crosses the side-ring swept axial band")
    tubes = []
    for sign in (1, -1):
        cap = _swing_y_cap(p, sign * xc, z, ro)
        if cap is None:
            raise ValueError("Coin cup cannot clear printed V2 shell ring")
        y1 = min(requested_y1, _tube_y1(p, g, xc, z) - 0.4, cap - 0.4)
        tubes.append((sign * xc, z, y0, y1))
    if sum(_coin_count(p, y0, y1) for _, _, y0, y1 in tubes) != 32:
        raise ValueError("V8 cradle must retain all 32 existing coins")
    return tubes


def arm_coin_tubes(p):
    """10 Rp on the weight-shift cradle, coin axis along y (the motor axis). Each entry is the centre of the
    first and last coin. With the arm reduction the tubes sit beside the stepper, below the axle. Otherwise
    one storey sits on the saddle beside the hub, one row on each flank above the end stop, and a short deep
    row on each flank that stops before the motor clips."""
    if arm_drive(p):
        return _cradle_motor_tubes(p)
    if not arm_pack_on(p):
        return []
    z = 11.5
    return [(17.2, z, 27.5, 66.65), (-17.2, z, 27.5, 66.65),
            (38.4, z, 27.5, 66.65), (-38.4, z, 27.5, 66.65),
            (35.2, -12.0, 27.5, 66.65), (-35.2, -12.0, 27.5, 66.65),
            (35.2, -50.0, 27.5, 34.7), (-35.2, -50.0, 27.5, 34.7)]


def _coin_count(p, y0, y1):
    """How many coins fit in the cup. The cup ends 1.2 mm past y1; leave a wall past the last coin."""
    t = p.arm_coin_thickness
    room = (y1 + 0.6) - y0
    if room < t:
        return 0
    return int(math.floor(room / t))


def arm_coin_body(p):
    """Cups for arm_coin_tubes. The cradle prints face-plate down (-y up), so a bore along y is vertical and
    open at the top of the print; the floor is at the bed end. The long cups run out to the face plate, which is
    on the bed. The short deep cups stop before the clip tongues and bridge sideways out of the side wall, so
    that bridge needs a support. A slab on the saddle ties the top cups down onto it."""
    tubes = arm_coin_tubes(p)
    if not tubes:
        return None
    r, fit = p.arm_coin_diameter / 2, p.arm_coin_fit
    ro = r + fit + 1.5
    g = ws_geom(p)
    bed = g["yf"] + g["tp"]
    # The slab ties tubes that sit above the axle. Tubes below the axle bridge out of the side wall instead,
    # so a slab up there would put mass on the opposite side from the stepper.
    parts = []
    if any(z > 0 for _, z, _, _ in tubes):
        y_slab = min(t[2] for t in tubes) - 0.3
        parts.append(box(-46.0, 46.0, y_slab, bed, -0.4, 3.2))
    for x, z, y0, y1 in tubes:
        if arm_drive(p):
            # The metal stops at y1. The cup is only a little longer, and it joins the side wall (or a
            # cup that does), so it does not need to run out to the face plate.
            yb = y1 + 1.2
        else:
            yb = bed if y1 > 60 else y1 + 1.4
        parts.append(Part.makeCylinder(ro, yb - (y0 - 0.6), V(x, y0 - 0.6, z), V(0, 1, 0)))
        if z < -40 and not arm_drive(p):
            xa, xb = sorted((x, math.copysign(g["ho"] - 0.4, x)))
            parts.append(box(xa, xb, y0 - 0.4, y1 + 1.2, z - 4.0, -38.0))
        elif z < 0 and z > -60:
            xa, xb = sorted((x, math.copysign(g["hi"] + 0.2, x)))
            parts.append(box(xa, xb, y0 - 0.4, yb, z - 4.0, z + 4.0))
    return fuse(parts)


def arm_coin_bore(p):
    """Coin bores, open through the back of each cup. The floor at the bed end stays."""
    tubes = arm_coin_tubes(p)
    if not tubes:
        return None
    r = p.arm_coin_diameter / 2 + p.arm_coin_fit
    t = p.arm_coin_thickness
    bores = []
    for x, z, y0, y1 in tubes:
        n = _coin_count(p, y0, y1)
        if n <= 0:
            continue
        bores.append(Part.makeCylinder(r, n * t + 1.2, V(x, y0 - 1.0, z), V(0, 1, 0)))
    # External groove catches the removable cover's three long snap fingers.
    if arm_drive(p):
        ro = p.arm_coin_diameter / 2 + p.arm_coin_fit + 1.5
        for x,z,y0,y1 in tubes:
            mouth=y0-.6
            groove=Part.makeCylinder(ro+.15,1.0,V(x,mouth+6.0,z),V(0,1,0)).cut(
                Part.makeCylinder(ro-.4,1.2,V(x,mouth+5.9,z),V(0,1,0)))
            bores.append(groove)
    if not bores:
        return None
    return fuse(bores)


def arm_coins(p):
    """The 10 Rp in those cups, at swing 0. The document placement turns them with the cradle."""
    tubes = arm_coin_tubes(p)
    if not tubes:
        return dummy(p)
    r, t = p.arm_coin_diameter / 2, p.arm_coin_thickness
    parts = []
    for x, z, y0, y1 in tubes:
        n = _coin_count(p, y0, y1)
        if n <= 0:
            continue
        parts += [Part.makeCylinder(r, t, V(x, y0 + k * t, z), V(0, 1, 0)) for k in range(n)]
    if not parts:
        return dummy(p)
    return Part.makeCompound(parts)


def coin_retainer(p,sx):
    """Removable positive snap cover, printed disk-down; PETG recommended.

    Three8.2mm long fingers flex0.4mm over the cup then catch its external
    groove. Their1.0mm radial walls give~1.5% nominal bending strain at the
    ridge station. Omit the motor-side finger. Remove at swing0 by spreading
    the three fingers with a small flat tool; do not pull against the coins.
    """
    x,z,y0,y1=next(t for t in arm_coin_tubes(p) if t[0]*sx>0)
    ro=p.arm_coin_diameter/2+p.arm_coin_fit+1.5
    mouth=y0-.6
    parts=[Part.makeCylinder(ro,1.2,V(x,mouth-1.2,z),V(0,1,0))]
    for dx,dz in ((sx,0),(0,1),(0,-1)):
        def block(r0,r1,ya,yb):
            if dx:
                xa,xb=sorted((x+dx*r0,x+dx*r1))
                return box(xa,xb,ya,yb,z-2,z+2)
            za,zb=sorted((z+dz*r0,z+dz*r1))
            return box(x-2,x+2,ya,yb,za,zb)
        parts += [block(ro-.6,ro+1.15,mouth-1.2,mouth),
                  block(ro+.15,ro+1.15,mouth-.1,mouth+8.2),
                  sf_coin_barb(x,z,mouth,ro,dx,dz)]
    cap=fuse(parts)
    # Flat motor-side edge clears the cradle wall and its snap tongue.
    edge=ws_geom(p)["ho"]+.3
    keep=box(edge,100,mouth-2,mouth+9,-100,100) if sx>0 else box(-100,-edge,mouth-2,mouth+9,-100,100)
    return cap.common(keep).removeSplitter()


def pinion_env0(p):
    """Pinion (tip circle) at swing 0, for the sweep."""
    g = ws_geom(p); m = p.ws_module
    if bevel(p):
        z0 = g["zf"] + g["tp"] + 0.5
        return Part.makeCylinder(g["rp"] + m, -g["Rg"] + 4.0 - z0, V(0, g["yc"], z0), V(0, 0, 1))
    return Part.makeCylinder(m * (p.ws_gear_teeth / 2 + 1), g["gy1"] - g["gy0"] + p.ws_hub_length,
                             V(0, g["gy0"], -g["d"]), V(0, 1, 0))


def arm_turning_solid(p):
    """Everything that turns with the cradle, at swing 0."""
    return fuse([arm_outer0(p), arm_snaps0(p), motor_model0(p), pinion_env0(p),coin_retainer(p,1),coin_retainer(p,-1)])


def arm_band_section(solid, ya, yb):
    """Outline points (x, z) of the solid sliced just inside both ends of [ya, yb] and every 1 mm between, and
    whether a slice contains the shaft axis."""
    ys = [ya + 0.02] + [ya + k for k in range(1, int(yb - ya) + 1) if ya + k < yb - 0.02] + [yb - 0.02]
    pts, origin = [], False
    for y in ys:
        for wire in solid.slice(V(0, 1, 0), y):
            pts += [(q.x, q.z) for q in wire.discretize(Distance=0.25)]
        origin = origin or solid.isInside(V(0, y, 0), 0.01, True)
    return pts, origin


def drop_collinear(loop, tol=1e-4):
    """Closed polygon without the vertices lying (within tol) on the segment between their neighbours."""
    pts = list(loop)
    changed = True
    while changed and len(pts) > 3:
        changed, out = False, []
        for k, q in enumerate(pts):
            a, b = out[-1] if out else pts[-1], pts[(k + 1) % len(pts)]
            d = b - a
            if d.Length > 1e-9:
                t = (q - a).dot(d) / d.Length ** 2
                if 0 < t < 1 and (q - a).cross(d).Length / d.Length < tol:
                    changed = True
                    continue
            out.append(q)
        pts = out
    return pts


def polar_sweep_faces(pts, origin, ap, an, g=0.0, dr=0.25):
    """Region covered by a section (boundary points pts in x-z) turned by up to +ap / -an about the y axis and
    grown by g. In polar form: at each radius the section covers an angle range (from straight down, + towards +x)
    that the swing widens; g widens it by its angle at that radius and reaches g further in and out; where the range
    closes the circle the region is a full ring. Returns faces at y = 0."""
    bins = {}
    for x, z in pts:
        i = int(math.hypot(x, z) / dr); f = math.atan2(x, -z)
        lo, hi = bins.get(i, (f, f))
        bins[i] = (min(lo, f), max(hi, f))
    if not bins:
        return []
    w = int(math.ceil(g / dr)) + 1
    i_lo, imax = min(bins), max(bins) + w
    rng = {}
    for i in range(0 if origin else max(0, i_lo - w), imax + 1):
        near = [bins[j] for j in range(i - w, i + w + 1) if j in bins]
        if not near:
            rng[i] = "full" if origin and i < i_lo else None
            continue
        r = (i - w) * dr
        pad = math.pi if r <= g else math.asin(g / r)
        lo, hi = min(q[0] for q in near) - an - pad, max(q[1] for q in near) + ap + pad
        rng[i] = "full" if hi - lo >= 2 * math.pi - 0.05 else (lo, hi)
    runs, cur = [], []
    for i in sorted(rng):
        if rng[i] is None:
            if cur:
                runs.append(cur); cur = []
        else:
            cur.append(i)
    if cur:
        runs.append(cur)
    xz = lambda r, f: V(r * math.sin(f), 0, -r * math.cos(f))

    def arc(r, f0, f1):
        n = max(2, int(abs(f1 - f0) / math.radians(2)))
        return [xz(r, f0 + (f1 - f0) * k / n) for k in range(n + 1)]

    circle = lambda r: Part.Face(Part.Wire(Part.makeCircle(r, V(0, 0, 0), V(0, 1, 0))))
    faces = []
    for run in runs:
        full = [i for i in run if rng[i] == "full"]
        r_in = run[0] * dr
        shapes = []
        if full:
            k = max(full)
            ring = circle((k + 1) * dr + 0.25)
            if r_in > 0.5:
                ring = ring.cut(circle(r_in))
            shapes.append(ring)
            part, r0 = [i for i in run if i > k], (k + 1) * dr
        else:
            part, r0 = run, r_in
        if part:
            lo0, hi0 = rng[part[0]]
            loi, hii = rng[part[-1]]
            def side(k):
                out = []
                for a, b in zip(part, part[1:] + [None]):
                    out.append(xz((a + 1) * dr, rng[a][k]))
                    if b is not None and abs(rng[b][k] - rng[a][k]) > math.radians(1):
                        out += arc((a + 1) * dr, rng[a][k], rng[b][k])[1:]
                return out

            loop = arc(r0, lo0, hi0) + side(1) + arc((part[-1] + 1) * dr + 0.02, hii, loi)[1:-1] + side(0)[::-1]
            loop = drop_collinear(loop)
            shapes.append(Part.Face(Part.makePolygon(loop + [loop[0]])))
        f = shapes[0].fuse(shapes[1:]).removeSplitter() if len(shapes) > 1 else shapes[0]
        faces += f.Faces
    return faces


ARM_BAND = 4.0        # y length of the sweep's bands
SWEEP_Y_INSET = 0.1   # sweep ends this much inside swing_gap in y: its back end would lie in the bay's front face
_SWEEP_CACHE = {}


def arm_sweep(p):
    """Keep-out for the frame and caps: cradle, motor and pinion swept from -swing_max_neg to +swing_max (plus
    swing_overshoot at both ends), grown by swing_gap, in 4 mm bands along y (each band uses the outline of its own
    slice)."""
    names = sorted(n for n in p._vs.PropertiesList if n.startswith(("arm_", "ws_", "swing", "coupler", "motor_")))
    key = tuple((n, str(getattr(p, n))) for n in names if n not in ("swing", "arm_angle_r", "arm_angle_l"))
    if key in _SWEEP_CACHE:
        restored=Part.Shape()
        restored.importBrepFromString(_SWEEP_CACHE[key])
        return restored
    solid = arm_turning_solid(p)
    y0, y1 = solid.BoundBox.YMin, solid.BoundBox.YMax
    ap, an = math.radians(p.swing_max + p.swing_overshoot), math.radians(swing_neg(p) + p.swing_overshoot)
    g = p.swing_gap
    edges = [y0]
    while edges[-1] + ARM_BAND < y1 - 0.5:
        edges.append(edges[-1] + ARM_BAND)
    edges.append(y1)
    solids = []
    for k, (ya, yb) in enumerate(zip(edges[:-1], edges[1:])):
        pts, origin = arm_band_section(solid, max(y0, ya - g), min(y1, yb + g))
        # Bands overlap by 0.2 mm so a shared face still fuses; an exact joint sometimes stays two solids.
        e0 = ya - g + SWEEP_Y_INSET if k == 0 else ya - 0.2
        e1 = yb + g - SWEEP_Y_INSET if k == len(edges) - 2 else yb + 0.2
        for f in polar_sweep_faces(pts, origin, ap, an, g):
            solids.append(f.translated(V(0, e0, 0)).extrude(V(0, e1 - e0, 0)))
    # Refine can mutate aliased section topology and silently drop whole
    # bands while leaving a valid BREP. Union independent copies sequentially,
    # without removeSplitter, then prove containment of every source band.
    s = solids[0].copy()
    for band in solids[1:]:
        s = s.fuse(band.copy())
        if not s.isValid():
            raise RuntimeError("Arm sweep band union became invalid")
    for index,band in enumerate(solids):
        missing=band.cut(s).Volume
        if missing>.001:
            raise RuntimeError("Arm sweep lost band %s: %.6f mm3"%(index,missing))
    if not s.Solids:
        raise RuntimeError("Arm sweep union is empty")
    _SWEEP_CACHE.clear()
    # A BREP roundtrip isolates cached topology from downstream refinement.
    _SWEEP_CACHE[key] = s.exportBrepToString()
    restored=Part.Shape()
    restored.importBrepFromString(_SWEEP_CACHE[key])
    return restored


# ---------------------------------------------------------------- end stops (frame) and switches
def head_dims(p):
    """End-stop head block: depth U behind the stop face, half width vh along it, front w extent wh."""
    a, h, xb0, xb1, wb = switch_dims(p)
    return -(xb0 - p.switch_bay - 1.2), max(a + p.switch_fit, wb) + 1.2, a + 1.5


def stop_geom(p, sx):
    """Striker face of side sx in the cradle frame at swing 0, as (x, z) pairs: plunger contact C, outward normal
    n, and the striker pad's corners Q (top, on the side face), R (bottom, on the striker face). A side face
    turning about y meets a plunger at an angle (atan(ho/|z|) off its axis), so the striker face is tilted by
    ws_switch_tilt towards the motion: a wedge pad on the side face whose thin end is level with the head's top
    edge, so no other part of the cradle reaches the head before the pad does."""
    g = ws_geom(p)
    ho, zl, b = g["ho"], p.ws_switch_z, math.radians(p.ws_switch_tilt)
    vh = head_dims(p)[1]
    n = (sx * math.cos(b), math.sin(b))
    d = (-sx * math.sin(b), math.cos(b))
    Q = (sx * ho, zl + vh)
    C = (Q[0] - vh * d[0], Q[1] - vh * d[1])
    R = (Q[0] - (2 * vh + 1.5) * d[0], Q[1] - (2 * vh + 1.5) * d[1])
    return C, n, Q, R


def switch_pads(p):
    """The striker wedges on both cradle sides, from the cradle's back (y0) to just past the head's front (y1).
    A2's cradle prints from y0 up, so the wedges stand on the bed. A's prints face plate down (-y up): there the
    wedge's y1 end is chamfered (55 deg to the bed) so it grows out of the side wall instead of starting in mid-air."""
    if not p.ws_switch_tilt:
        return None
    g = ws_geom(p)
    y1 = p.ws_switch_y + head_dims(p)[2] + 1.0
    pads = []
    for sx in (1, -1):
        C, n, Q, R = stop_geom(p, sx)
        xi = sx * (g["ho"] - 0.5)
        if bevel(p):
            pads.append(prism([Q, R, (xi, R[1]), (xi, Q[1])], "xz", g["y0"], y1))
            continue
        ext = 1.43 * abs(R[0] - xi)
        pad = prism([Q, R, (xi, R[1]), (xi, Q[1])], "xz", g["y0"], y1 + ext)
        keep = prism([(xi, g["y0"] - 1), (R[0], g["y0"] - 1), (R[0], y1), (xi, y1 + ext)], "xy", R[1] - 1, Q[1] + 1)
        pads.append(pad.common(keep))
    return fuse(pads)


def stop_matrix(p, sx):
    """End-stop frame of side sx (+1: the +swing_max limit, -1: -swing_max_neg): origin at the plunger contact on
    the striker face (stop_geom, y = ws_switch_y) where it lands at the limit; u towards the cradle, v along the
    face, w = +y."""
    th = math.radians(p.swing_max if sx > 0 else -swing_neg(p))
    (cx, cz), (nx0, nz0) = stop_geom(p, sx)[:2]
    c, s = math.cos(th), math.sin(th)
    P = V(cx * c - cz * s, p.ws_switch_y, cx * s + cz * c)
    nx, nz = nx0 * c - nz0 * s, nx0 * s + nz0 * c
    eu, ev, ew = V(-nx, 0, -nz), V(-nz, 0, nx), V(0, 1, 0)
    return App.Matrix(eu.x, ev.x, ew.x, P.x, eu.y, ev.y, ew.y, P.y, eu.z, ev.z, ew.z, P.z, 0, 0, 0, 1)


def _placed(s, M):
    s = s.copy()
    s.transformShape(M)
    return s


def switch_dims(p):
    """Half size, body height, body u range (plunger side last), wire bay half width."""
    a, h, ph = p.switch_size / 2, p.switch_body_height, p.switch_plunger_height
    xb1 = p.endstop_approach - ph
    return a, h, xb1 - h, xb1, switch_bay_half(p)


def switch_local(p):
    """6x6 tact switch in the stop frame: body, round plunger along +u, 4 legs pointing -u. The legs stand just
    outside the +-v faces (switch_pin_pitch apart, switch_pin_spacing apart along w)."""
    a, h, xb0, xb1, wb = switch_dims(p)
    pt, pw = p.switch_pin_thickness, p.switch_pin_width
    parts = [box(xb0, xb1, -a, a, -a, a),
             Part.makeCylinder(p.switch_plunger_diameter / 2, p.switch_plunger_height, V(xb1 - 0.01, 0, 0), V(1, 0, 0))]
    for yl in (-p.switch_pin_pitch / 2, p.switch_pin_pitch / 2):
        for zl in (-p.switch_pin_spacing / 2, p.switch_pin_spacing / 2):
            parts.append(box(xb0 - p.switch_pin_length, xb0 + h / 2, yl - pt / 2, yl + pt / 2, zl - pw / 2, zl + pw / 2))
    return fuse(parts)


def switch_head_local(p, back):
    """Head in the stop frame: stop face at u = 0, the switch pocket (body over its front half), plunger hole, leg
    relief beside the back half on the leg sides only, and behind the body one wire bay per leg row split by a rib
    that backs the body; pocket and bays open towards +w. `back` extends the block along -w into the frame."""
    U, vh, wh = head_dims(p)
    head = box(-U, 0, -vh, vh, -back, wh)
    return head.cut(switch_head_cuts(p, wh + 1))


def switch_head_cuts(p, top):
    """The head's switch pocket, plunger hole, leg relief and wire bays in the stop frame, open along +w up to
    w = top."""
    sf = p.switch_fit
    a, h, xb0, xb1, wb = switch_dims(p)
    zf = -a - sf
    yl = p.switch_pin_pitch / 2 + p.switch_pin_thickness / 2 + p.switch_leg_clear
    rib = p.switch_rib / 2
    cuts = [box(xb0 - sf, xb1 + sf, -a - sf, a + sf, zf, top),
            Part.makeCylinder(p.switch_plunger_diameter / 2 + 0.3, -xb1 + 2, V(xb1 - 0.5, 0, 0), V(1, 0, 0)),
            box(xb0 - 0.01, xb0 + h / 2, -yl, yl, zf, top)]
    for s in (-1, 1):
        a0, a1 = sorted((s * rib, s * wb))
        cuts.append(box(xb0 - p.switch_bay, xb0 + 0.01, a0, a1, zf - switch_joint_drop(p), top))
    return fuse(cuts)


def switch_keepout(p):
    """Frame keep-out for both switches: the heads' pockets and bays carried on along +w (the slide-in path), so
    frame material the heads sit in (e.g. a side holder wall) cannot fill them."""
    return fuse([_placed(switch_head_cuts(p, 25.0), stop_matrix(p, sx)) for sx in (1, -1)])


SWITCH_TIE_Y = 22.5   # end-stop heads reach back to here (clear of the side motor pockets)


def switch_heads(p):
    """End-stop heads printed with the frame (fused after the sweep cut, so their faces stay exact): the cradle's
    side face lands flat on the stop face at the swing limit and presses the plunger by endstop_approach. The
    switch slides in from the front, legs towards the face's ends; the wires leave the bays to the front.

    With the arm reduction the cradle sits further forward, and the head reaches back into the holder instead
    of the old tie at y=22.5."""
    # With the cradle moved forward, the head still reaches back to y=20, where the holder wall is tall
    # enough to carry it. The v6 head keeps its old tie.
    tie = 20.0 if arm_drive(p) else SWITCH_TIE_Y
    return fuse([_placed(switch_head_local(p, p.ws_switch_y - tie), stop_matrix(p, sx)) for sx in (1, -1)])


def switch_model(p, sx):
    return _placed(switch_local(p), stop_matrix(p, sx))


def striker(p):
    return back_plug(p)


def switch_bay_half(p):
    """Half width of the wire bay behind the switch across its leg rows: the legs plus room for a solder joint with
    heat-shrink on each."""
    return p.switch_pin_pitch / 2 + p.switch_joint_room


def switch_joint_drop(p):
    """How far the bay floor goes below the switch body for the joints on the lower legs."""
    return max(0.0, p.switch_pin_spacing / 2 + p.switch_joint_room - p.switch_size / 2 - p.switch_fit)



def _mx(s, sx):
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def d_bore(p, center, axis, length, motor_face):
    """Motor shaft bore (5 mm NEMA17 shaft) along +x or +y. The shaft is round for shaft_round_length from the
    motor face (axis coordinate motor_face) and has the D-flat beyond, so the bore is round there too."""
    r = 2.5 + p.shaft_bore_fit
    ax = V(*axis)
    cyl = Part.makeCylinder(r, length, center, ax)
    flat_depth = p.shaft_flat_depth - p.shaft_bore_fit
    c0 = center.x if ax.x else center.y
    a, b = c0 - 1, c0 + length + 1
    edge = p.shaft_round_length + 2 * p.shaft_bore_fit
    if motor_face <= c0:
        a = max(a, motor_face + edge)
    else:
        b = min(b, motor_face - edge)
    if b <= a:
        return cyl
    if ax.x:
        key = box(a, b, center.y - 5, center.y + 5, center.z + 2.5 - flat_depth, center.z + 10)
    else:
        key = box(center.x - 5, center.x + 5, a, b, center.z + 2.5 - flat_depth, center.z + 10)
    return cyl.cut(key)


def main_bore(p):
    """D-bore through the pinion hub only. It stops short of the tooth disc, and the motor shaft is shorter
    still, so the shaft ends inside the hub instead of against the teeth."""
    x0 = p.main_motor_front_x + 2
    x1 = p.ring_x - 0.4
    bore=d_bore(p, V(x0, -p.main_motor_radius, 0), (1, 0, 0), x1 - x0, p.main_motor_front_x)
    pilot=Part.makeCylinder(1.25,p.gear_sleeve_radius+.5,V(p.main_motor_front_x+10,-p.main_motor_radius,0),V(0,0,1))
    return fuse([bore,pilot])



def pinion_pass(p):
    r = p.module_size * (p.pinion_teeth / 2 + 1) + p.rotation_gap
    x0, x1 = p.ring_x - p.rotation_gap, p.ring_x + p.ring_width + p.rotation_gap
    return Part.makeCylinder(r, x1 - x0, V(x0, -p.main_motor_radius, 0), V(1, 0, 0))


# ---------------------------------------------------------------- arm reduction (v7 external 5:1, v8 internal)
def arm_drive(p):
    return int(p.arm_gear_teeth) > 0


def arm_internal(p):
    """V8: the side pinion runs inside a ring. V7 leaves this at 0 and keeps the external spur."""
    return int(p.arm_internal) > 0


def arm_cap_x(p):
    """Inboard face of the right side cap. On the axle, at the holder end, so it closes the pole the way the v6 cap
    did. The side motor does not use this mouth: it drops in from above through the hatch."""
    return p.side_stepper_position + p.motor_length + p.motor_clearance


def arm_gear_geom(p):
    """Right-hand stations. The motor shaft points +x (outboard). The driven gear is on the axle just outboard
    of that face; a 5 mm D-shaft continues out to where the side extension's bore already is, so the cap, bearing
    and arm spigot stay as in v6.

    External (v7): centre distance module*(pinion+gear)/2. Internal (v8): the pinion sits inside the ring and
    the centre distance is module*(ring-pinion)/2. The diaphragm that ties the ring to the shaft is just
    outboard of the teeth, short of the cap."""
    face = p.arm_motor_x + p.motor_length
    xg0 = face + p.arm_gear_gap
    xg1 = xg0 + p.arm_gear_width
    m = p.arm_module
    zg, zp = int(p.arm_gear_teeth), int(p.arm_pinion_teeth)
    g = dict(face=face, xg0=xg0, xg1=xg1, y=p.arm_axis_y, z=p.arm_axis_z,
             zp=zp, zg=zg, m=m, x_end=p.arm_shaft_end)
    if arm_internal(p):
        rp = m * zg / 2.0
        g["ra"] = rp - m
        g["rf"] = rp + 1.25 * m
        g["ro"] = g["rf"] + 3.2
        # The skirt stays outside the holder tube. The disc that joins it to the shaft sits in the cap,
        # so the holder wall is not cut through.
        g["r_out"] = p.side_holder_radius + 1.2
        g["web0"] = xg1 + 0.2
        g["cap0"] = holder_end(p) + 0.25
        g["cap1"] = g["cap0"] + 1.8
        g["web1"] = g["cap1"]
        g["cd"] = m * (zg - zp) / 2.0
    else:
        g["cd"] = m * (zg + zp) / 2.0
    return g


def _x_from_y(face, x0, width, phase):
    """Face in the x-z plane (axis y) becomes a solid along +x starting at x0."""
    s = face.extrude(V(0, width, 0))
    s.rotate(V(0, 0, 0), V(0, 0, 1), -90)
    s.translate(V(x0, 0, 0))
    if phase:
        s.rotate(V(0, 0, 0), V(1, 0, 0), phase)
    return s


def _x_gear(teeth, module, phase, x0, width, backlash=0.0):
    """Spur gear, axis along +x, teeth from x0 over width. Phase rotates about +x."""
    face = involute_gear_face(teeth, module, 0.0, 0.0)
    if backlash:
        face = face.makeOffset2D(-backlash, 0)
    return _x_from_y(face, x0, width, phase)


def _internal_half(z, m, r, backlash):
    """Half-angle of an internal tooth (the material) at radius r. Thinner at the tip."""
    al = math.radians(20.0)
    rp = m * z / 2.0
    rb = rp * math.cos(al)
    inv = lambda a: math.tan(a) - a
    ang = math.acos(min(1.0, rb / max(r, rb * 1.001)))
    h = math.pi / (2.0 * z) - inv(al) + inv(ang)
    if backlash:
        h -= backlash / (2.0 * r)
    return h


def internal_gear_face(z, m, phase_deg, backlash, rim):
    """Internal ring outline in the x-z plane, axis y. Teeth point inward; a rim sits outside the roots.
    One closed inner wire is the tooth boundary, the outer wire is the rim."""
    al = math.radians(20.0)
    rp = m * z / 2.0
    rb = rp * math.cos(al)
    ra = max(rp - m, rb + 0.2)
    rf = rp + 1.25 * m
    ro = rf + rim
    n = 8
    pts = []
    for k in range(z):
        c = math.radians(phase_deg) + 2.0 * math.pi * k / z
        radii = [rf - (rf - ra) * i / n for i in range(n + 1)]
        left = [(r, c - _internal_half(z, m, r, backlash)) for r in radii]
        ha = _internal_half(z, m, ra, backlash)
        tip = [(ra, c - ha + 2.0 * ha * i / 4.0) for i in range(1, 4)]
        right = [(r, c + _internal_half(z, m, r, backlash)) for r in reversed(radii)]
        c2 = c + 2.0 * math.pi / z
        a0 = c + _internal_half(z, m, rf, backlash)
        a1 = c2 - _internal_half(z, m, rf, backlash)
        gap = [(rf, a0 + (a1 - a0) * i / 4.0) for i in range(1, 4)]
        pts += left + tip + right + gap
    inner_pts = [V(r * math.cos(a), 0, -r * math.sin(a)) for r, a in pts]
    inner = Part.Wire(Part.makePolygon(inner_pts + [inner_pts[0]]))
    outer = Part.Wire([Part.makeCircle(ro, V(0, 0, 0), V(0, 1, 0))])
    # A two-wire face comes out invalid for this winding. Cutting the air region out of the
    # rim disc leaves the teeth and the rim.
    return Part.Face(outer).cut(Part.Face(inner))


def _x_internal(teeth, module, phase, x0, width, backlash=0.0, rim=3.2):
    """Internal ring, axis along +x. backlash thins the teeth (wider gaps)."""
    face = internal_gear_face(teeth, module, 0.0, backlash, rim)
    return _x_from_y(face, x0, width, phase)


def arm_output_shaft(p, g):
    """5 mm shaft from the gear's inboard face out to the extension, D-flat on +z where the extension bore has it
    (round for shaft_round_length past the v6 motor face, which is still side_stepper_position + motor_length)."""
    face = p.side_stepper_position + p.motor_length
    shaft = xcyl(2.5, g["xg0"], g["x_end"])
    flat0 = face + p.shaft_round_length
    if flat0 < g["x_end"]:
        shaft = shaft.cut(box(flat0, g["x_end"] + 0.2, -3, 3, 2.5 - p.shaft_flat_depth, 6))
    return shaft


def arm_gear(p, sx):
    """Driven gear on the axle and the shaft the side extension clamps.

    Internal (v8): a ring with inward teeth. A rim bridge, outside the pinion, carries the ring out to a
    skirt that stays outside the holder and lands in a recess in the cap, where a disc joins it to the
    shaft. The motor shaft stops at the teeth, so nothing spinning with the ring crosses it. Print inboard
    face down, shaft up. The skirt steps inward above the tooth bore, and the cap disc bridges from that
    skirt to the shaft; both need a support under them."""
    g = arm_gear_geom(p)
    if arm_internal(p):
        teeth = _x_internal(g["zg"], g["m"], 0.0, g["xg0"], g["xg1"] - g["xg0"], p.gear_backlash / 4)
        # The pinion's back reaches about 42.8 mm from the axle, just inside the root. The bridge that
        # carries the rim outboard stays outside that, and the wide skirt starts clear of the tooth face.
        # The printed main pinion occupies the shell-ring band. Its disc reaches in to about 18 mm from
        # the axle, so the skirt (r ~34..46) cannot cross that band. The hub does. The skirt stops
        # before the band and starts again outboard of it.
        hub = xcyl(8.0, g["xg0"], g["cap1"])
        disc = xannulus(0.0, g["r_out"] + 0.3, g["cap0"], g["cap1"])
        pin0 = p.ring_x - 0.6
        pin1 = p.ring_x + p.ring_width + 0.6
        parts = [teeth, hub, disc, arm_output_shaft(p, g)]

        def span(r0, r1, x0, x1):
            if x1 - x0 < 0.2:
                return None
            return xannulus(r0, r1, x0, x1)

        for x0, x1 in ((g["xg1"] - 0.05, min(g["cap1"], pin0)), (max(g["xg1"] - 0.05, pin1), g["cap1"])):
            parts.append(span(g["rf"] + 0.35, g["ro"], x0, x1))
            parts.append(span(g["r_out"], g["ro"], max(x0, g["xg1"] + 0.15), x1))
        return _mx(fuse([part for part in parts if part is not None]), sx)
    teeth = _x_gear(g["zg"], g["m"], 0.0, g["xg0"], g["xg1"] - g["xg0"])
    return _mx(fuse([teeth, arm_output_shaft(p, g)]), sx)


def arm_pinion(p, sx):
    """15T D-bored pinion with a positive M3 grub-screw retainer.

    The 4 mm inboard hub clears the stock motor boss and stays before the tooth face.
    Tap the radial 2.5 mm pilot M3 and fit an M3x6 cup-point grub screw. Install
    and tighten with the lid removed, before closing the printed shell.
    Print gear face down: the hub grows directly from the gear.
    """
    g = arm_gear_geom(p)
    w = g["xg1"] - g["xg0"]
    teeth = _x_gear(g["zp"], g["m"], p.arm_pinion_phase, g["xg0"], w, p.gear_backlash / 4)
    teeth.translate(V(0, g["y"], g["z"]))
    hub = Part.makeCylinder(7.0, 4.0, V(g["xg0"] - 4.0, g["y"], g["z"]), V(1, 0, 0))
    bore = d_bore(p, V(g["xg0"] - 4.3, g["y"], g["z"]), (1, 0, 0), w + 4.6, g["face"])
    # The stock-length shaft has its D flat beneath the screw station.
    # Its complete diameter remains inboard of the tooth face.
    pilot = Part.makeCylinder(1.25, 9, V(g["xg0"] - 2.0, g["y"], g["z"]), V(0, 0, 1))
    return _mx(fuse([teeth, hub]).cut(bore).cut(pilot), sx)


def arm_pinion_screw(p, sx):
    """M3x6 grub screw envelope; hex socket opens toward +z in neutral pose."""
    g = arm_gear_geom(p)
    s = Part.makeCylinder(1.5, 6.0, V(g["xg0"]-2, g["y"], g["z"]+2.5-p.shaft_flat_depth), V(0,0,1))
    # A hex socket makes the installation/tool approach visible in the CAD.
    pts = [V(g["xg0"]-2+0.9*math.cos(math.radians(a)),
             g["y"]+0.9*math.sin(math.radians(a)), g["z"]+6.0) for a in range(0,360,60)]
    socket = Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,2))
    return _mx(s.cut(socket), sx)


def arm_hatch_geom(p):
    """Right-hand top hatch the side stepper drops through. The throat is the motor body plus clearance.
    A flat pad around the throat, above the holder, is the seat for the lid."""
    c = p.motor_clearance
    y, z = p.arm_axis_y, p.arm_axis_z
    x0 = p.arm_motor_x - c
    x1 = p.arm_motor_x + p.motor_length + c
    y0 = y - 21.15 - c
    y1 = y + 21.15 + c
    # The rim is only a latch: 3.2 mm thick, 2.8 mm past the hole. The old 6.5 mm pad stood well
    # above the holder for no more grip than the hook needs.
    return dict(x0=x0, x1=x1, y0=y0, y1=y1, y=y, z=z, z_top=z + 21.15,
                pad0=5.0, pad1=8.2, margin=2.8, c=c)


def arm_saddle(p):
    """Cradle under each side holder for the lowered motor, tied up into the axle cylinder, plus a flat pad
    around the top hatch for the lid. Frame prints x-up; both are boxes in that orientation and the pad grows
    out of the cradle, so neither is a floating shelf. The hatch cutter opens the middle of the pad."""
    c, w = p.motor_clearance, 1.6
    y, z = p.arm_axis_y, p.arm_axis_z
    g = arm_gear_geom(p)
    h = arm_hatch_geom(p)
    x0 = p.arm_motor_x - w
    # The internal ring spins just outboard of the motor face. Stop the cradle short of it.
    x_far = (g["xg0"] - 0.4) if arm_internal(p) else (g["xg1"] + 0.4)
    x1 = min(x_far, holder_end(p) - p.clip_length - 0.4)
    body = box(x0, x1, y - 21.15 - c - w, y + 21.15 + c + 1.0, z - 21.15 - 8.0 - c - w, 6.0)
    pad = box(h["x0"] - h["margin"], h["x1"] + h["margin"], h["y0"] - h["margin"], h["y1"] + h["margin"],
              h["pad0"], h["pad1"])
    right = fuse([body, pad]).cut(main_drive_clearance(p, gap=0.8))
    left = _mx(fuse([body, pad]), -1)
    return fuse([right, left])


def arm_hatch_passage(p):
    """Vertical columns the side motor, its boss and its pinion travel through, plus the wider recess above
    the pad that the lid drops into. Both sides."""
    g = arm_gear_geom(p)
    h = arm_hatch_geom(p)
    # +y is 1 mm past the motor: the old end-stop tie reached in to y=22.5 and has to be cleared.
    throat = box(h["x0"], h["x1"], h["y0"], h["y1"] + 1.0, h["z_top"] - 0.4, 72.0)
    face = g["face"]
    boss = box(face - 0.3, face + 2.5 + h["c"], h["y"] - 11.0 - h["c"], h["y"] + 11.0 + h["c"],
               h["z"] - 11.0 - h["c"], 72.0)
    pr = g["m"] * (g["zp"] / 2 + 1) + 0.8
    pinion = box(g["xg0"] - 4.4, g["xg1"] + 0.5, h["y"] - max(pr, 8.4), h["y"] + max(pr, 8.4), h["z"] - max(pr, 8.4), 72.0)
    # The shaft between the motor face and the pinion crosses the holder on the way in.
    shaft = box(g["face"] - 0.3, g["xg0"] + 0.2, h["y"] - 3.3, h["y"] + 3.3, h["z"] - 3.3, 72.0)
    # Wider than the lid flange, starting at the pad top, so the flange sits on the pad instead of in the holder.
    recess = box(h["x0"] - h["margin"] + 0.25, h["x1"] + h["margin"] - 0.25,
                 h["y0"] - h["margin"] + 0.25, h["y1"] + h["margin"] - 0.25,
                 h["pad1"] - 0.05, 72.0)
    s = fuse([throat, boss, pinion, shaft, recess])
    return fuse([s, _mx(s, -1)])


def arm_drive_cut(p):
    """Gear clearance, the shaft bore, and the top hatch each side motor drops through.

    The hatch is open upward (+z). Beside it, two pockets in the pad take the lid's snap hooks. The motor
    itself never enters those pockets: they sit outside the body."""
    g = arm_gear_geom(p)
    h = arm_hatch_geom(p)
    x_out = p.side_stepper_position + p.motor_length + p.motor_clearance + 1.0
    if arm_internal(p):
        # Skirt outside the holder, pinion on the motor axis, hub bore on the axle. The joining disc
        # is in the cap, cut by ext_pocket, so the holder wall stays in one piece.
        skirt = xannulus(g["r_out"] - 0.5, g["ro"] + 0.8, g["xg0"] - 0.4, g["cap1"] + 0.3)
        pr = g["m"] * (g["zp"] / 2 + 1) + 0.7
        pin = Part.makeCylinder(max(pr, 8.4), g["xg1"] - g["xg0"] + 4.8, V(g["xg0"] - 4.4, g["y"], g["z"]), V(1, 0, 0))
        hub_bore = xcyl(8.8, g["xg0"] - 0.3, g["cap0"] - 0.05)
        cav = fuse([skirt, pin, hub_bore])
        bore = xcyl(2.5 + 0.45, g["cap0"] - 0.2, x_out)
    else:
        r = g["m"] * (g["zg"] / 2 + 1) + 0.8
        cav = xcyl(r, g["xg0"] - 0.5, x_out)
        bore = xcyl(2.5 + 0.45, g["xg1"] - 0.2, x_out)
    xm = (h["x0"] + h["x1"]) / 2
    reach = h["margin"] + 0.1
    pockets = []
    for s in (1, -1):
        ya, yb = (h["y1"], h["y1"] + reach) if s > 0 else (h["y0"] - reach, h["y0"])
        pockets.append(box(xm - 6.0, xm + 6.0, ya, yb, h["pad0"], h["pad1"] + 1.0))
        # Ledge the hook catches: the outer half of the pocket stays solid, so only the inner half is
        # opened below the pad.
        inner = (h["y1"], h["y1"] + 0.55 * reach) if s > 0 else (h["y0"] - 0.55 * reach, h["y0"])
        pockets.append(box(xm - 6.0, xm + 6.0, inner[0], inner[1], h["pad0"] - 2.2, h["pad0"] + 0.2))
    right = fuse([cav, bore])
    pk = fuse(pockets)
    # Corners that end up free once the hatches are cut, plus the scraps left behind the main holder
    # when it is rolled up over the axle. They carry nothing; drop them.
    island = fuse([box(-18.0, 18.0, 20.0, 26.0, 33.0, 43.0),
                   box(-24.0, 24.0, 41.0, 51.0, 37.0, 48.0),
                   box(-23.0, -17.0, -58.0, -50.0, 30.0, 40.0),
                   box(-50.0, -40.0, -59.0, -49.0, 35.0, 41.0),
                   box(-26.0, -18.0, -59.0, -49.0, 35.0, 41.0),
                   box(-33.0, -30.0, -36.0, -30.0, 71.2, 73.0)])
    # The cradle's back reaches into the side holders. Clear that rim, inboard of the cable post.
    # The low outboard notch stops short of the side-stepper coil. The coil's foot
    # now sits down on the holder there, and this cut used to take that foot.
    x_coil = p.side_winder_x - p.winder_radius - 1.2
    notch_parts = [
        box(30.0, 58.0, p.ws_motor_y0 - 0.8, 33.2, -55.0, 22.0),
        box(-58.0, -30.0, p.ws_motor_y0 - 0.8, 33.2, -55.0, 22.0),
    ]
    # The outboard notch runs from x=58 to the coil. When the coil sits inboard of
    # that (to clear the printed ring) there is nothing out there to protect.
    if x_coil > 58.2:
        notch_parts += [
            box(58.0, x_coil, p.ws_motor_y0 - 0.8, 33.2, -55.0, 12.0),
            box(-x_coil, -58.0, p.ws_motor_y0 - 0.8, 33.2, -55.0, 12.0),
        ]
    notch = fuse(notch_parts)
    # Named front-wall offcut from the main holder, proven disconnected by
    # the saved-shape provenance check (not a latch hook or screw support).
    front_wall_chip=box(30.2,33.4,-43.75,-41.9,49.89,53.43)
    return fuse([right, _mx(right, -1), pk, _mx(pk, -1), arm_hatch_passage(p), island, notch,front_wall_chip])


def main_drive_clearance(p, gap=0.8):
    """Main motor body and main pinion, grown by gap, in the pose the document parts use (tilt about x).
    The right side lid is cut with this: its inboard end sits in the motor and its flange crosses the pinion."""
    R = p.main_motor_radius
    h = 21.15 + gap
    x1 = p.main_motor_front_x + gap
    x0 = p.main_motor_front_x - p.motor_length - gap
    body = box(x0, x1, -R - h, -R + h, -h, h)
    r = p.module_size * (p.pinion_teeth / 2.0 + 1.0) + gap
    gx0 = p.ring_x - gap
    gx1 = p.ring_x + p.ring_width + gap
    teeth = Part.makeCylinder(r, gx1 - gx0, V(gx0, -R, 0), V(1, 0, 0))
    return rx(fuse([body, teeth]), p.main_tilt)


def arm_lid(p, sx):
    """Lid over the side-motor hatch. The flange sits on the pad; the skirt drops into the hole; a hook on each
    long side springs into the pocket and catches under the pad. Take it off by prying a hook out, then lift.
    The motor goes in from above with the lid off. Print flange down (the skirt and hooks stand on it).
    The right lid is notched clear of the main motor and the main pinion."""
    h = arm_hatch_geom(p)
    fit = 0.35
    skirt = box(h["x0"] + fit, h["x1"] - fit, h["y0"] + fit, h["y1"] - fit, h["pad0"] + 0.8, h["pad1"])
    hole = box(h["x0"] + fit + 2.4, h["x1"] - fit - 2.4, h["y0"] + fit + 2.4, h["y1"] - fit - 2.4,
               h["pad0"] + 0.2, h["pad1"] + 0.2)
    flange = box(h["x0"] - h["margin"] + 0.6, h["x1"] + h["margin"] - 0.6,
                 h["y0"] - h["margin"] + 0.6, h["y1"] + h["margin"] - 0.6,
                 h["pad1"], h["pad1"] + 2.4)
    xm = (h["x0"] + h["x1"]) / 2
    reach = h["margin"]
    hooks = []
    for s in (1, -1):
        if s > 0:
            tongue = box(xm - 4.6, xm + 4.6, h["y1"] - 1.2, h["y1"] + reach - 0.35, h["pad0"] + 0.5, h["pad1"])
            lip = box(xm - 4.6, xm + 4.6, h["y1"] + 0.3, h["y1"] + 0.45 * reach, h["pad0"] - 1.6, h["pad0"] + 1.0)
        else:
            tongue = box(xm - 4.6, xm + 4.6, h["y0"] - (reach - 0.35), h["y0"] + 1.2, h["pad0"] + 0.5, h["pad1"])
            lip = box(xm - 4.6, xm + 4.6, h["y0"] - 0.45 * reach, h["y0"] - 0.3, h["pad0"] - 1.6, h["pad0"] + 1.0)
        hooks += [tongue, lip]
    # Three right/four left feet make the lid a motor retainer. The 0.2 mm play permits
    # fitting without allowing the pinion to disengage from the ring.
    # Printed flange down, each foot grows out of the flange; no floating tip.
    feet = []
    for xa in (p.arm_motor_x + 4.0, p.arm_motor_x + p.motor_length - 7.0):
        for ya in (p.arm_axis_y - 14.0, p.arm_axis_y + 10.0):
            # The main motor occupies the rear/-y roof of the right hatch.
            # Its clearance would sever this foot from the flange. Three feet
            # forming a triangle retain the right motor without a floating stub.
            if sx > 0 and xa == p.arm_motor_x + 4.0 and ya == p.arm_axis_y - 14.0:
                continue
            feet.append(box(xa, xa+3.0, ya, ya+4.0,
                            p.arm_axis_z+21.15+0.2, h["pad1"]+0.1))
    s = _mx(fuse([skirt.cut(hole), flange] + hooks + feet), sx)
    s = s.cut(main_drive_clearance(p))
    return s


# ---------------------------------------------------------------- side motor shaft extension
def xcyl(r, x0, x1):
    return Part.makeCylinder(r, x1 - x0, V(x0, 0, 0), V(1, 0, 0))


def xannulus(r0, r1, x0, x1):
    """Solid along +x from r0 to r1. r0 <= 0 is a solid disc."""
    outer = Part.makeCylinder(r1, x1 - x0, V(x0, 0, 0), V(1, 0, 0))
    if r0 <= 0.05:
        return outer
    inner = Part.makeCylinder(r0, x1 - x0 + 2, V(x0 - 1, 0, 0), V(1, 0, 0))
    return outer.cut(inner)


def arm_x(p):
    """Axial stations of the arm interface: hub inner face, spigot shoulder, spigot top, hub pocket floor, hub outer face."""
    xs = p.outer_ball_radius + p.arm_gap
    x_fl = xs + p.arm_hex_length
    return xs, xs - p.arm_seat_gap, x_fl - 0.5, x_fl, x_fl + 2.5


def ext_x(p):
    face = p.side_stepper_position + p.motor_length
    x0 = face + 2.5 + 0.4
    return face, x0, x0 + p.ext_flange_thickness, arm_x(p)[2]


def keyed_hex_wire(p, af, x):
    """Hex (corners at +-z) with the -z corner cut off, so the arm fits in one orientation only."""
    R = af / math.sqrt(3)
    t = R - p.arm_key_depth * af / p.arm_spigot_af
    s = (t - 0.5 * R) / (0.5 * R)
    yk = 0.5 * math.sqrt(3) * R * (1 - s)
    pts = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a))) for a in (30, 90, 150, 210)]
    pts += [(-yk, -t), (yk, -t), (R * math.cos(math.radians(330)), R * math.sin(math.radians(330)))]
    return Part.makePolygon([V(x, y, z) for y, z in pts] + [V(x, pts[0][0], pts[0][1])])


def taper_hex(p, x0, x1):
    x_sh = arm_x(p)[1]
    af = lambda x: p.arm_spigot_af - 2 * math.tan(math.radians(p.arm_taper)) * (x - x_sh)
    return Part.makeLoft([keyed_hex_wire(p, af(x0), x0), keyed_hex_wire(p, af(x1), x1)], True, True)


def pin_geom(p):
    xs = arm_x(p)[0]
    rp = p.arm_pin_diameter / 2; h = p.arm_snap_depth; rb = rp + 0.2
    x_t = xs - 0.7
    x_g1 = x_t + 0.5 + 2 * h - p.arm_snap_preload
    return rp, h, rb, x_t, x_t - 0.3, x_g1, rp + h + 0.2


def bearing_x(p):
    """Inner and outer face of the pole bearing: pressed against the bottom of the printed shell seat."""
    xo = p.pole_bearing_x + p.pole_bearing_width
    return xo - p.bearing_width, xo


def pole_adapter(p, sx):
    """Ring that pops into the printed shell seat (sized for pole_bearing_od) and takes the bearing actually used;
    the part standing proud of the housing face is a flange that stops it walking outwards. Print flange down."""
    xi, xo = bearing_x(p)
    ri = p.bearing_od / 2 + p.bearing_seat_fit
    ring = fuse([xcyl(p.pole_bearing_od / 2, p.pole_bearing_x - 0.01, xo),
                 xcyl(p.pole_bearing_od / 2 + p.housing_wall - 0.5, xi, p.pole_bearing_x)])
    s = ring.cut(xcyl(ri, xi - 1, xo + 1))
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


# Neck outside the hub. Two flats let a thick C slide on. A 45 deg head past the neck stops it
# walking off the end. Print the extension with the axle vertical and the head up.
NECK_R = 2.4
NECK_FLAT = 1.7
CLAMP_R = 5.0
CLAMP_BORE = 2.60
CLAMP_MOUTH = 2.12


def clamp_x(p):
    """Neck start, neck end, head tip. Just outboard of the arm hub."""
    x_o = arm_x(p)[4]
    a = x_o + 0.6
    b = a + 3.6
    return a, b, b + (CLAMP_R - NECK_R)


def neck_solid(x0, x1):
    cyl = xcyl(NECK_R, x0, x1)
    flats = fuse([box(x0 - 0.2, x1 + 0.2, NECK_FLAT, 8, -8, 8),
                  box(x0 - 0.2, x1 + 0.2, -8, -NECK_FLAT, -8, 8)])
    return cyl.cut(flats)


def side_ext(p, sx):
    """Keyed shaft extension with a removable M3x10/washer end retainer.

    The original integral head was larger than the 608 bore and the arm throat,
    trapping both mating parts. The new 4.8 mm tail stops flush with the arm's
    outside face. Slide the bearing on first, then the arm; fit the washer/screw last.
    Print along x with the threaded tail upward; the axial pilot is open at the top.
    """
    face, x0, xf, x_st = ext_x(p)
    xs, x_sh = arm_x(p)[:2]
    xj = bearing_x(p)[0]
    rj = p.bearing_bore / 2 - p.bearing_shaft_fit
    end = arm_x(p)[4]
    body = fuse([xcyl(p.ext_od / 2, x0, xj), xcyl(rj, xj - 0.01, x_sh),
                 taper_hex(p, x_sh - 0.01, x_st), xcyl(NECK_R, x_st - 0.01, end)])
    xbore = p.side_stepper_position + p.motor_length + 23.5 + 0.5
    bore = d_bore(p, V(x0 - 1, 0, 0), (1, 0, 0), xbore - (x0 - 1), face)
    rs = 2.5 + p.shaft_bore_fit
    bore = bore.fuse(Part.makeCone(rs, 0.2, rs - 0.2, V(xbore, 0, 0), V(1, 0, 0)))
    pilot = xcyl(1.25, end - 10.5, end + 0.3)
    s = body.cut(fuse([bore, pilot]))
    return _mx(s, sx)


def arm_retainer(p, sx):
    """M3x10 screw and OD9/ID3.4 x0.8 washer, installed after bearing and arm.

    Nominal envelopes omit the threads; the 2.5 mm pilot forms threads in the
    printed extension. The washer seats on the tail and captures the arm face.
    This is hardware, not a printed part.
    """
    end = arm_x(p)[4]
    washer = xcyl(4.5, end, end + 0.8).cut(xcyl(1.7, end - 0.1, end + 1.0))
    bolt = fuse([xcyl(1.5, end + 0.8 - 10.0, end + 0.8),
                 xcyl(2.8, end + 0.8, end + 3.0)])
    return _mx(fuse([washer, bolt]), sx)


def axle_clamp(p, sx):
    """Thick C on the neck outside the hub. Push it on across the flats. The 45 deg head stops it sliding off
    the end. Print it flat. No closed hole."""
    xa, xb, _xh = clamp_x(p)
    ring = xcyl(CLAMP_R, xa + 0.25, xb - 0.25).cut(xcyl(CLAMP_BORE, xa - 1, xb + 1))
    mouth = box(xa - 1, xb + 1, -CLAMP_R - 1, CLAMP_R + 1, -CLAMP_R - 1, -CLAMP_MOUTH)
    s = ring.cut(mouth)
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def arm(p, sx):
    """Push-on arm: hub with the matching keyed taper pocket. The hub end is a straight hole the neck passes
    through. A removable M3 screw and OD9 washer hold it. Prints outer face down. No snap pin, no groove."""
    xs, _x_sh, _x_st, x_fl, x_o = arm_x(p)
    rh = p.arm_hub_od / 2; rt = p.arm_width / 2; L = p.arm_length - rt
    xp = x_o - p.arm_thickness
    D = L; sphi = (rh - rt) / D; cphi = math.sqrt(1 - sphi * sphi)
    tang = [(side * rh * cphi, -rh * sphi) for side in (1, -1)]
    tang = [tang[0], (rt * cphi, -L - rt * sphi), (-rt * cphi, -L - rt * sphi), tang[1]]
    plate = fuse([prism(tang, "yz", xp, x_o), Part.makeCylinder(rt, x_o - xp, V(xp, 0, -L), V(1, 0, 0))])
    rib_w = 1.5
    rib = prism([(xp + 0.01, -rh + 1), (xs + 0.5, -rh + 1), (xp + 0.01, -L + 1)], "xz", -rib_w, rib_w)
    hub = Part.makeCylinder(rh, x_o - xs, V(xs, 0, 0), V(1, 0, 0))
    hole = fuse([taper_hex(p, xs - 1, x_fl), xcyl(CLAMP_BORE, x_fl - 0.2, x_o + 1)])
    s = fuse([hub, plate, rib]).cut(hole)
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def ext_pocket(p, sx):
    """Cap cutter: the extension flange pocket, and the swing arm's keep-out where the arm's ends pass the cap."""
    if arm_internal(p):
        he = holder_end(p)
        # Recess in the cap's inboard face for the disc that joins the internal ring to the shaft.
        # Open on that face. Not a pocket hidden behind a smaller bore.
        s = xcyl(p.side_holder_radius + 1.8, he - 0.05, he + 2.4)
        s = s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s
    else:
        s = Part.makeSphere(0.01, V(0, 0, 200))
    return fuse([s, arm_sweep(p).common(box(0, 200, -200, 200, -200, 200) if sx > 0 else box(-200, 0, -200, 200, -200, 200))])


# ---------------------------------------------------------------- shell equator twist joint
def joint_geom(p):
    rb = p.inner_ball_radius - p.joint_bore_inset
    rc1 = rb - p.joint_fit
    rc0 = rc1 - p.joint_collar_thickness
    rl = rb - p.joint_lug_depth
    rs = rl - p.joint_fit
    xl0 = -p.joint_length / 2 - p.joint_lug_length / 2
    return rb, rc1, rc0, rl, rs, xl0, xl0 + p.joint_lug_length


def joint_angles(p):
    n = int(p.joint_lugs)
    return [p.joint_angle_offset + i * 360.0 / n for i in range(n)]


def revolve_xr(pts):
    w = Part.makePolygon([V(x, r, 0) for x, r in pts] + [V(pts[0][0], pts[0][1], 0)])
    return Part.Face(w).revolve(V(0, 0, 0), V(1, 0, 0), 360)


def joint_collar(p):
    """Collar on the right half reaching into the left half: L-slots for the lugs, a flexing tongue with a click ridge."""
    rb, rc1, rc0, rl, rs, xl0, xl1 = joint_geom(p)
    L, f, sl = p.joint_length, p.joint_fit, p.joint_slit
    ro = p.outer_ball_radius
    ch = 0.8
    collar = revolve_xr([(-L, rc0), (-L, rc1 - ch), (-L + ch, rc1), (0, rc1), (0, ro + 1), (3, ro + 1), (3, rc0)])
    collar = collar.common(Part.makeSphere(ro))
    w, tw = p.joint_lug_angle, p.joint_twist
    fa = math.degrees(f / rb)
    rw = p.joint_detent_angle
    cuts, ridges = [], []
    for a in joint_angles(p):
        cuts.append(sector(rs, ro + 1, a - tw - w / 2 - fa, a - tw + w / 2 + fa, -L - 1, xl1 + f))
        cuts.append(sector(rs, ro + 1, a - tw - w / 2 - fa, a + w / 2 + fa, xl0 - 0.1, xl1 + f))
        ta0 = a - tw + w / 2 + fa + 0.5
        ta1 = a - w / 2 + 2.0
        cuts.append(sector(rc0 - 1, ro + 1, ta0, ta1, xl0 - 0.1 - sl, xl0 - 0.1))
        cuts.append(sector(rc0 - 1, ro + 1, ta0, ta1, xl1 + f, xl1 + f + sl))
        cuts.append(sector(rc0 - 1, rs + 0.01, ta1, ta1 + math.degrees(sl / rc0), xl0 - 0.1 - sl, xl1 + f + sl))
        half = math.radians(rw / 2) * rs
        tri = prism([(rs - 0.3, -half), (rs - 0.3, half), (rl + p.joint_detent, 0)], "yz", xl0, xl1)
        tri.rotate(V(0, 0, 0), V(1, 0, 0), a - w / 2 - fa - rw / 2)
        ridges.append(tri)
    return collar.cut(fuse(cuts)).fuse(fuse(ridges)).removeSplitter()


def joint_lugs(p):
    """Bore band and inward lugs on the left half."""
    rb, rc1, rc0, rl, rs, xl0, xl1 = joint_geom(p)
    L = p.joint_length
    band = xcyl(rb + 1.5, -L - 0.5, 0).cut(xcyl(rb, -L - 0.5, 0)).common(Part.makeSphere(p.outer_ball_radius))
    w = p.joint_lug_angle
    lugs = [sector(rl, rb + 0.6, a - w / 2, a + w / 2, xl0, xl1) for a in joint_angles(p)]
    return fuse([band] + lugs)


def joint_bore(p):
    rb = joint_geom(p)[0]
    return xcyl(rb, -p.joint_length - 0.5, 0.01)


def joint_sweep(p):
    rc0 = joint_geom(p)[2]
    return xcyl(130, -p.joint_length - 1, 4).cut(xcyl(rc0 - p.rotation_gap, -p.joint_length - 1, 4))


# ---------------------------------------------------------------- electronics
BOARDS = ("cnc", "steck", "stepdown")


def board(p, k):
    g = lambda n: getattr(p, f"{k}_{n}")
    try:
        grip = g("grip")
    except AttributeError:
        grip = p.pcb_thickness
    return dict(L=g("len"), wb=g("wid"), T=g("height"), F=g("free"), xc=g("x"), s=g("s"), d0=g("d"), th=g("tilt"), grip=grip)


def rot(th):
    return App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), -th))


def placed(sh, th):
    sh = sh.copy(); sh.Placement = rot(th).multiply(sh.Placement); return sh


def ends(b):
    return b["xc"] - b["L"] / 2, b["xc"] + b["L"] / 2, b["s"] - b["wb"] / 2, b["s"] + b["wb"] / 2


def pcb_n(p, b):
    """Back and front of the gripped slab: the PCB, or the whole block for a breadboard ({k}_grip)."""
    n0 = b["d0"] + p.tray_ledge + p.pcb_groove_fit
    return n0, n0 + b["grip"]


def slides_vertically(b):
    """Boards steeper than about 49 deg slide in from the top along their width; flatter boards slide along x."""
    return abs(math.sin(math.radians(b["th"]))) > 0.75


def hull_2d(pts):
    """Convex hull of 2D points, counter-clockwise."""
    pts = sorted(set(pts))
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in pts:
        while len(lo) > 1 and cr(lo[-2], lo[-1], q) <= 0: lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(hi) > 1 and cr(hi[-2], hi[-1], q) <= 0: hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def bx(a0, a1, b0, b1, c0, c1):
    return box(min(a0, a1), max(a0, a1), min(b0, b1), max(b0, b1), min(c0, c1), max(c0, c1))


def rail_u(p, b, sg, ua, ub, snap):
    """Wall along x holding one long PCB edge in a groove with a 45 deg roof (prints without support)."""
    n0, n1 = pcb_n(p, b); f = p.pcb_groove_fit; gd = p.pcb_groove_depth; bf = p.board_fit
    u0, u1, v0, v1 = ends(b)
    e = v1 if sg > 0 else v0
    a_in, a_back, a_out = e - sg * gd, e + sg * bf, e + sg * (bf + p.tray_wall)
    nb = n0 - f - p.tray_lip_thickness
    nt = n1 + f + gd + bf + p.tray_lip_thickness
    s = bx(ua, ub, a_in, a_out, nb, nt)
    ge = u1 + bf
    cut = [bx(ua - 1, ge, a_in - sg * 0.1, a_back, n0 - f, n1 + f)]
    R = rot(b["th"]); vz, nz = R.multVec(V(0, 1, 0)).z, R.multVec(V(0, 0, 1)).z
    if (-sg * vz - nz) / math.sqrt(2) > -0.72:
        # 45 deg roof over the groove, left out where it would face straight down
        cut.append(prism([(a_in - sg * 0.1, n1 + f - 0.01), (a_back, n1 + f - 0.01), (a_in - sg * 0.1, n1 + f + gd + bf + 0.1)],
                         "yz", ua - 1, ge))
    s = s.cut(fuse(cut))
    if snap:
        s = s.fuse(prism([(u0 - bf - 1.7, a_back + sg * 0.2), (u0 - bf, e - sg * p.board_snap_height), (u0 - bf, a_back + sg * 0.2)],
                         "xy", n0 - f, n1 + f))
    return s, (min(a_in, a_out), max(a_in, a_out), nb, nt)


def column_v(p, b, sg, solid=False):
    """Upright column holding one board end in a groove (PCB edge, or the breadboard's whole thickness); top part
    is a flexing finger with a snap hook. solid: plain column ending at the board top (the board area is printed
    with it)."""
    n0, n1 = pcb_n(p, b); f = p.pcb_groove_fit; gd = p.pcb_groove_depth; bf = p.board_fit
    u0, u1, v0, v1 = ends(b)
    up = -math.sin(math.radians(b["th"])) > 0
    vt, vb = (v1, v0) if up else (v0, v1)
    dv = 1 if up else -1
    e = u1 if sg > 0 else u0
    sl = p.snap_slit; hk = p.snap_hook_length
    a_in, a_back = e - sg * gd, e + sg * bf
    a_fing = e + sg * (bf + 1.2)
    a_out = a_fing + sg * (sl + 2.0)
    nb = n0 - f - p.tray_lip_thickness; nt = n1 + f + p.tray_lip_thickness
    v_lo = vb - dv * (f + p.board_stop)
    v_hi = vt + dv * (f + hk + 1)
    if solid:
        v_hi = vt
        geo = dict(a_in=a_in, a_back=a_back, a_out=a_out, nb=nb, nt=nt, v_lo=v_lo, v_hi=v_hi, root=vt, dv=dv)
        return bx(a_in, a_out, v_lo, v_hi, nb, nt), geo
    col = bx(a_in, a_out, v_lo, v_hi, nb, nt)
    groove = bx(a_in - sg * 0.1, a_back, vb - dv * f, v_hi + dv, n0 - f, n1 + f)
    slit = bx(a_fing, a_fing + sg * sl, vt + dv * (f - p.snap_finger_length), v_hi + dv, nb - 1, nt + 1)
    hook = prism([(a_back + sg * 0.2, vt + dv * f), (e - sg * p.board_snap_height, vt + dv * f), (a_back + sg * 0.2, vt + dv * (f + hk))],
                 "xy", n0 - f, n1 + f)
    geo = dict(a_in=a_in, a_back=a_back, a_out=a_out, nb=nb, nt=nt, v_lo=v_lo, v_hi=v_hi, root=vt + dv * (f - p.snap_finger_length), dv=dv)
    return col.cut(fuse([groove, slit])).fuse(hook), geo


def frame_refs(p):
    c, w = p.motor_clearance, p.motor_wall
    return dict(main_back=p.main_motor_front_x - p.motor_length - c - p.motor_back_wall, main_top=21.15 + c + w,
                cyl_end=p.side_stepper_position - c - p.motor_back_wall, R=p.side_holder_radius)


def arch_ribbon(supports, h0, w):
    """(x, h) outline of a w-thick strip resting flat on the support intervals and rising at 45 deg between them."""
    under = []
    for i, (a, b) in enumerate(supports):
        under += [(a, h0), (b, h0)]
        if i + 1 < len(supports):
            m = (b + supports[i + 1][0]) / 2
            under.append((m, h0 + (m - b)))
    return under + [(x, h + w) for x, h in reversed(under)]


def cnc_arch_foot(p):
    """z where the CNC stand's +y wall sits on the side holder cylinders."""
    R = p.side_holder_radius
    y = ends(board(p, "cnc"))[3] + p.board_fit + p.tray_wall
    return math.sqrt(R * R - y * y) - 1.0


def cnc_stand(p):
    """Two groove walls: -y on the main-motor holder and the left side holder, +y arching between the side
    holder cylinders over the weight-shift motor's travel."""
    b = board(p, "cnc"); th = b["th"]; bf = p.board_fit
    u0, u1, v0, v1 = ends(b)
    F = frame_refs(p); R = F["R"]; ce = -F["cyl_end"]
    # entry end kept short: the left flank winder's cable coil sits just beyond it
    ua, ub = u0 - bf - 2, u1 + bf + p.tray_wall
    wm, (m_lo, m_hi, nb, nt) = rail_u(p, b, -1, ua, ub, True)
    wp, (p_lo, p_hi, _, _) = rail_u(p, b, 1, ua, ub, False)
    top = nb + 0.1
    parts = [wm, wp]
    # -y wall: on the (tilted) main-motor holder roof, 45 deg arch to the side holder, thin foot on the side holder cylinder
    zl = F["main_top"] - 0.5; xb = F["main_back"] + 0.5
    zf = main_roof_z(p, m_lo) - 0.5
    xf = p.main_motor_front_x + p.motor_clearance + p.motor_front_wall
    parts.append(bx(F["main_back"], min(ub, xf), m_lo, m_hi, zf, top))
    if ub > xf:
        parts.append(prism([(xf - 0.5, zf), (xf, zf), (ub, zf + (ub - xf)), (ub, top), (xf - 0.5, top)], "xz", m_lo, m_hi))
    x_ap = xb - (nb - 0.3 - zl)
    parts.append(prism([(ce, nb - 0.3 - (x_ap - ce)), (x_ap, nb - 0.3), (xb, zl), (xb, top), (ce, top)], "xz", m_lo, m_hi))
    ys = -(R - 0.15)
    parts.append(bx(ua, ce + 0.5, ys, m_hi, 0, top))
    parts.append(prism([(ys, 4.0), (m_lo, 4.0 + (ys - m_lo)), (m_lo, top), (ys, top)], "yz", ua, ce + 0.5))
    # +y wall: on both side holder cylinders, 45 deg arch up to the rail in between
    zc = cnc_arch_foot(p)
    h = top - zc
    parts.append(bx(ua, ce + 0.5, p_lo, p_hi, zc, top))
    parts.append(prism([(ce, zc), (ce + 0.5, zc), (ce + 0.5 + h, top), (-ce - 0.5 - h, top), (-ce - 0.5, zc), (-ce, zc),
                        (-ce, top + 0.1), (ce, top + 0.1)], "xz", p_lo, p_hi))
    if ub > F["cyl_end"]:
        parts.append(bx(F["cyl_end"] - 0.5, ub, p_lo, p_hi, zc, top))
    s = fuse(parts)
    # entry end of the -y wall becomes a tall finger carrying the snap nub
    zr = math.sqrt(R * R - m_hi ** 2) + 0.5
    s = s.cut(bx(u0 + 6, u0 + 6 + p.snap_slit, m_lo - 1, m_hi + 1, zr, nt + 1))
    return placed(s, th)


def steck_stand(p):
    """Two upright columns tied by bars behind the board area, carrying the ESP32-S3 mount between them; the u1
    column is tied into the main-motor holder's back wall, the u0 column onto the left side holder."""
    b = board(p, "steck"); th = b["th"]; bf = p.board_fit
    u0, u1, v0, v1 = ends(b)
    F = frame_refs(p)
    cm, gm = column_v(p, b, -1, solid=True)
    cp, gp = column_v(p, b, 1, solid=True)
    parts = [placed(cm, th), placed(cp, th)]
    R = rot(th)
    ys = [R.multVec(V(0, 0, n)).y for n in (gm["nb"], gm["nt"])]
    y_back, y_front = max(ys), min(ys)
    outer = [(gm["a_out"], u0 - bf), (u1 + bf, gp["a_out"])]
    # 45 deg arches behind the board (clear of solder joints) between the columns, on 45 deg brackets
    yb0, yb1 = y_back + 1.0, y_back + 4.0; w = 5.66
    sup = [tuple(sorted(o)) for o in outer]
    for zb in (-22.0, 8.0):
        parts.append(prism(arch_ribbon(sup, zb, w), "xz", yb0, yb1))
        for xa, xb in sup:
            d = yb1 - y_back + 0.3
            parts.append(prism([(y_back - 0.3, zb - d), (yb1, zb), (yb1, zb + w), (y_back - 0.3, zb + w)], "yz", xa, xb))
    # u1 column tied into the main-motor holder back wall, u0 column tied onto the left side holder
    parts.append(bx(gp["a_out"] - 0.5, F["main_back"] + 0.5, y_front, y_back, -F["main_top"] + 0.5, F["main_top"] - 2.5))
    xa, xb = outer[0]
    yc = -(F["R"] - 1.75)
    parts.append(prism([(y_back - 0.5, -8.0), (y_back - 0.5, 8.0), (yc, 8.0), (yc, -8.0 + (yc - y_back + 0.5))], "yz", xa, xb))
    stand = fuse(parts)
    return stand


def stepdown_stand(p):
    """Board lies near the ball wall at its tilt, above the swing arm's sweep. It slides in along +x from
    the -x end between two groove rails that hang between end plates on the side holder cylinders: the -x plate has
    a window for the board, the rails' closed +x ends are the stop. The -v rail is not tied to the -x plate, so it
    is a long finger whose snap nub catches the board's -x edge; pull its free end outwards to slide the board back
    out."""
    b = board(p, "stepdown"); th = b["th"]
    if slides_vertically(b):
        return stepdown_columns(p)
    bf, tw = p.board_fit, p.tray_wall
    u0, u1, v0, v1 = ends(b)
    ua, ub = u0 - bf - tw, u1 + bf + tw
    wm, (m_lo, m_hi, nb, nt) = rail_u(p, b, -1, ua, ub, True)
    wp, (p_lo, p_hi, _, _) = rail_u(p, b, 1, ua, ub, False)
    Rt = rot(th); r = frame_refs(p)["R"] - 1.0
    wpt = lambda v, n: (lambda q: (q.y, q.z))(Rt.multVec(V(0, v, n)))
    cyl = lambda a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    # landing angles on the cylinder (from +y towards +z): above ~42 deg the plate reaches the CNC board's slide
    # path; whatever the swing arm sweeps is cut off with the frame's keep-out
    outline = hull_2d([wpt(v, n) for v in (m_lo, p_hi) for n in (nb, nt)] + [cyl(42.0), cyl(30.0)])
    plates = [prism(outline, "yz", ua - tw, ua + 0.5), prism(outline, "yz", ub - 0.5, ub + tw)]
    ntop = b["d0"] + p.tray_ledge + b["T"]
    window = placed(bx(ua - tw - 1, ua + 0.6, m_lo - 0.6, v1 + bf + 0.2, nb - 1.0, ntop + 0.7), th)
    return fuse([placed(wm, th), placed(wp, th), fuse(plates).cut(window)])


def stepdown_columns(p):
    """Board leaning back steeply: two groove rails rise at the tilt angle from 45 deg struts on the side holder
    cylinders; it slides in from the top."""
    b = board(p, "stepdown"); th = b["th"]
    R = rot(th); r = frame_refs(p)["R"] - 1.0

    def down(y, z):
        """Follow 45 deg down towards -y until 1 mm inside the holder cylinder."""
        s = y + z
        t = (s - math.sqrt(s * s - 2 * (y * y + z * z - r * r))) / 2
        return y - t, z - t

    parts = []
    for sg in (-1, 1):
        col, g = column_v(p, b, sg)
        parts.append(placed(col, th))
        xa, xb = sorted((g["a_in"], g["a_out"]))
        c0, c1 = [R.multVec(V(0, g["v_lo"], n)) for n in (g["nb"], g["nt"])]
        pts = [(c0.y, c0.z), (c1.y, c1.z), down(c1.y, c1.z), down(c0.y, c0.z)]
        parts.append(prism(pts, "yz", xa, xb))
    return fuse(parts)


def fixed_trays(p):
    return fuse([cnc_stand(p), steck_stand(p), esp_mount(p), stepdown_stand(p)])


def board_box(p, k, free=False):
    """Board model: PCB slab plus a component block kept clear of the gripped edges; or its free space. A solid
    block (breadboard, gripped over its whole thickness) has no component block, and its free space stays clear of
    the stand's front lips over the gripped edges."""
    b = board(p, k)
    u0, u1, v0, v1 = ends(b)
    n0, n1 = pcb_n(p, b)
    ntop = max(b["d0"] + p.tray_ledge + b["T"], n1)
    solid = ntop - n1 < 0.5
    if free:
        gi = p.pcb_groove_depth + p.board_fit if solid else 0.0
        if slides_vertically(b):
            return placed(box(u0 + gi, u1 - gi, v0, v1, ntop, ntop + b["F"]), b["th"])
        return placed(box(u0, u1, v0 + gi, v1 - gi, ntop, ntop + b["F"]), b["th"])
    slab = box(u0, u1, v0, v1, n0, n1)
    if solid:
        return placed(slab, b["th"])
    ko = p.board_edge_keepout
    if slides_vertically(b):
        comp = box(u0 + ko, u1 - ko, v0, v1, n1, ntop)
    else:
        comp = box(u0, u1, v0 + ko, v1 - ko, n1, ntop)
    return placed(slab.fuse(comp), b["th"])


def two_stepper_driver_boards(p):
    """Two stepper-driver boards in the existing CNC tray.

    The printed rails stay on the old 69 x 54 mm envelope. Each board is
    66 mm long and 24 mm wide, with a 6 mm gap between them. Component
    height is the tray's existing height, so nothing new hangs into the swing.
    """
    b = board(p, "cnc")
    u0, u1, v0, v1 = ends(b)
    n0, n1 = pcb_n(p, b)
    ntop = max(b["d0"] + p.tray_ledge + b["T"], n1)
    gap = 6.0
    ua, ub = u0 + 1.5, u1 - 1.5
    w = (v1 - v0 - gap) / 2.0
    mid = (v0 + v1) / 2.0
    ko = p.board_edge_keepout
    parts = []
    for sg in (-1, 1):
        vc = mid + sg * (w + gap) / 2.0
        va, vb = vc - w / 2.0, vc + w / 2.0
        slab = box(ua, ub, va, vb, n0, n1)
        comp = box(ua + ko, ub - ko, va + ko, vb - ko, n1, ntop)
        parts.append(slab.fuse(comp))
    return placed(fuse(parts), b["th"])


ESP_WEB = 2.0
# Espressif ESP32-S3-DevKitC-1, PCB drawing V1.1. Replaces the NodeMCU even if
# the document still carries the old esp_len / esp_wid values.
ESP32_S3_LEN = 62.74
ESP32_S3_WID = 25.40
ESP32_S3_PINS = 22
ESP32_S3_ROW = 22.86


def esp_geom(p):
    """ESP32-S3-DevKitC-1 on the adapter, in the Steckboard stand's board frame (u along x, v up the stand, n out of
    it): components face the stand, header pins point out. Returns uc, half width, v bottom/top, PCB back/front."""
    b = board(p, "steck")
    u0, u1, v0, v1 = ends(b)
    n0 = pcb_n(p, b)[0]
    ve1 = v1 - p.esp_top_gap
    e0 = n0 + ESP_WEB + 0.5 + p.esp_comp_height
    return (u0 + u1) / 2, ESP32_S3_WID / 2, ve1 - ESP32_S3_LEN, ve1, e0, e0 + p.pcb_thickness


def esp_board(p):
    """ESP32-S3-DevKitC-1: 62.74 x 25.40 mm, two rows of 22 pins, 22.86 mm apart."""
    uc, hw, ve0, ve1, e0, e1 = esp_geom(p)
    vc, hl = (ve0 + ve1) / 2, (ESP32_S3_PINS - 1) * 2.54 / 2
    row = ESP32_S3_ROW / 2
    parts = [box(uc - hw, uc + hw, ve0, ve1, e0, e1),
             box(uc - hw + 2.0, uc + hw - 2.0, vc - hl, vc + hl, e0 - p.esp_comp_height, e0)]
    for sg in (-1, 1):
        x = uc + sg * row
        parts += [box(x - 1.27, x + 1.27, vc - hl, vc + hl, e1, e1 + 2.5),
                  box(x - 0.32, x + 0.32, vc - hl, vc + hl, e1 + 2.5, e1 + p.esp_pin_height)]
    return placed(fuse(parts), board(p, "steck")["th"])


ESP_FINGER_SLOPE = 0.7  # du/dn of the snap fingers' undersides: 55 deg overhang from the vertical in x-up print


def esp_mount(p):
    """ESP32-S3-DevKitC-1 holder printed with the frame between the Steckboard stand's columns: a web the component side faces,
    four corner rests (mounting holes, no parts), side guides at both ends, a rigid lip over the bottom end and two
    snap fingers either side of the USB socket over the top end (bottom end in under the lip, press the top end
    in). The frame prints x-up (u up here): the -u guides and the lip get 45 deg gussets down to the columns and
    the fingers' undersides rise from their roots; only the two small +u rests need a support (no room for a
    gusset next to the ESP's buttons)."""
    b = board(p, "steck")
    u0, u1, v0, v1 = ends(b)
    n0, n1 = pcb_n(p, b)
    uc, hw, ve0, ve1, e0, e1 = esp_geom(p)
    f, bf, sn, gd = p.pcb_groove_fit, p.board_fit, p.board_snap_height, p.pcb_groove_depth
    W = ESP_WEB
    hu = (u1 - u0) / 2
    so = hw + bf
    wo = min(so + 1.2, hu - gd - 0.3)
    nt = n1 + f + p.tray_lip_thickness
    lip0, lip1 = e1 + f, e1 + f + 1.5
    fv0, fv1 = ve1 + bf, ve1 + bf + 1.0
    hook_top = lip0 + 0.4 + sn + bf
    nf = hook_top + 0.6
    u_col = u0 + gd
    gus = lambda ua, n1_, va, vb: prism([(ua + 0.01, nt - 0.01), (ua + 0.01, n1_), (ua - (n1_ - nt), nt - 0.01)], "xz", va, vb)
    parts = [box(u0, u1, v0, v1, n0, n0 + W)]
    for sg in (-1, 1):
        a, c = sorted((uc + sg * so, uc + sg * wo))
        for va, vb in ((ve0 - bf - 2.0, ve0 + 6), (ve1 - 6, ve1)):
            parts.append(box(a, c, va, vb, n0, e1 + 0.5))
            if sg < 0:
                parts.append(gus(a, e1 + 0.5, va, vb))
        a, c = sorted((uc + sg * 12.5, uc + sg * so))
        for va, vb in ((ve0, ve0 + 3.5), (ve1 - 3.5, ve1)):
            parts.append(box(a, c, va, vb, n0, e0))
    # snap fingers: + one starts beside the USB slot, - one beside the column; hooks only where the finger is
    for ur, ue in ((uc + 6.6, uc + hw), (u_col + 0.6, uc - 7.0)):
        lo = lambda n: ur + ESP_FINGER_SLOPE * (n - n0)
        sec = [(ur, n0), (ue, n0), (ue, nf), (lo(nf), nf)] if ue > lo(nf) else None
        if sec is None:
            continue
        reach = prism(sec, "xz", ve1 - sn - 0.5, fv1)
        parts += [prism(sec, "xz", fv0, fv1),
                  prism([(fv0 + 0.01, lip0), (ve1 - sn, lip0), (ve1 - sn, lip0 + 0.4), (fv0 + 0.01, hook_top)], "yz",
                        uc - 30, uc + 30).common(reach)]
    parts += [box(uc - wo, uc + wo, ve0 - bf - 2.0, ve0 - bf, n0, lip1), gus(uc - wo, lip1, ve0 - bf - 2.0, ve0 - bf),
              box(uc - so, uc + so, ve0 - bf - 0.01, ve0 + 1.0, lip0, lip1)]
    cuts = [box(uc - 9, uc + 9, ve0 - bf - 1.0, ve0 + 0.01, n0 + W, e0 - f),
            box(u_col + 0.01, u1 - gd - 0.01, fv1, v1 + 1, n0 - 1, n0 + W + 0.01),
            box(uc - 6.5, uc + 6.5, fv0, v1 + 1, n0 - 1, n0 + W + 0.01)]
    return placed(fuse(parts).cut(fuse(cuts)), b["th"])


def esp_free(p):
    """Keep-out in front of the ESP32-S3: 14 mm Dupont housings on both header rows."""
    uc, hw, ve0, ve1, e0, e1 = esp_geom(p)
    vc, hl = (ve0 + ve1) / 2, (ESP32_S3_PINS - 1) * 2.54 / 2
    row = ESP32_S3_ROW / 2
    rows = [box(uc + sg * row - 1.3, uc + sg * row + 1.3, vc - hl, vc + hl, e1 + 2.5, e1 + 2.5 + 14.0) for sg in (-1, 1)]
    return placed(fuse(rows), board(p, "steck")["th"])


# ---------------------------------------------------------------- cable management
def raceway_size(p, kind):
    """Chamber half-diagonal and slit width. 'stepper': 4 loose wires as a 2x2 bundle, 'pair': 2 wires lined up
    towards the slit, 'quad': 4 wires 2x2."""
    d = p.stepper_wire_diameter if kind == "stepper" else p.wire_diameter
    k = 1.207 if kind == "pair" else 1.707
    return k * d + p.raceway_clearance, (p.stepper_slit if kind == "stepper" else p.wire_slit)


def _section(q, n, b, pts):
    return Part.Face(Part.makePolygon([q + n * a + b * c for a, c in pts] + [q + n * pts[0][0] + b * pts[0][1]]))


def raceway(p, kind, q0, q1, n, m, j0=False, j1=False, bottom=None, cx0=None):
    """Press-in raceway along the chamber centre line q0 -> q1 (axis aligned). n: slit direction; m: outward normal
    of the frame face the rib stands on (m == n: rib on the face, m _|_ n: rib on a side wall with the slit on top).
    Diamond chamber and 45 deg flanks, so it prints in any axis-aligned direction. j0/j1: that end overlaps another
    raceway, otherwise the chamber is open. bottom='taper': vertical run with a free lower end on a 45 deg wedge;
    'window': vertical run standing on a roof, wires leave through a side window."""
    ri, op = raceway_size(p, kind)
    ro = ri + p.raceway_wall * math.sqrt(2)
    dm = ri + p.raceway_floor
    t = q1 - q0; L = t.Length; t = t * (1.0 / L)
    b = t.cross(n)
    horiz = abs(t.z) < 0.5
    e = 0.3
    if m.dot(n) > 0.5:
        f = ro + dm + e if horiz else ro
        prof = [(ro, 0), (0, ro), (-dm - e, f), (-dm - e, -f), (0, -ro)]
    else:
        s = 1 if m.dot(b) > 0 else -1; f = dm + e
        prof = [(ro, 0), (0, s * ro), (-ro, 0), ((-ro - f) if horiz else -ro, -s * f), (ro, -s * f)]
    r0, r1 = (ro if j0 else 0.0), (ro if j1 else 0.0)
    c0, c1 = (ri if j0 else 1.0), (ri if j1 else 1.0)
    ribs = []
    if bottom == "taper":
        dep = dm + e + ro
        fw = q0 - m * (dm + e) - b * ro
        ribs.append(Part.Face(Part.makePolygon([fw, fw + m * dep, fw - t * dep, fw])).extrude(b * (2 * ro)))
        c0 = dep + 1
    elif bottom == "window":
        r0, c0 = p.raceway_floor + 0.5, 0.0
    if cx0 is not None:
        c0 = cx0
    ribs.append(_section(q0 - t * r0, n, b, prof).extrude(t * (L + r0 + r1)))
    diamond = [(ri, 0), (0, ri), (-ri, 0), (0, -ri)]
    slit = [(0.3 * ri, -op / 2), (ro + 2, -op / 2), (ro + 2, op / 2), (0.3 * ri, op / 2)]
    cuts = [_section(q0 - t * c0, n, b, pr).extrude(t * (L + c0 + c1)) for pr in (diamond, slit)]
    if bottom == "window":
        h = ri + 0.5
        cuts.append(_section(q0, b, t, [(-ri, 0), (ri, 0), (ri, h), (0, h + ri), (-ri, h)]).extrude(n * (ro + 1)))
    return fuse(ribs), fuse(cuts)


def cable_raceways(p):
    """Main-motor cable: from its winder up the outer face of the CNC stand's -y wall to the board edge. (The
    side-motor cables run straight from the winders on the holder tops to the board; the front is the arm's.)"""
    b = board(p, "cnc"); u0, u1, v0, v1 = ends(b)
    top = pcb_n(p, b)[1] + p.pcb_groove_fit + p.pcb_groove_depth + p.board_fit + p.tray_lip_thickness
    ym = v0 - p.board_fit - p.tray_wall
    Y = V(0, 1, 0)
    ri = raceway_size(p, "stepper")[0]
    ds = ri + p.raceway_floor
    z0 = main_roof_z(p, ym - ds - ri - p.raceway_wall * math.sqrt(2)) + p.raceway_floor
    return [raceway(p, "stepper", V(10, ym - ds, z0), V(10, ym - ds, top), -Y, -Y, bottom="window")]


def winder(p, axis, c, s, z0, z1):
    """Stadium post (centres c -+ s/2 along axis) to coil surplus cable on, 45 deg flared lip on top."""
    r, fl, lip = p.winder_radius, p.winder_flare, p.winder_lip
    d = V(1, 0, 0) if axis == "x" else V(0, 1, 0)
    a0, a1 = c - d * (s / 2), c + d * (s / 2)
    parts = []
    for q in (a0, a1):
        parts += [Part.makeCylinder(r, z1 - z0, V(q.x, q.y, z0)), Part.makeCone(r, r + fl, fl, V(q.x, q.y, z1)),
                  Part.makeCylinder(r + fl, lip, V(q.x, q.y, z1 + fl))]
    if axis == "y":
        parts += [box(c.x - r, c.x + r, a0.y, a1.y, z0, z1),
                  prism([(c.x - r, z1), (c.x + r, z1), (c.x + r + fl, z1 + fl), (c.x - r - fl, z1 + fl)], "xz", a0.y, a1.y),
                  box(c.x - r - fl, c.x + r + fl, a0.y, a1.y, z1 + fl, z1 + fl + lip)]
    else:
        parts += [box(a0.x, a1.x, c.y - r, c.y + r, z0, z1),
                  prism([(c.y - r, z1), (c.y + r, z1), (c.y + r + fl, z1 + fl), (c.y - r - fl, z1 + fl)], "yz", a0.x, a1.x),
                  box(a0.x, a1.x, c.y - r - fl, c.y + r + fl, z1 + fl, z1 + fl + lip)]
    return fuse(parts)


def top_winder(p, sx):
    """Side-motor winder standing on top of the holder across the connector slit (straight part along y); the
    motor cable leaves the slit upwards and coils on it. The posts stand on the holder either side of the slit,
    sunk until their outer edge meets the cylinder. Mirrored for left and right.

    With the arm reduction the hatch is open through the crown, so the coil sits forward of that
    opening. The posts the cable wraps clear it; the base still lands on the holder."""
    R = frame_refs(p)["R"]
    r, s = p.winder_radius, p.side_winder_length
    y = 0.0
    if arm_drive(p):
        s = 22.0
        h = arm_hatch_geom(p)
        # The recess is the furthest the hatch reaches in +y. The post the cable
        # wraps clears it. The flared lip is wider and still meets the recess;
        # moving the whole coil far enough to clear the lip puts the far post
        # in the arm swing (GSledChannel is clear with the post's outer edge at
        # 29.75 and hits just past that).
        y_far = min(R - 0.6, 29.75)
        y = y_far - r - s / 2
    else:
        y_far = s / 2 + r
    z0 = math.sqrt(max(0.0, R * R - y_far * y_far)) - 0.5
    return winder(p, "y", V(sx * p.side_winder_x, y, 0), s, z0, R + p.side_winder_height)


def cable_winders(p):
    """Side-motor winders on the holder tops, main on the main-motor holder roof on the +x side of the release
    tongue (straight part along the holder's y from main_winder_y0 to main_winder_y1)."""
    F = frame_refs(p)
    y0, y1 = p.main_winder_y0, p.main_winder_y1
    main = winder(p, "y", V(p.main_winder_x, (y0 + y1) / 2, 0), y1 - y0, F["main_top"] - 1,
                  F["main_top"] + p.main_winder_height)
    return fuse([top_winder(p, 1), top_winder(p, -1), rx(main, p.main_tilt)])


def cable_ribs(p):
    return fuse([r for r, c in cable_raceways(p)] + [cable_winders(p)])


def cable_cuts(p):
    return fuse([c for r, c in cable_raceways(p)])


BUILDERS = {
    "ClipGrooveR": lambda p: clip_groove(p, 1), "ClipGrooveL": lambda p: clip_groove(p, -1),
    "CapClipR": lambda p: cap_clip(p, 1), "CapClipL": lambda p: cap_clip(p, -1),
    "MainLatchCuts": lambda p: rx(main_latch_cuts(p), p.main_tilt),
    "MainLatchHooks": lambda p: (fuse([rx(main_latch_hooks(p), p.main_tilt), bay_snap(p), xt60_cradle(p)[2], stub(p),
                                       switch_heads(p)]).cut(arm_hatch_passage(p)) if arm_drive(p) else
                                  fuse([rx(main_latch_hooks(p), p.main_tilt), bay_snap(p), xt60_cradle(p)[2], stub(p),
                                        switch_heads(p)])),
    "WebMain": lambda p: rx(web_main(p), p.main_tilt), "WebSled": bay_web,
    "SledBlock": bay_box,
    "SledChannel": lambda p: fuse([bay_cavity(p), back_bore(p), arm_sweep(p), xt60_cradle(p)[1], switch_keepout(p)]),
    "CaseOuter": case_outer, "CaseCavity": case_cavity, "CaseSnap": case_snap,
    "Rack": lambda p: fuse([back_tube(p), xt60_cradle(p)[0]]),
    "ArmPlateR": fixed_gear, "ArmPlateL": dummy,
    "MainBore": main_bore, "WSBore": ws_bore, "WSHub": ws_hub,
    "ElectronicsTrays": fixed_trays,
    "PinionPass": lambda p: rx(pinion_pass(p), p.main_tilt),
    "SideExtR": lambda p: side_ext(p, 1), "SideExtL": lambda p: side_ext(p, -1),
    "PoleAdapterR": lambda p: pole_adapter(p, 1), "PoleAdapterL": lambda p: pole_adapter(p, -1),
    "ArmGearR": lambda p: arm_gear(p, 1), "ArmGearL": lambda p: arm_gear(p, -1),
    "ArmPinionR": lambda p: arm_pinion(p, 1), "ArmPinionL": lambda p: arm_pinion(p, -1),
    "ArmSaddle": arm_saddle, "ArmDriveCut": arm_drive_cut,
    "ArmLidR": lambda p: arm_lid(p, 1), "ArmLidL": lambda p: arm_lid(p, -1),
    "ExtPocketR": lambda p: ext_pocket(p, 1), "ExtPocketL": lambda p: ext_pocket(p, -1),
    "ArmPinionScrewR": lambda p: arm_pinion_screw(p, 1), "ArmPinionScrewL": lambda p: arm_pinion_screw(p, -1),
    "AxleClampR": lambda p: axle_clamp(p, 1), "AxleClampL": lambda p: axle_clamp(p, -1),
    "ArmR": lambda p: arm(p, 1), "ArmL": lambda p: arm(p, -1),
    "EndstopCuts": lambda p: Part.makeSphere(0.01, V(0, 0, 200)), "Striker": striker,
    "SwitchA": lambda p: switch_model(p, 1), "SwitchB": lambda p: switch_model(p, -1),
    "SwitchHolderA": dummy, "SwitchHolderB": dummy,
    "CableRibs": cable_ribs, "CableCuts": cable_cuts,
    "JointCollar": joint_collar, "JointLugs": joint_lugs, "JointBore": joint_bore, "JointSweep": joint_sweep,
    "EspBoard": esp_board, "EspFree": esp_free, "Coins": arm_coins, "XT60": xt60_model,
    "Ballast": ballast_model, "ArmSweep": arm_sweep,
}
for _k in BOARDS:
    BUILDERS["Board_" + _k] = (lambda k: (lambda p: board_box(p, k)))(_k)
    BUILDERS["Free_" + _k] = (lambda k: (lambda p: board_box(p, k, True)))(_k)
BUILDERS["Board_cnc"] = two_stepper_driver_boards


class Gen:
    def __init__(self, obj, kind, params):
        obj.addProperty("App::PropertyString", "Kind", "Generator", "Which part this generates")
        obj.addProperty("App::PropertyLinkGlobal", "Params", "Generator", "Parameter set")
        obj.Kind = kind
        obj.Params = params
        if kind in {"WSBore","WSHub","WSGrub"}:
            motion=params.Document.getObject("Motion")
            if motion is not None:
                obj.addProperty("App::PropertyLinkGlobal","Motion","Generator","Pose dependency for dynamic WS geometry only")
                obj.Motion=motion
        obj.Proxy = self

    def execute(self, obj):
        # Side-arm controls affect expression-driven placements only. Avoid
        # rebuilding all frame booleans on those edits. Every other parameter
        # and Kind remains part of the geometry signature. A manual touch with
        # unchanged controls still rebuilds. Reopened caches require an exact source hash.
        motion_names={"arm_angle_r","arm_angle_l","shell_angle","chassis_angle","swing"}
        dynamic_swing=obj.Kind in {"WSHub","WSBore","WSGrub"}
        context=obj.Params.Document.getObject("Motion")
        if context is None:context=obj.Params
        controls=tuple(str(getattr(context,name,0.0)) for name in sorted(motion_names))
        signature=(obj.Kind,tuple((name,str(getattr(obj.Params,name)))
            for name in sorted(obj.Params.PropertiesList)
            if name!="ExpressionEngine" and name not in motion_names),
            str(getattr(context,"swing",0.0)) if dynamic_swing else None)
        if (signature == getattr(self, "_geometry_signature", None)
                and controls != getattr(self, "_motion_controls", None)
                and not obj.Shape.isNull()):
            self._motion_controls=controls
            self._motion_skips=getattr(self,"_motion_skips",0)+1
            return
        s = BUILDERS[obj.Kind](P(obj.Params))
        # the feature overwrites Shape.Placement with its own; a compound keeps the child's placement
        if not s.Placement.isIdentity():
            s = Part.makeCompound([s])
        obj.Shape = s
        self._geometry_signature = signature
        self._motion_controls = controls
        self._geometry_builds=getattr(self,"_geometry_builds",0)+1


    def onDocumentRestored(self, obj):
        obj.Proxy = self

    def dumps(self):
        return {"schema": _CACHE_SCHEMA, "revision": _GENERATOR_REVISION,
                "geometry_signature": getattr(self, "_geometry_signature", None),
                "motion_controls": getattr(self, "_motion_controls", None)}


    def loads(self, state):
        self._geometry_signature = None
        self._motion_controls = None
        if (isinstance(state, dict) and state.get("schema") == _CACHE_SCHEMA
                and state.get("revision") == _GENERATOR_REVISION):
            # FreeCAD's JSON serializer turns tuples into lists. Reconstruct the
            # immutable signature without evaluating serialized input as code.
            def freeze(value):
                return tuple(freeze(x) for x in value) if isinstance(value, (list, tuple)) else value
            self._geometry_signature = freeze(state.get("geometry_signature"))
            self._motion_controls = freeze(state.get("motion_controls"))


    __getstate__ = dumps
    __setstate__ = loads


def make(doc, name, kind, params, label=None):
    o = doc.addObject("Part::FeaturePython", name)
    Gen(o, kind, params)
    if label:
        o.Label = label
    if App.GuiUp:
        o.ViewObject.Proxy = 0
    return o

# Fixed cap supports must pass OUTSIDE the rotating internal ring's skirt.
CAP_MOUNT_RADIUS = 48.4
CAP_MOUNT_ANGLES = (90.0, 270.0)


def cap_mount_centers(p):
    return [(CAP_MOUNT_RADIUS*math.cos(math.radians(a)),
             CAP_MOUNT_RADIUS*math.sin(math.radians(a))) for a in CAP_MOUNT_ANGLES]


def cap_mounts(p):
    """Rooted posts outside the ring; print x-up, roots grow from the holder.

    Bridges lie inboard of the teeth at x62..65; posts clear the full r46.2
    rotating skirt by 0.5 mm. These are structural frame features, not floating
    bosses. M2x16 countersunk cap screws enter from the open pole side.
    """
    he=holder_end(p)
    parts=[]
    for a in CAP_MOUNT_ANGLES:
        bridge=box(he-12.5,he-9.5,28.0,50.1,-3.8,3.8)
        post=box(he-12.5,he+2.2,CAP_MOUNT_RADIUS-1.7,CAP_MOUNT_RADIUS+1.7,-3.8,3.8)
        parts.append(rx(fuse([bridge,post]),a))
    right=fuse(parts)
    return fuse([right,_mx(right,-1)]).cut(cap_pilots(p))


def cap_tabs(p,sx):
    """Cap ears behind the rotating disc. Outer face is flush with the cap.

    The plate grows from the cap in x-up orientation; it needs support beneath
    the overhanging ears when the cap's broad outside face is not on the bed.
    """
    he=holder_end(p)
    return _mx(fuse([rx(box(he+2.4,he+4,30,50.9,-3.8,3.8),a)
                     for a in CAP_MOUNT_ANGLES]),sx)


def cap_pilots(p):
    he=holder_end(p)
    parts=[]
    for y,z in cap_mount_centers(p):
        pilot=Part.makeCylinder(.8,6.7,V(he-12.7,y,z),V(1,0,0))
        clearance=Part.makeCylinder(1.1,8.5,V(he-6,y,z),V(1,0,0))
        parts.append(fuse([pilot,clearance]))
    right=fuse(parts)
    return fuse([right,_mx(right,-1)])


def cap_clearance(p,sx):
    he=holder_end(p)
    cuts=[]
    for y,z in cap_mount_centers(p):
        hole=Part.makeCylinder(1.1,2.3,V(he+2.2,y,z),V(1,0,0))
        head=Part.makeCone(1.1,2.1,1.3,V(he+2.7,y,z),V(1,0,0))
        cuts.append(fuse([hole,head]))
    return _mx(fuse(cuts),sx)


def cap_screw(p,sx,index):
    """M2x16 countersunk screw; nominal length includes the countersunk head."""
    he=holder_end(p)
    y,z=cap_mount_centers(p)[index]
    shaft=Part.makeCylinder(1.,14.7,V(he-12,y,z),V(1,0,0))
    head=Part.makeCone(1.,2.,1.3,V(he+2.7,y,z),V(1,0,0))
    points=[V(he+3.2,y+.65*math.cos(math.radians(a)),z+.65*math.sin(math.radians(a))) for a in range(0,360,60)]
    socket=Part.Face(Part.makePolygon(points+[points[0]])).extrude(V(1,0,0))
    return _mx(fuse([shaft,head]).cut(socket),sx)


def main_grub(p):
    """M3x6 grub screw, from main-shaft flat radius2 to hub radius8."""
    return Part.makeCylinder(1.5,6.,V(p.main_motor_front_x+10,-p.main_motor_radius,2.5-p.shaft_flat_depth),V(0,0,1))


def ws_grub(p):
    """M3x4 grub screw on the actual -z D flat of the orbiting motor."""
    g=ws_geom(p)
    y=g['gy1']+p.ws_hub_length/2
    sh=Part.makeCylinder(1.5,4.,V(0,y,-g['d']-(2.5-p.shaft_flat_depth)),V(0,0,-1))
    sh.rotate(V(0,0,-g['d']),V(0,1,0),-pinion_self(p))
    return ry(sh,p.swing)


BUILDERS.update({'CapMounts':cap_mounts,'CapPilots':cap_pilots,
    'CapTabsR':lambda p:cap_tabs(p,1),'CapTabsL':lambda p:cap_tabs(p,-1),
    'CapClearanceR':lambda p:cap_clearance(p,1),'CapClearanceL':lambda p:cap_clearance(p,-1),
    'MainGrub':main_grub,'WSGrub':ws_grub,
    'ArmRetainerR':lambda p:arm_retainer(p,1),'ArmRetainerL':lambda p:arm_retainer(p,-1)})
for _side,_sign in [('R',1),('L',-1)]:
    for _index in (0,1):
        BUILDERS['CapScrew'+_side+str(_index)]=(lambda sign,index:lambda p:cap_screw(p,sign,index))(_sign,_index)

# Stock-length side motors now occupy the former +x XT60 position. Turn the
# complete connector and cradle into the open central gap, retaining an open
# insertion direction and the actual solder/plug housing envelopes.
_xt60_side_cradle = xt60_cradle
_xt60_side_model = xt60_model


def _xt60_centered(p, shape):
    g=xt60_geom(p)
    B=bay_geom(p)
    cy=(g['y0']-XT60_WALL+g['yc'])/2
    s=shape.copy()
    s.translate(V(-g['xt'],-cy,0))
    s.rotate(V(0,0,0),V(0,0,1),90)
    s.translate(V(0,B['yo0'],0))
    return s


def xt60_cradle(p):
    """Central XT60 cradle, opened toward +y; female plug still enters from -z.

    Two side webs attach to the battery bay's rear wall. They stay outside the
    housing's full insertion rectangle, so the connector is not trapped behind
    a bridge. The complete printed cradle is 10.7 mm wide in the 12 mm space
    between the stock motors. Frame orientation remains x-up; local side webs
    need support where they do not grow from an earlier layer of the frame.
    """
    body,cuts,hook=_xt60_side_cradle(p)
    body,cuts,hook=(_xt60_centered(p,s) for s in (body,cuts,hook))
    g=xt60_geom(p)
    B=bay_geom(p)
    cy=(g['y0']-XT60_WALL+g['yc'])/2
    housing_lo=-(g['y0']+p.xt60_fit+p.xt60_thickness-cy)
    housing_hi=-(g['y0']+p.xt60_fit-cy)
    webs=[box(-5.5,housing_lo-p.xt60_fit,B['yo0']-2,B['yo0']+.7,g['zt'],g['zr']+XT60_WALL),
          box(housing_hi+p.xt60_fit,5.5,B['yo0']-2,B['yo0']+.7,g['zt'],g['zr']+XT60_WALL)]
    return fuse([body]+webs),cuts,hook


def xt60_model(p):
    return _xt60_centered(p,_xt60_side_model(p))


BUILDERS['XT60']=xt60_model

_stub_without_retainer=stub
_fixed_gear_blind_bore=fixed_gear_bore


def stub(p):
    """Fixed WS journal with an axial M3 tapped pilot to retain its sun gear."""
    sh=_stub_without_retainer(p)
    end=ws_geom(p)['gy1']
    pilot=Part.makeCylinder(1.25,12.2,V(0,end-11.7,0),V(0,1,0))
    return sh.cut(pilot)


def fixed_gear_bore(p,y0,y1):
    """Original torque-transmitting D socket plus an axial M3 screw clearance."""
    return fuse([_fixed_gear_blind_bore(p,y0,y1),
                 Part.makeCylinder(1.7,y1-y0+2,V(0,y0-1,0),V(0,1,0))])


def ws_sun_retainer(p):
    """M3x12 screw and OD9 washer retain the sun and cradle on the fixed stub.

    Install after placing the cradle on its journal and seating the fixed sun.
    The former clearance-fit blind D socket could slide off the open stub end.
    """
    end=ws_geom(p)['gy1']
    stem=Part.makeCylinder(1.5,12,V(0,end+.8-12,0),V(0,1,0))
    washer=Part.makeCylinder(4.5,.8,V(0,end,0),V(0,1,0)).cut(
        Part.makeCylinder(1.7,1,V(0,end-.1,0),V(0,1,0)))
    head=Part.makeCylinder(2.8,2.2,V(0,end+.8,0),V(0,1,0))
    points=[V(1.3*math.cos(math.radians(a)),end+2,1.3*math.sin(math.radians(a))) for a in range(0,360,60)]
    socket=Part.Face(Part.makePolygon(points+[points[0]])).extrude(V(0,2,0))
    return fuse([stem,washer,head]).cut(socket)


BUILDERS['WSFixedRetainer']=ws_sun_retainer


def output_thrust_spacer(p,sx):
    """OD10.5/ID8.2 thrust spacer between the 608 inner race and the arm hub.

    Both ends have 0.1 mm nominal play. Slide it over the headless extension
    before the keyed arm. Print flat on either annular end face.
    """
    x0=bearing_x(p)[1]+.1
    x1=arm_x(p)[0]-.1
    return _mx(xcyl(5.25,x0,x1).cut(xcyl(4.1,x0-.1,x1+.1)),sx)


BUILDERS.update({'OutputSpacerR':lambda p:output_thrust_spacer(p,1),
                 'OutputSpacerL':lambda p:output_thrust_spacer(p,-1)})


def board_mount_clearance(p,k,gap=.3):
    """Hardware-sized PCB/component relief; keep the edge rails outside the slot."""
    b=board(p,k)
    u0,u1,v0,v1=ends(b)
    n0,n1=pcb_n(p,b)
    ntop=max(b['d0']+p.tray_ledge+b['T'],n1)
    pieces=[box(u0-gap,u1+gap,v0-gap,v1+gap,n0-gap,n1+gap)]
    if ntop-n1>=.5:
        ko=p.board_edge_keepout
        if slides_vertically(b):
            pieces.append(box(u0+ko-gap,u1-ko+gap,v0-gap,v1+gap,n1-gap,ntop+gap))
        else:
            pieces.append(box(u0-gap,u1+gap,v0+ko-gap,v1-ko+gap,n1-gap,ntop+gap))
    return placed(fuse(pieces),b['th'])


def board_mount_reliefs(p):
    """Clear regenerated CNC hardware instead of stale saved edge cuts."""
    return board_mount_clearance(p,'cnc')


def xt60_tail_clearance(p):
    """Plug/solder-tail passage below the retaining cradle; keep the latch intact."""
    bb=xt60_model(p).BoundBox
    z_top=xt60_geom(p)['zt']-.2
    return box(bb.XMin-.3,bb.XMax+.3,bb.YMin-.3,bb.YMax+.3,bb.ZMin-12,z_top)


BUILDERS.update({'BoardMountReliefs':board_mount_reliefs,'XT60TailClearance':xt60_tail_clearance})

BUILDERS.update({'CoinRetainerR':lambda p:coin_retainer(p,1),'CoinRetainerL':lambda p:coin_retainer(p,-1)})

# Screwfree successor: positive printed thrust forks on keyed stock shafts.
# The promoted functional module remains unchanged.

def sf_safe_union(shapes):
    shapes=[s.copy() for s in shapes if s is not None and not s.isNull()]
    out=shapes[0]
    for s in shapes[1:]:out=out.fuse(s)
    if not out.isValid():raise RuntimeError('Invalid screwfree union')
    return out


def sf_waist_cut(axis,profile,center=V()):
    """Direct revolved annulus avoids nested cylinder/cone Boolean ambiguity."""
    if axis=='x':
        points=[V(t,center.y+r,center.z)for t,r in profile];direction=V(1,0,0)
    else:
        points=[V(center.x+r,t,center.z)for t,r in profile];direction=V(0,1,0)
    return Part.Face(Part.makePolygon(points+[points[0]])).revolve(center,direction,360)


def sf_main_groove(p):
    """Gear-face-down print grows the45degree return ramp from its waist core."""
    x=p.main_motor_front_x+10;r=p.gear_sleeve_radius
    return sf_waist_cut('x',[(x-2.3,r),(x-.9,6.6),(x+.9,6.6),
        (x+.9,r+.2),(x-2.3,r+.2)],V(0,-p.main_motor_radius,0))


def main_bore(p):
    x0=p.main_motor_front_x+2;x1=p.ring_x-.4
    return sf_safe_union([d_bore(p,V(x0,-p.main_motor_radius,0),(1,0,0),x1-x0,p.main_motor_front_x),sf_main_groove(p)])


def sf_main_fork(p):
    """Integral frame U-fork; motor+pinion enter together from raw -Y."""
    x=p.main_motor_front_x+10;cy=-p.main_motor_radius
    ring=Part.makeCylinder(9.5,1.4,V(x-.7,cy,0),V(1,0,0)).cut(
         Part.makeCylinder(6.9,1.8,V(x-.9,cy,0),V(1,0,0)))
    ring=ring.cut(box(x-1,x+1,cy-12,cy,-6.9,6.9))
    root=sf_safe_union([box(p.main_motor_front_x+3,x+.7,cy+9.2,cy+24.5,-2,2),
        box(p.main_motor_front_x-3,p.main_motor_front_x+3.2,cy+21.5,cy+24.5,-2,28)])
    return rx(sf_safe_union([ring,root]),p.main_tilt)


def sf_ws_groove(p):
    g=ws_geom(p);a=g['gy1']+.6;b=g['gy1']+2.4;r=p.ws_hub_radius
    return sf_waist_cut('y',[(a,4.9),(b,4.9),(b+1.1,r),
        (b+1.1,r+.2),(a,r+.2)],V(0,0,-g['d']))


def ws_hub(p):
    g=ws_geom(p)
    hub=Part.makeCylinder(p.ws_hub_radius,4.4,V(0,g['gy1']-.2,-g['d']),V(0,1,0))
    return ry(hub.cut(sf_ws_groove(p)),p.swing)


def sf_ws_fork(p):
    """Cradle U-fork, open toward -Z for the motor+pinion insertion.

    Seat the D-bored pinion on the stock shaft first, align the external waist
    with the fork, then press the combined assembly upward into the cradle.
    Side bridges lie beyond the tooth tip and behind the fixed sun's face.
    """
    g=ws_geom(p);a=g['gy1']+.8;b=a+1.4;z=-g['d']
    ring=Part.makeCylinder(7.5,b-a,V(0,a,z),V(0,1,0)).cut(
         Part.makeCylinder(5.2,b-a+.4,V(0,a-.2,z),V(0,1,0)))
    ring=ring.cut(box(-5.2,5.2,a-.2,b+.2,z-10,z))
    parts=[ring]
    for sign in [-1,1]:
        xa,xb=sorted((sign*12,sign*14.6))
        parts.append(box(xa,xb,g['yf']+p.ws_plate-1,a+.3,z-2,z+2))
        xa,xb=sorted((sign*7,sign*14.6))
        parts.append(box(xa,xb,a,b,z-2,z+2))
    return sf_safe_union(parts)


_sf_arm_outer_promoted=arm_outer0

def arm_outer0(p):
    return sf_safe_union([_sf_arm_outer_promoted(p),sf_ws_fork(p)])


def arm_pinion(p,sx):
    """D-bored side pinion, retained by a separate lid fork in its outer waist.

    Print hub face down. The outboard waist shoulder rises45degrees from the
    already printed waist core and ends exactly at the tooth-band face.
    """
    g=arm_gear_geom(p);w=g['xg1']-g['xg0'];c=V(g['xg0']-4,g['y'],g['z'])
    teeth=_x_gear(g['zp'],g['m'],p.arm_pinion_phase,g['xg0'],w,p.gear_backlash/4)
    teeth.translate(V(0,g['y'],g['z']))
    hub=Part.makeCylinder(7,4,c,V(1,0,0))
    cut=sf_waist_cut('x',[(g['xg0']-3,5.8),(g['xg0']-1.2,5.8),
        (g['xg0'],7),(g['xg0'],7.2),(g['xg0']-3,7.2)],V(0,g['y'],g['z']))
    bore=d_bore(p,V(g['xg0']-4.3,g['y'],g['z']),(1,0,0),w+4.6,g['face'])
    return _mx(sf_safe_union([teeth,hub]).cut(bore).cut(cut),sx)


BUILDERS.update({'MainBore':main_bore,'WSHub':ws_hub,
    'MainPinionFork':sf_main_fork,'ArmPinionR':lambda p:arm_pinion(p,1),
    'ArmPinionL':lambda p:arm_pinion(p,-1)})

# The motor enters without flexing the former deep hooks. A separate PETG
# lower keeper engages open, externally accessible pockets afterward.

def arm_snap_fingers0(p):return None

def arm_snap_cuts0(p):return None

def arm_snaps0(p):return None


def sf_ws_keeper_notches(p):
    g=ws_geom(p);parts=[]
    for sign in [-1,1]:
        xa,xb=sorted((sign*23.35,sign*26))
        parts.append(box(xa,xb,g['y0']+24.3,g['y0']+28.7,-46.4,-44.4))
    return sf_safe_union(parts)


_sf_arm_cavity_promoted=arm_cavity0

def arm_cavity0(p):
    return sf_safe_union([_sf_arm_cavity_promoted(p),sf_ws_keeper_notches(p)])


def sf_ws_motor_keeper(p,release=0):
    """Flat lower saddle with two accessible, connected PETG release arms.

    Print either broadYface on the bed. Root-fixed quadratic deflection of
    the entire2D outline preserves one body throughout the assembly proof;
    it is a clearance model, not a fatigue/strength simulation.
    """
    g=ws_geom(p);ya=g['y0']+24.5;yb=ya+4
    parts=[box(-22,22,ya,yb,-55.8,-54.4)]
    outline=[(21.9,-55.8),(24.2,-55.8),(25.2,-53),(25.2,-44.7),
        (27,-44.7),(27,-43.5),(24.8,-43.5),(24.8,-44.5),
        (24.2,-44.5),(23.5,-45.3),(23.5,-46.2),(24.2,-46.2),
        (24.2,-53),(21.9,-54.4)]
    for sign in [-1,1]:
        poly=[]
        for i,(x,z) in enumerate(outline):
            xx,zz=outline[(i+1)%len(outline)]
            n=max(1,int(math.hypot(xx-x,zz-z)/.4)+1)
            for j in range(n):
                u=j/n;px=x+(xx-x)*u;pz=z+(zz-z)*u
                t=max(0,min(1,(pz+53)/8.5));dx=release*t*t
                poly.append((sign*(px+dx),pz))
        parts.append(prism(poly,'xz',ya,yb))
    return sf_safe_union(parts)


def arm_turning_solid(p):
    return sf_safe_union([arm_outer0(p),motor_model0(p),pinion_env0(p),
        coin_retainer(p,1),coin_retainer(p,-1),sf_ws_motor_keeper(p)])


BUILDERS.update({'CaseCavity':arm_cavity0,'WSMotorKeeper':sf_ws_motor_keeper})


def sf_c_clip(axis,a,b,release=0):
    """Flat, open C key; print either broad face on the bed.

    The opening is3.2mm for a3.6mm neck. The two arms spread0.3mm
    each during release; the top bridge stays fixed in the clearance model.
    This geometric deflection model does not establish fatigue strength.
    """
    r0,r1=2.0,4.5;cutz=-1.2
    ai=math.asin(cutz/r0);ao=math.asin(cutz/r1)
    pts=[]
    for i in range(81):
        a0=ao+(math.pi-2*ao)*i/80
        pts.append((r1*math.cos(a0),r1*math.sin(a0)))
    for i in range(81):
        a0=math.pi-ai-(math.pi-2*ai)*i/80
        pts.append((r0*math.cos(a0),r0*math.sin(a0)))
    def deform(q):
        u,z=q;t=max(0,min(1,(3-z)/4.2));return (u+(release if u>=0 else -release)*t*t,z)
    pts=[deform(q)for q in pts]
    return prism(pts,'yz' if axis=='x' else 'xz',a,b)


def side_ext(p,sx):
    """Headless keyed extension; bearing and arm slide over the4.8mm tail.

    A separate visible C key captures the arm after insertion. Print the
    inboard face on the bed, tail upwards: its upper45degree groove ramp
    grows from the already printed waist core. No axial pilot or metal screw.
    """
    face,x0,xf,x_st=ext_x(p);xs,x_sh=arm_x(p)[:2];xj=bearing_x(p)[0]
    end=arm_x(p)[4];rj=p.bearing_bore/2-p.bearing_shaft_fit
    body=sf_safe_union([xcyl(p.ext_od/2,x0,xj),xcyl(rj,xj-.01,x_sh),
        taper_hex(p,x_sh-.01,x_st),xcyl(2.4,x_st-.01,end+.1),
        xcyl(1.8,end+.1,end+1.8),
        Part.makeCone(1.8,2.4,.6,V(end+1.8,0,0),V(1,0,0)),xcyl(2.4,end+2.4,end+3.2)])
    xbore=p.side_stepper_position+p.motor_length+23.5+.5
    bore=d_bore(p,V(x0-1,0,0),(1,0,0),xbore-(x0-1),face)
    rs=2.5+p.shaft_bore_fit
    bore=sf_safe_union([bore,Part.makeCone(rs,.2,rs-.2,V(xbore,0,0),V(1,0,0))])
    return _mx(body.cut(bore),sx)


def arm_retainer(p,sx,release=0):
    end=arm_x(p)[4]
    return _mx(sf_c_clip('x',end+.2,end+1.7,release),sx)


def stub(p):
    """Fixed WS journal and through-insertion tail, retained by a separate C key.

    Frame prints x-up. The externalY-axis groove needs an accessible external
    support; its ramp is not claimed self-supporting in that orientation.
    """
    B=bay_geom(p);ys=gear_y0(p);end=ws_geom(p)['gy1']
    return sf_safe_union([d_section_cyl(p.ws_stub_radius,B['yo1']-1,ys),
        d_section_cyl(p.ws_key_radius,ys-.01,end-.2),
        Part.makeCylinder(2.4,2.5,V(0,end-.3,0),V(0,1,0)),
        Part.makeCylinder(1.8,2.4,V(0,end+2.1,0),V(0,1,0)),
        Part.makeCone(1.8,2.4,.6,V(0,end+4.5,0),V(0,1,0)),
        Part.makeCylinder(2.4,.8,V(0,end+5.1,0),V(0,1,0))])


def fixed_gear_bore(p,y0,y1):
    """Through-entry D socket; anchored taper narrows to the4.8mm clip tail.

    Print back face down(+Y up). The internal taper starts at existing bore
    walls and ends in an open5.1mm passage: no hidden support or blind roof.
    """
    return sf_safe_union([d_section_cyl(p.ws_key_radius,y0-1,y1,.08),
        Part.makeCone(p.ws_key_radius+.08,2.55,1.3,V(0,y1,0),V(0,1,0)),
        Part.makeCylinder(2.55,1,V(0,y1+1.3,0),V(0,1,0))])


def fixed_gear(p):
    g=ws_geom(p);y0,y1=g['gy0'],g['gy1']
    teeth=involute_gear_face(g['zs'],p.ws_module,p.ws_sun_phase,y0).makeOffset2D(-p.gear_backlash/4,0).extrude(V(0,y1-y0,0))
    boss=Part.makeCylinder(6,2.1,V(0,y1-.1,0),V(0,1,0))
    return sf_safe_union([teeth,boss]).cut(fixed_gear_bore(p,y0,y1))


def sf_ws_retainer(p,release=0):
    end=ws_geom(p)['gy1']
    return sf_c_clip('y',end+2.3,end+4.3,release)


BUILDERS.update({'SideExtR':lambda p:side_ext(p,1),'SideExtL':lambda p:side_ext(p,-1),
 'ArmRetainerR':lambda p:arm_retainer(p,1),'ArmRetainerL':lambda p:arm_retainer(p,-1),
 'ArmPlateR':fixed_gear,'Stub':stub,'WSRetainerClip':sf_ws_retainer})


def cap_mounts(p):
    """Open post necks accept visible removable C keys; no threaded holes.

    The left mirrored post neck/head needs accessible external support in the
    x-up frame orientation. There are no roofed bayonet slots or blind pilots.
    """
    he=holder_end(p);parts=[]
    for a in CAP_MOUNT_ANGLES:
        base=sf_safe_union([box(he-12.5,he-9.5,28,50.1,-3.8,3.8),
            box(he-12.5,he+2.2,46.7,50.1,-3.8,3.8)])
        tail=sf_safe_union([xcyl(1.8,he+2.1,he+3.55),xcyl(1.25,he+3.55,he+4.85),
            Part.makeCone(1.25,1.8,.55,V(he+4.85,0,0),V(1,0,0)),xcyl(1.8,he+5.4,he+5.7)])
        tail.translate(V(0,CAP_MOUNT_RADIUS,0));parts.append(rx(sf_safe_union([base,tail]),a))
    right=sf_safe_union(parts);return sf_safe_union([right,_mx(right,-1)])


def cap_tabs(p,sx):
    he=holder_end(p);parts=[]
    for a in CAP_MOUNT_ANGLES:
        parts.append(rx(sf_safe_union([box(he+2.4,he+4,30,44.7,-3.8,3.8),
            box(he+2.4,he+3.4,44.5,50.9,-3.8,3.8)]),a))
    return _mx(sf_safe_union(parts),sx)


def cap_clearance(p,sx):
    he=holder_end(p)
    return _mx(sf_safe_union([Part.makeCylinder(1.95,2,V(he+2.2,y,z),V(1,0,0))
        for y,z in cap_mount_centers(p)]),sx)


def sf_cap_key(p,sx,index,release=0):
    """Flat orange C key, neck opening2.2mm smaller than the2.5mm post.

    The accessible two tips spread0.2mm each to clear the neck during removal.
    Print broad face down: open profile, no support or enclosed slot.
    """
    he=holder_end(p);r0,r1=1.4,3.2;cutz=-math.sqrt(r0*r0-1.1*1.1)
    ai=math.asin(cutz/r0);ao=math.asin(cutz/r1);pts=[]
    for i in range(61):
        a=ao+(math.pi-2*ao)*i/60;pts.append((r1*math.cos(a),r1*math.sin(a)))
    for i in range(61):
        a=math.pi-ai-(math.pi-2*ai)*i/60;pts.append((r0*math.cos(a),r0*math.sin(a)))
    def deform(q):
        y,z=q;t=max(0,min(1,(2-z)/(2-cutz)));return y+(release if y>=0 else -release)*t*t,z
    sh=prism([deform(q)for q in pts],'yz',he+3.65,he+4.75)
    sh.translate(V(0,CAP_MOUNT_RADIUS,0));return _mx(rx(sh,CAP_MOUNT_ANGLES[index]),sx)


BUILDERS.update({'CapMounts':cap_mounts,'CapTabsR':lambda p:cap_tabs(p,1),'CapTabsL':lambda p:cap_tabs(p,-1),
 'CapClearanceR':lambda p:cap_clearance(p,1),'CapClearanceL':lambda p:cap_clearance(p,-1)})
for _side,_sign in [('R',1),('L',-1)]:
    for _index in range(2):
        BUILDERS['CapKey'+_side+str(_index)]=(lambda sign,index:lambda p:sf_cap_key(p,sign,index))(_sign,_index)


def sf_side_fork(p,sx):
    """Frame thrust fork open+Z, the existing side motor insertion direction.

    The snap motor lid holds the motor down, while the fork captures the pinion
    waist axially. Its web grows out of the holder below the shaft; no long
    cantilever runs from the inboard lid to the outboard pinion.
    """
    g=arm_gear_geom(p);x=g['xg0']-2.8;y=g['y'];z=g['z']
    ring=Part.makeCylinder(9.5,1.4,V(x,y,z),V(1,0,0)).cut(
        Part.makeCylinder(6.1,1.8,V(x-.2,y,z),V(1,0,0)))
    ring=ring.cut(box(x-.2,x+1.6,y-12,y+12,z,z+12))
    web=box(x-.7,x+2.1,y+5,max(1.,y+16),z-9.4,z+1)
    web=web.cut(Part.makeCylinder(7.4,3.2,V(x-.9,y,z),V(1,0,0)))
    return _mx(sf_safe_union([ring,web]),sx)


BUILDERS.update({'SidePinionForkR':lambda p:sf_side_fork(p,1),
 'SidePinionForkL':lambda p:sf_side_fork(p,-1)})


def sf_coin_released(p,sx,release=.8):
    """Root-fixed clearance pose for the existing three external snap fingers.

    The cover geometry atrelease0 is the same nominal design. This models
    outward deflection for assembly access; it does not establish fatigue life.
    """
    x,z,y0,y1=next(t for t in arm_coin_tubes(p)if t[0]*sx>0)
    ro=p.arm_coin_diameter/2+p.arm_coin_fit+1.5;mouth=y0-.6
    parts=[Part.makeCylinder(ro,1.2,V(x,mouth-1.2,z),V(0,1,0))]
    for dx,dz in ((sx,0),(0,1),(0,-1)):
        def piece(r0,r1,ya,yb,deform=True,outline=None):
            if outline is None:outline=[(r0,ya),(r1,ya),(r1,yb),(r0,yb)]
            points=[]
            for i,(r,y)in enumerate(outline):
                rr,yy=outline[(i+1)%len(outline)];n=max(1,int(math.hypot(rr-r,yy-y)/.4)+1)
                for j in range(n):
                    u=j/n;rp=r+(rr-r)*u;yp=y+(yy-y)*u;t=max(0,min(1,(yp-mouth+.1)/8.3))
                    rp+=release*t*t if deform else 0
                    points.append((x+dx*rp,yp)if dx else(yp,z+dz*rp))
            return prism(points,'xy',z-2,z+2)if dx else prism(points,'yz',x-2,x+2)
        parts.extend([piece(ro-.6,ro+1.15,mouth-1.2,mouth,False),
            piece(ro+.15,ro+1.15,mouth-.1,mouth+8.2),
            piece(ro-.25,ro+.4,mouth+6.,mouth+6.75,outline=sf_coin_barb_profile(mouth,ro))])
    cap=sf_safe_union(parts);edge=ws_geom(p)['ho']+.3
    keep=box(edge,100,mouth-2,mouth+9,-100,100)if sx>0 else box(-100,-edge,mouth-2,mouth+9,-100,100)
    return cap.common(keep)


def sf_coin_barb_profile(mouth,ro):
    return [(ro+.15,mouth+6.),(ro+.4,mouth+6.),(ro+.4,mouth+6.75),
        (ro-.25,mouth+6.75),(ro-.25,mouth+6.4)]


def sf_coin_barb(x,z,mouth,ro,dx,dz):
    """45degree lip grows from the already printed wall, inside the cup groove."""
    profile=sf_coin_barb_profile(mouth,ro)
    if dx:return prism([(x+dx*r,y)for r,y in profile],'xy',z-2,z+2)
    return prism([(y,z+dz*r)for r,y in profile],'yz',x-2,x+2)


def sf_stadium(x,y0,y1,r,z0,z1):
    return sf_safe_union([box(x-r,x+r,y0,y1,z0,z1),
        *[Part.makeCylinder(r,z1-z0,V(x,y,z0))for y in (y0,y1)]])


def sf_winder_specs(p):
    return {'R':(52.,4.75,26.75,44.5),'L':(-52.,4.75,26.75,44.5),'Main':(51.5,-16.,-4.,38.)}


def sf_winder_parts(p):
    """Top-open pegs and floor ledges. FrameX-up needs external support.

    Neck grooves are open from every radial side; remove supports before
    assembly. No printed top lip or closed cable channel remains.
    """
    parts=[]
    for name,(x,y0,y1,floor)in sf_winder_specs(p).items():
        base=math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+3)**2)-.5
        core=sf_stadium(x,y0,y1,3,base,floor)
        floorledge=sf_stadium(x,y0,y1,5.4,floor-1,floor)
        pegs=[]
        for y in (y0,y1):
            peg=Part.makeCylinder(2.5,8.1,V(x,y,floor-.1))
            # Direct annular cut, external and fully accessible for cleanup.
            outer=Part.makeCylinder(2.7,1.6,V(x,y,floor+2.7))
            inner=Part.makeCylinder(2.,2,V(x,y,floor+2.5))
            pegs.append(peg.cut(outer.cut(inner)))
        parts.append(sf_safe_union([core]+pegs))
    return parts


def sf_wire_envelopes(p):
    rows=[];diameter=max(2.,p.stepper_wire_diameter)
    for name,(x,y0,y1,floor)in sf_winder_specs(p).items():
        inner=2.75;outer=inner+diameter+p.raceway_clearance
        def envelope(top):return sf_stadium(x,y0,y1,outer,floor+.2,top).cut(sf_stadium(x,y0,y1,inner,floor+.1,top+.1))
        rows.append((name,envelope(floor+diameter+.5),envelope(115.)))
    return rows


def cable_ribs(p):return sf_safe_union(sf_winder_parts(p))


def sf_winder_keeper(p,name,index,release=0):
    """Flat removable C flange. Its mouth faces the empty loop interior.

    The4mm peg neck exceeds the3.6mm mouth. Spread both accessible tips
    0.3mm, slide outward alongY, then lift. Print broad face down.
    """
    x,y0,y1,floor=sf_winder_specs(p)[name];y=(y0,y1)[index]
    ri,ro=2.2,5.4;cut=math.sqrt(ri*ri-1.8*1.8);ai=math.asin(cut/ri);ao=math.asin(cut/ro);pts=[]
    for k in range(81):
        a=math.pi-ao+(math.pi+2*ao)*k/80;pts.append((ro*math.cos(a),ro*math.sin(a)))
    for k in range(81):
        a=2*math.pi+ai-(math.pi+2*ai)*k/80;pts.append((ri*math.cos(a),ri*math.sin(a)))
    poly=[]
    for u,v in pts:
        t=max(0,min(1,(v+3)/(cut+3)));u+=(release if u>=0 else-release)*t*t
        poly.append((x+u,y+(v if index==0 else-v)))
    return prism(poly,'xy',floor+2.9,floor+3.9)


BUILDERS['CableRibs']=cable_ribs
for _name in ('R','L','Main'):
    for _index in range(2):
        BUILDERS['WinderKeeper'+_name+str(_index)]=(lambda name,index:lambda p:sf_winder_keeper(p,name,index))(_name,_index)


def sf_main_fork(p,release=0):
    """Removable main-pinion U-fork with exposed14x1mm snap leaves.

    Install downwards after both side motors/lids and the main motor. Spread
    the two tips1.2mm inward for removal; root-fixed geometric release model
    estimates0.92% cantilever strain, not a fatigue/strength measurement.
    PrintZ-up; external support under the bridge/foot and inside the13.8mm
    open,1.4mm-deep fork arch is fully removable before installation.
    """
    center=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0))
    x=p.main_motor_front_x+9.3;cy,cz=center.y,center.z
    ring=Part.makeCylinder(9.5,1.4,V(x,cy,cz),V(1,0,0)).cut(Part.makeCylinder(6.9,1.8,V(x-.2,cy,cz),V(1,0,0)))
    ring=ring.cut(box(x-.2,x+1.6,cy-6.9,cy+6.9,cz-12,cz))
    parts=[ring,box(x,x+1.7,-42.7,cy-8.65,cz-.8,cz+2.5),
        box(x+.9,56.5,-42.7,-41.3,25.,28.2),box(50.,56.5,-45.5,-40.5,24.3,25.9)]
    outline=[(50,25.5),(51,25.5),(51,39.5),(51.2,39.5),(51.2,40.5),
        (49.6,40.5),(49.6,39.5),(50,39.5),(50,38.7),(49.1,38.7),
        (49.1,37.8),(50,36.9)]
    for sign in (1,-1):
        points=[]
        for i,(u,z)in enumerate(outline):
            v,zz=outline[(i+1)%len(outline)];n=max(1,int(math.hypot(v-u,zz-z)/.4)+1)
            for j in range(n):
                t=j/n;px=u+(v-u)*t;pz=z+(zz-z)*t;f=max(0,min(1,(pz-25.5)/14))
                px=px+release*f*f if sign==1 else 106.5-px-release*f*f
                points.append((px,pz))
        parts.append(prism(points,'xz',-44.7,-41.3))
    return sf_safe_union(parts)


def sf_main_fork_receiver(p):
    """Rooted saddle receiver outside the entire side-motor/lid insertion column.

    The slot opens upward and both hook windows open to the outsideX faces.
    Supports are removable before assembly; no blind latch hole is present.
    """
    sh=box(48.5,58.,-47.,-39.,5.,40.5)
    sh=sh.cut(box(49.7,56.8,-45.8,-40.2,24.,42.))
    sh=sh.cut(box(48.3,50.1,-42.9,-41.1,24.8,29.0))
    sh=sh.cut(box(48.3,50.4,-44.9,-41.1,37.6,39.0))
    sh=sh.cut(box(56.1,58.2,-44.9,-41.1,37.6,39.0))
    return sh


def sf_final_frame(p):
    """Explicit sweep cut before exact endstop heads; no mixed-cutter shortcut.

    Independent source links remain inspectable. No refinement or largest-solid
    filtering is used. The final frame must be one valid connected solid.
    """
    d=p._vs.Document;o=d.getObject('PendulumFrame')
    sh=o.SourceBase.Shape.copy().cut(o.SourceSweep.Shape.copy())
    for name in sorted(n for n in o.PropertiesList if n.startswith('Addition')):
        sh=sh.fuse(getattr(o,name).Shape.copy())
    sh=sh.cut(o.SourceSwitchCuts.Shape.copy())
    if not sh.isValid()or len(sh.Solids)!=1:raise RuntimeError('Invalid or disconnected final frame')
    return sh


BUILDERS.update({'MainPinionFork':sf_main_fork,'MainForkReceiver':sf_main_fork_receiver,
 'FinalFrame':sf_final_frame,'SwitchPocketClearance':switch_keepout})

# Flat sliding key, adapted from the independently probed V7 mechanism. All
# receiver material is outside the full side-motor/lid column (Y>=5); the tail
# ends before the complete WS envelope starts atY18.8.
def sf_main_fork(p,release=0.):
    c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0))
    x=p.main_motor_front_x+9.3;x1=x+1.4;cy,cz=c.y,c.z
    ring=Part.makeCylinder(10.5,1.4,V(x,cy,cz),V(1,0,0)).cut(Part.makeCylinder(6.9,1.8,V(x-.2,cy,cz),V(1,0,0)))
    ring=ring.cut(box(x-.2,x1+.2,cy-14,cy,cz-6.9,cz+6.9))
    parts=[ring,box(x,x1,cy+9,17.7,cz-3.8,cz+3.8),
        box(x,x1,cy+9,cy+11,cz-10.4,cz+10.4),
        box(x,x1,cy+3,-2,cz+9,cz+10.4),
        box(x,x1,cy+3,15.9,cz-10.4,cz-8),
        box(x,x1,-3.5,-1.5,cz+3.7,cz+10.4),
        box(x,x1,15.7,17.7,cz-13.6,cz+13.6)]
    def dz(y):return-release*max(0.,(y+2)/14)**2
    ys=[-2+17*i/16 for i in range(17)]
    parts.append(prism([(y,cz+9+dz(y))for y in ys]+[(y,cz+10.4+dz(y))for y in reversed(ys)],'yz',x,x1))
    barb=[(10.2,10.3),(12.5,11.4),(13.,11.4),(13.,10.3)]
    parts.append(prism([(y,cz+z+dz(y))for y,z in barb],'yz',x,x1))
    return sf_safe_union(parts)


def sf_main_fork_slots(p):
    c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0));x=p.main_motor_front_x+9.3
    return box(x-.2,x+1.6,-2.,100.,c.z-14,c.z+14)


def sf_main_fork_receiver(p):
    c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0));x=p.main_motor_front_x+9.3;parts=[]
    for sign in(-1,1):
        za,zb=sorted((c.z+sign*3,c.z+sign*13.3))
        parts.extend([box(x-2.8,x-.2,5,15.5,za,zb),box(x+1.6,x+4.2,5,15.5,za,zb)])
        if sign>0:
            back=box(x-2.8,x+4.2,5,15.5,c.z+10.7,c.z+13.3)
            back=back.cut(box(x-.25,x+1.65,10,13.2,c.z+10.6,c.z+14.3))
        else:back=box(x-2.8,x+4.2,5,15.5,c.z-13.3,c.z-10.7)
        parts.append(back)
    return sf_safe_union(parts)


_sf_lid_original=arm_lid

def sf_lid_old_hooks(p):
    h=arm_hatch_geom(p);xm=(h['x0']+h['x1'])/2;parts=[]
    for sign in(-1,1):
        ya,yb=(h['y0']-h['margin'],h['y0']+1.25)if sign<0 else(h['y1']-1.25,h['y1']+h['margin'])
        parts.append(box(xm-4.65,xm+4.65,ya,yb,h['pad0']-1.65,h['pad1']+.001))
    return sf_safe_union(parts)


def sf_lid_transform(p,shape,sx):
    if sx>0:return shape
    return _mx(shape.mirror(V(0,p.arm_axis_y,0),V(0,1,0)),-1)


def sf_lid_leaves(p,release=0.):
    h=arm_hatch_geom(p);parts=[]
    for root in(h['x0']+1.6,h['x0']+(h['x1']-h['x0'])/2):
        parts.extend([box(root-.8,root+.1,h['y0']-2.1,h['y0']-1.3,h['pad0']-2,h['pad1']+.2),
            prism([(root,h['y0']-2.1),(root+12,h['y0']-2.1+release),(root+12,h['y0']-1.3+release),(root,h['y0']-1.3)],'xy',h['pad0']-2,h['pad1']-.8),
            prism([(root+10,h['y0']-3.2+release*10/12),(root+12,h['y0']-3.2+release),(root+12,h['y0']-1.3+release),(root+10,h['y0']-1.3+release*10/12)],'xy',h['pad0']-2,h['pad0']-.45)])
    return sf_safe_union(parts)


def sf_lid_released(p,sx,release=1.3):
    rigid=_sf_lid_original(p,sx).cut(_mx(sf_lid_old_hooks(p),sx))
    return sf_safe_union([rigid,sf_lid_transform(p,sf_lid_leaves(p,release),sx)])


def arm_lid(p,sx):return sf_lid_released(p,sx,0.)


def sf_lid_slots(p):
    h=arm_hatch_geom(p);parts=[]
    for root in(h['x0']+1.6,h['x0']+(h['x1']-h['x0'])/2):
        parts.extend([box(root-1.1,root+12.3,h['y0']-2.3,h['y0']+.2,h['pad0']-2.2,h['pad1']+1.5),
            box(root-1.1,root+12.3,h['y0']-h['margin']-.8,h['y0']-1.05,h['pad0']-2.4,h['pad0']-.2)])
    right=sf_safe_union(parts);return sf_safe_union([right,sf_lid_transform(p,right,-1)])


def sf_lid_counterfaces(p):
    h=arm_hatch_geom(p);parts=[]
    for root in(h['x0']+1.6,h['x0']+(h['x1']-h['x0'])/2):
        ledge=box(root+9.8,root+12.2,h['y0']-3.6,h['y0']-2.25,h['pad0']-.2,h['pad1'])
        parts.extend([ledge,sf_lid_transform(p,ledge,-1)])
    return sf_safe_union(parts)


def sf_final_frame(p):
    d=p._vs.Document;o=d.getObject('PendulumFrame')
    sh=o.SourceBase.Shape.copy().cut(o.SourceSweep.Shape.copy())
    sh=sh.cut(o.SourceMainSlots.Shape.copy())
    for name in sorted(n for n in o.PropertiesList if n.startswith('Addition')):sh=sh.fuse(getattr(o,name).Shape.copy())
    sh=sh.cut(o.SourceSwitchCuts.Shape.copy()).cut(o.SourceLidSlots.Shape.copy())
    sh=sh.fuse(layout_cnc_root(p))
    if not sh.isValid()or len(sh.Solids)!=1:raise RuntimeError('Invalid or disconnected final frame')
    return sh


BUILDERS.update({'MainPinionFork':sf_main_fork,'MainForkReceiver':sf_main_fork_receiver,'MainForkSlots':sf_main_fork_slots,
 'LidSlots':sf_lid_slots,'LidCounterfaces':sf_lid_counterfaces,'FinalFrame':sf_final_frame,
 'ArmLidR':lambda p:arm_lid(p,1),'ArmLidL':lambda p:arm_lid(p,-1)})


def sf_pcb_bridges(p):
    """Root the upper stand ahead of the complete WS envelope.

    Posts stopY18.5 before the envelopeY18.8; upper arms cross atZ49 above
    the motor/case at theirY17.8..25. External supports remain removable from
    the open cradle bay before assembly. No disconnected rail is discarded.
    """
    parts=[]
    for sign in(-1,1):
        xa,xb=sorted((sign*34.5,sign*37.1))
        parts.extend([box(xa,xb,16.,18.5,21.,51.4),box(xa,xb,17.8,25.,49.,51.4)])
    return sf_safe_union(parts)


BUILDERS['PCBBridges']=sf_pcb_bridges


def sf_winder_parts(p):
    """Bare top-open cleats with an elliptical removable-keeper head.

    Head5x4mm, neck4mm, flange bore4.4mm. The installed C flange cannot
    lift freely. For overhead service rotate its mouth toward+X, spread the
    tips0.3mm, shift0.4mm toward-X, then lift over the elliptical head. This
    avoids forcing a flange sideways into the adjacent cleat's pedestal.
    All head grooves remain externally accessible before assembly.
    """
    parts=[]
    for name,(x,y0,y1,floor)in sf_winder_specs(p).items():
        base=math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+3)**2)-.5
        bodies=[sf_stadium(x,y0,y1,3,base,floor)]
        for y in(y0,y1):
            head=Part.makeCylinder(2.5,3.7,V(0,0,floor+4.3))
            scale=App.Matrix();scale.A22=.8;head=head.transformGeometry(scale);head.translate(V(x,y,0))
            bodies.extend([Part.makeCylinder(2.5,2.8,V(x,y,floor-.1)),Part.makeCylinder(2.,1.6,V(x,y,floor+2.7)),head])
        parts.append(sf_safe_union(bodies))
    return parts


def sf_winder_service(p,name,index,lift=0,release=.3):
    x,y0,y1,floor=sf_winder_specs(p)[name];y=(y0,y1)[index]
    sh=sf_winder_keeper(p,name,index,release)
    sh.rotate(V(x,y,0),V(0,0,1),-90 if index==0 else 90)
    sh.translate(V(-.4,0,lift));return sh


def motor_model0(p):
    """Conservative full-square stock NEMA17 envelope, matching actual hardware.

    The earlier4.5mm corner chamfers underestimated the saved metal model and
    left14mm3 frame contacts atWS±90. No stock shaft or body is shortened.
    """
    g=ws_geom(p);d,y0,yf=g['d'],g['y0'],g['yf']
    return sf_safe_union([box(-21.15,21.15,y0,yf,-d-21.15,-d+21.15),
        Part.makeCylinder(11,2.5,V(0,yf,-d),V(0,1,0)),Part.makeCylinder(2.5,p.ws_shaft_length,V(0,yf,-d),V(0,1,0)),
        box(-8.1,8.1,y0,y0+9.4,-d-29.15,-d-21.1)])


_sf_lid_without_locators=sf_lid_released

def sf_lid_locators(p,sx):
    h=arm_hatch_geom(p);zt=p.arm_axis_z+21.15;x0=p.arm_motor_x;face=x0+p.motor_length;y=p.arm_axis_y
    stops=[box(x0-2.5,x0-.3,y+10,y+14,zt-3,h['pad1']+.1),
        box(face+.3,face+2.5,y+10,y+14,zt-3,h['pad1']+.1)]
    for sign in(-1,1):
        ya,yb=sorted((y+sign*21.45,y+sign*22.75))
        stops.append(box(face-3,face-1,ya,yb,zt-6,h['pad1']+.1))
    return _mx(sf_safe_union(stops),sx)


def sf_lid_released(p,sx,release=1.3):
    return sf_safe_union([_sf_lid_without_locators(p,sx,release),sf_lid_locators(p,sx)])


def arm_lid(p,sx):return sf_lid_released(p,sx,0.)


_sf_leaf_slots_only=sf_lid_slots

def sf_lid_slots(p):
    h=arm_hatch_geom(p);zt=p.arm_axis_z+21.15;x0=p.arm_motor_x;face=x0+p.motor_length;y=p.arm_axis_y
    cuts=[box(x0-2.8,x0,y+9.7,y+14.3,zt-3.3,h['pad1']+2),box(face,face+2.8,y+9.7,y+14.3,zt-3.3,h['pad1']+2)]
    for sign in(-1,1):
        ya,yb=sorted((y+sign*21.15,y+sign*23.05));cuts.append(box(face-3.3,face-.7,ya,yb,zt-6.3,h['pad1']+2))
    right=sf_safe_union(cuts)
    return sf_safe_union([_sf_leaf_slots_only(p),right,_mx(right,-1)])


BUILDERS.update({'CableRibs':cable_ribs,'ArmLidR':lambda p:arm_lid(p,1),'ArmLidL':lambda p:arm_lid(p,-1),'LidSlots':sf_lid_slots})

_sf_ws_fork_before_sun_entry=sf_ws_fork

def sf_ws_fork(p):
    """Keep the sun's+Y insertion cylinder open without removing thrust prongs."""
    fork=_sf_ws_fork_before_sun_entry(p)
    return fork.cut(Part.makeCylinder(26.8,150,V(0,-1,0),V(0,1,0)))


def sf_simple_swing_tools(p):
    """Independent convex keep-outs for the LIMITED WS motion, never a360 sweep.

    OCC7.8 can return a valid cut which still contains strictly-interior points
    of a complex fused polar envelope (saved reproducer in screwfree_v8). Keep
    that detailed clearance and correct it with separate boxes/cylinders. No
    fused cutter or mesh approximation is used for these safety cuts.
    XZ padding0.8mm and radius-derived angular spacing bound displacement
    from the nearest sample by0.8mm, including every intermediate angle. Y padding0.7mm preserves
    the measured<=1mm axial stator stop. The tooling contains the real full
    square motor, connector, cradle, both cups/covers, keeper, fork and shaft.
    """
    g=ws_geom(p);pad=.8;yp=.7;d=g['d'];y0,yf=g['y0'],g['yf'];ho=g['ho'];tp=g['tp']
    def padded(x0,x1,ya,yb,z0,z1):return box(x0-pad,x1+pad,ya-yp,yb+yp,z0-pad,z1+pad)
    zs=min(-d,p.ws_side_bottom)if p.ws_side_bottom else-d
    tools=[('motor',padded(-21.15,21.15,y0,yf,-d-21.15,-d+21.15)),
        ('connector',padded(-8.1,8.1,y0,y0+9.4,-d-29.15,-d-21.1)),
        ('cradle',padded(-ho,ho,y0,yf+tp,zs,0)),
        ('journal',Part.makeCylinder(g['rh']+pad,yf+tp-y0+2*yp,V(0,y0-yp,0),V(0,1,0))),
        ('fork',padded(-14.6,14.6,yf+tp-1,g['gy1']+2.2,-d-7.5,-d+7.5)),
        ('pinion',Part.makeCylinder(p.ws_module*(p.ws_gear_teeth/2+1)+pad,g['gy1']+p.ws_hub_length-g['gy0']+2*yp,V(0,g['gy0']-yp,-d),V(0,1,0))),
        ('shaft',Part.makeCylinder(2.5+pad,p.ws_shaft_length+2*yp,V(0,yf-yp,-d),V(0,1,0))),
        ('keeper',padded(-27,27,g['y0']+24.5,g['y0']+28.5,-55.8,-43.5))]
    ro=p.arm_coin_diameter/2+p.arm_coin_fit+1.5
    for i,(x,z,ya,yb)in enumerate(arm_coin_tubes(p)):
        # The external finger rim is1.15mm outside the cup, and its disk starts
        #1.8mm before the first coin; include the bridge toward the cradle too.
        tools.append(('cup'+str(i),Part.makeCylinder(ro+1.15+pad,yb+1.2-(ya-1.8)+2*yp,V(x,ya-1.8-yp,z),V(0,1,0))))
        xa,xb=sorted((x,math.copysign(g['hi']+.2,x)))
        tools.append(('cupbridge'+str(i),padded(xa,xb,ya-.4,yb+1.2,z-4,z+4)))
    return tools


def sf_simple_swing_angles(p,tools=None):
    """Parametric sampling bound:2*R*sin(step/4)<=0.79mm<0.8mm padding."""
    tools=sf_simple_swing_tools(p)if tools is None else tools
    radius=max(math.hypot(max(abs(sh.BoundBox.XMin),abs(sh.BoundBox.XMax)),
        max(abs(sh.BoundBox.ZMin),abs(sh.BoundBox.ZMax)))for name,sh in tools)
    step=min(1.4,math.degrees(4*math.asin(min(1.,.79/(2*radius)))))
    lo=-(swing_neg(p)+p.swing_overshoot);hi=p.swing_max+p.swing_overshoot
    count=max(1,int(math.ceil((hi-lo)/step)))
    return [lo+(hi-lo)*i/count for i in range(count+1)]


def sf_planar_convex_hull(points):
    """Monotone-chain planar hull; no 3D Boolean union or external dependency."""
    pts=sorted(set((round(x,10),round(z,10))for x,z in points))
    def cross(o,a,b):return(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    halves=[]
    for sequence in(pts,list(reversed(pts))):
        half=[]
        for point in sequence:
            while len(half)>=2 and cross(half[-2],half[-1],point)<=1e-10:half.pop()
            half.append(point)
        halves.append(half[:-1])
    return halves[0]+halves[1]


def sf_planar_swing_envelopes(p):
    """Separate convex extrusions enclosing each tool's LIMITED angular path.

    Each tool keeps its own Y band. Convex XZ profiles conservatively fill the
    interior between posed bounds without making a full360-degree cylinder.
    The padded samples and strict radius-derived spacing enclose continuous
    rotation. This avoids both a failing fused3D polar cutter and thousands of
    fragment-producing incremental3D cuts. No physical printed part is a hull.
    """
    tools=sf_simple_swing_tools(p);angles=sf_simple_swing_angles(p,tools);out=[]
    for name,tool in tools:
        bb=tool.BoundBox;points=[]
        for angle in angles:
            c=math.cos(math.radians(angle));sn=math.sin(math.radians(angle))
            for x in(bb.XMin,bb.XMax):
                for z in(bb.ZMin,bb.ZMax):points.append((x*c-z*sn,x*sn+z*c))
        loop=sf_planar_convex_hull(points);vectors=[V(x,bb.YMin,z)for x,z in loop]
        cutter=Part.Face(Part.makePolygon(vectors+[vectors[0]])).extrude(V(0,bb.YMax-bb.YMin,0))
        if not cutter.isValid()or len(cutter.Solids)!=1 or cutter.Volume<=0:
            raise RuntimeError('Invalid planar WS cutter '+name)
        out.append((name,cutter))
    return out


def sf_simple_swing_clearance(p,shape):
    """Twelve independent limited-motion convex cuts, each with postconditions."""
    import time
    started=time.monotonic();out=shape.copy()
    for name,cutter in sf_planar_swing_envelopes(p):
        previous=out.Volume;out=out.cut(cutter);volume=out.Volume
        if not out.isValid()or not math.isfinite(volume)or volume<-.000001 or volume>previous+.01:
            raise RuntimeError('Invalid planar WS frame cut '+name)
        residual=out.common(cutter).Volume
        if not math.isfinite(residual)or residual<-.000001 or residual>.001:
            raise RuntimeError('Planar WS cut retained material %s:%.9gmm3'%(name,residual))
        print('WS_PLANAR_CUT',name,'seconds',round(time.monotonic()-started,2),flush=True)
    return out


def sf_final_frame(p):
    d=p._vs.Document;o=d.getObject('PendulumFrame')
    # Native SourceBase already carries the detailed sweep clearance. Recutting
    # the same polar BREP can invalidate a valid freshly computed base.
    sh=o.SourceBase.Shape.copy()
    sh=sf_simple_swing_clearance(p,sh)
    sh=sh.cut(o.SourceMainSlots.Shape.copy())
    for name in sorted(n for n in o.PropertiesList if n.startswith('Addition')):
        sh=sh.fuse(getattr(o,name).Shape.copy())
    sh=sh.cut(o.SourceSwitchCuts.Shape.copy()).cut(o.SourceLidSlots.Shape.copy())
    sh=sh.fuse(layout_cnc_root(p))
    if not sh.isValid()or len(sh.Solids)!=1:raise RuntimeError('Invalid or disconnected final frame')
    return sh

BUILDERS['FinalFrame']=sf_final_frame


def sf_cnc_latch_slot(p):
 b=board(p,'cnc');u0,u1,v0,v1=ends(b);n0,n1=pcb_n(p,b)
 shape=box(u0-3.8,u0-p.board_fit+1.6,v0-3.2,v0+1.4,n0-14.5,n1+25)
 return placed(shape.mirror(App.Vector(0,(v0+v1)/2,0),App.Vector(0,1,0)),b['th'])

def sf_cnc_latch(p,release=0):
 """Active14.25mm x0.8mm leaf; PETG, external supports in frameX-up print.

 Root remains fixed; the full YZ beam bends quadratically before its barb,
 whose translation then stays constant. This is a connected clearance model,
 not a fatigue or load certification. Release tip1.4mm outward (+localY). The positiveY edge is outside
 the left side-motor insertion column; the old negativeY catch was cut away.
 """
 b=board(p,'cnc');u0,u1,v0,v1=ends(b);n0,n1=pcb_n(p,b);fit=p.pcb_groove_fit
 x0,x1=u0-2.2,u0-p.board_fit;ya,yb=v0-p.board_fit-1.8,v0-p.board_fit-1.
 root=n0-14.5;tip=n0-fit;start=root-1.;end=n1+fit
 def shift(z):return-release*max(0.,min(1.,(z-root)/(tip-root)))**2
 zz=[start+(end-start)*i/50 for i in range(51)]
 body=prism([(ya+shift(z),z)for z in zz]+[(yb+shift(z),z)for z in reversed(zz)],'yz',x0,x1)
 hook=prism([(u0-p.board_fit-1.7,yb-.1-release),(u0-p.board_fit,v0+1.-release),(u0-p.board_fit,yb-.1-release)],'xy',n0-fit,n1+fit)
 anchor=box(x0-.2,x1+.2,ya-.1,v0+.4,root-1.1,root+.1)
 shape=sf_safe_union([anchor,body,hook])
 return placed(shape.mirror(App.Vector(0,(v0+v1)/2,0),App.Vector(0,1,0)),b['th'])

_sf_frame_before_cnc_latch=sf_final_frame

def sf_final_frame(p):
    sh=_sf_frame_before_cnc_latch(p).cut(sf_cnc_latch_slot(p)).fuse(sf_cnc_latch(p))
    if not sh.isValid()or len(sh.Solids)!=1:raise RuntimeError('CNC latch or frame disconnected')
    return sh

BUILDERS['FinalFrame']=sf_final_frame


def sf_pcb_bridges(p):
    """Full-width PCB roots bypass CNC leaf and switch service channels.

    Posts stopY18.5 before WS toolsY18.8. The crossbars pass below the CNC
    leaf slot'sY20.6 edge, then return inboard of it. Right post stopsX39.0,
    leaving0.3mm to the removable main-key plane. All arms are2.4mm thick.
    External supports are accessible through the open electronics bay.
    """
    parts=[]
    for xa,xb,ra,rb in[(-39.7,-37.3,-32.9,-30.3),(36.4,39.0,30.3,32.9)]:
        parts.extend([box(xa,xb,16.,18.5,21.,51.4),
            box(min(xa,ra),max(xb,rb),18.,20.4,49.,51.4),
            box(ra,rb,18.,24.,49.,51.4)])
    return sf_safe_union(parts)

BUILDERS['PCBBridges']=sf_pcb_bridges


def sf_switch_keeper_local_cuts(p):
 U,vh,wh=head_dims(p);a,h,xb0,xb1,wb=switch_dims(p)
 parts=[box(xb1-.6,.1,-p.switch_plunger_diameter/2-.3,p.switch_plunger_diameter/2+.3,0.,wh+1.),box(-U-.1,.1,-vh-.1,vh+.1,3.15,wh+.1),box(-U-2.45,-U-.05,-3.1,3.1,-12.3,wh+.1),box(-U-.05,-U+.4,-2.95,2.95,-5.85,-4.95)]
 for sign in (-1,1):
  va,vb=sorted((sign*(vh-.5),sign*(vh+.1)));parts.append(box(-2.,-1.,va,vb,-.7,wh+.1))
 return fuse(parts)

def sf_switch_keeper_cuts(p):return fuse([_placed(sf_switch_keeper_local_cuts(p),stop_matrix(p,s))for s in (1,-1)])

def sf_switch_keeper_local(p,release=0.):
 U,vh,wh=head_dims(p);parts=[box(-U-.9,-.35,-vh-.95,vh+.95,3.25,4.4)]
 for sign in (-1,1):
  va,vb=sorted((sign*(vh+.15),sign*(vh+.95)));parts.append(box(-2.4,-.6,va,vb,-.5,3.3));va,vb=sorted((sign*(vh-.3),sign*(vh+.95)));parts.append(box(-1.8,-1.2,va,vb,-.5,3.3))
 def shift(w):return -release*((3.3-w)/10.2)**2
 ws=[3.3-15.3*i/30 for i in range(31)]
 polygon=[(-U-.85+shift(w),w)for w in ws]+[(-U-.15+shift(w),w)for w in reversed(ws)]
 parts.append(prism(polygon,'xz',-2.8,2.8))
 polygon=[(-U-.85+shift(w),w)for w in (-5.1,-5.7)]+[(-U+.25+shift(w),w)for w in (-5.7,-5.1)]
 parts.append(prism(polygon,'xz',-2.8,2.8))
 return fuse(parts)

def sf_switch_keeper(p,sign,release=0.):return _placed(sf_switch_keeper_local(p,release),stop_matrix(p,sign))

_sf_frame_before_switch_keepers=sf_final_frame

def sf_final_frame(p):
    sh=_sf_frame_before_switch_keepers(p).cut(sf_switch_keeper_cuts(p))
    if not sh.isValid()or len(sh.Solids)!=1:raise RuntimeError('Switch entry cut invalid/disconnected frame')
    return sh

BUILDERS.update({'FinalFrame':sf_final_frame,'SwitchKeeperA':lambda p:sf_switch_keeper(p,1),
    'SwitchKeeperB':lambda p:sf_switch_keeper(p,-1)})


def sf_xt60_gate_box(a,b,c,d,e,f):return Part.makeBox(b-a,d-c,f-e,V(a,c,e))

def sf_xt60_gate_prism(points,z0,z1):return Part.Face(Part.makePolygon([V(x,y,z0)for x,y in points]+[V(*points[0],z0)])).extrude(V(0,0,z1-z0))

def sf_xt60_gate_dimensions(g,p):
    xm=g['x0']+p.xt60_fit+p.xt60_width/2;ym=g['y0']+p.xt60_fit+p.xt60_thickness/2
    shoulder=g['zf']-6.5;yo=g['y0']-1.5;top=g['zr']+1.5
    return dict(x=xm,y=ym,shoulder=shoulder,z0=shoulder-2.2,z1=shoulder-.2,yo=yo,frame_top=top,
                left=(g['x0']-1.2+.3,g['x0']-1.2+2.3),right=(g['xt']-2.3,g['xt']-.3))

def sf_xt60_gate_raw(g,p,release=0.):
    a=sf_xt60_gate_dimensions(g,p);x,y,z0,z1=a['x'],a['y'],a['z0'],a['z1'];parts=[]
    left,right=a['left'],a['right']
    parts.append(sf_xt60_gate_box(left[0]-.4,right[1]+.4,y-5.2,y-3.2,z0,z1))
    # Bottom leaves grow directly from the flat back bar. Root-fixed quadratic
    # displacement represents clearance, not a measured fatigue/strength result.
    for sign in(-1,1):
        def shift(v):return release*max(0,min(1,(v+3.2)/7.4))**2
        ys=[-3.3+7.5*i/24 for i in range(25)]
        pts=[(x+sign*(6.2+shift(v)),y+v)for v in ys]+[(x+sign*(7.0+shift(v)),y+v)for v in reversed(ys)]
        parts.append(sf_xt60_gate_prism(pts,z0,z1))
        pts=[(x+sign*(r+shift(v)),y+v)for r,v in[(5.8,3.2),(5.8,4.2),(7.,4.2),(7.,3.2)]]
        parts.append(sf_xt60_gate_prism(pts,z0,z1))
    for xa,xb in(left,right):
        parts.extend([sf_xt60_gate_box(xa,xb,a['yo']-1.8,y-3.2,z0,z1),
            sf_xt60_gate_box(xa,xb,a['yo']-1.8,a['yo']-.2,z0,a['frame_top']+1.6),
            sf_xt60_gate_box(xa,xb,a['yo']-.3,a['yo']+1.2,a['frame_top']+.2,a['frame_top']+1.6)])
    out=parts[0]
    for s in parts[1:]:out=out.fuse(s)
    return out

def sf_xt60_gate(p,release=0.):
    return _xt60_centered(p,sf_xt60_gate_raw(xt60_geom(p),p,release))

BUILDERS['XT60Gate']=sf_xt60_gate


def sf_xt60_gate_box(a,b,c,d,e,f):return Part.makeBox(b-a,d-c,f-e,V(a,c,e))

def sf_xt60_gate_prism(points,z0,z1):return Part.Face(Part.makePolygon([V(x,y,z0)for x,y in points]+[V(*points[0],z0)])).extrude(V(0,0,z1-z0))

def sf_xt60_gate_dimensions(g,p):
    xm=g['x0']+p.xt60_fit+p.xt60_width/2;ym=g['y0']+p.xt60_fit+p.xt60_thickness/2
    shoulder=g['zf']-6.5;yo=g['y0']-1.5;top=g['zr']+1.5
    return dict(x=xm,y=ym,shoulder=shoulder,z0=shoulder-2.2,z1=shoulder-.2,yo=yo,frame_top=top,
                left=(g['x0']-1.2+.3,g['x0']-1.2+2.3),right=(g['xt']-2.3,g['xt']-.3))

def sf_xt60_gate_raw(g,p,release=0.):
    a=sf_xt60_gate_dimensions(g,p);x,y,z0,z1=a['x'],a['y'],a['z0'],a['z1'];parts=[]
    left,right=a['left'],a['right']
    parts.append(sf_xt60_gate_box(left[0]-.4,right[1]+.1,y-5.2,y-3.2,z0,z1))
    # Bottom leaves grow directly from the flat back bar. Root-fixed quadratic
    # displacement represents clearance, not a measured fatigue/strength result.
    for sign in(-1,1):
        def shift(v):return release*max(0,min(1,(v+3.2)/7.4))**2
        ys=[-3.3+7.5*i/24 for i in range(25)]
        pts=[(x+sign*(6.2+shift(v)),y+v)for v in ys]+[(x+sign*(7.0+shift(v)),y+v)for v in reversed(ys)]
        parts.append(sf_xt60_gate_prism(pts,z0,z1))
        pts=[(x+sign*(r+shift(v)),y+v)for r,v in[(5.8,3.2),(5.8,4.2),(7.,4.2),(7.,3.2)]]
        parts.append(sf_xt60_gate_prism(pts,z0,z1))
    for index,(xa,xb) in enumerate((left,right)):
        if index==0:xa+=5.;xb+=5.
        parts.extend([sf_xt60_gate_box(xa,xb,a['yo']-1.8,y-3.2,z0,z1),
            sf_xt60_gate_box(xa,xb,a['yo']-1.8,a['yo']-.2,z0,a['frame_top']+1.6),
            sf_xt60_gate_box(xa,xb,a['yo']-.3,a['yo']+1.2,a['frame_top']+.2,a['frame_top']+1.6)])
    out=parts[0]
    for s in parts[1:]:out=out.fuse(s)
    return out

_sf_frame_before_xt60_service=sf_final_frame

def sf_xt60_service_clearance(p):
    g=xt60_geom(p);b=bay_geom(p)
    return box(2.5,18.,b['yo0']-p.xt60_width-.2,b['yo0']+.3,g['zr']-4.,g['zr']+3.5)

def sf_xt60_entry_cuts(p):
    """Two stepped open-minusY tools preserve stops around the solder tail."""
    stock=xt60_model(p);bb=stock.BoundBox;zr=xt60_geom(p)['zr']
    cup=stock.common(box(-100,100,-100,100,zr+.05,zr+12)).BoundBox
    return [box(bb.XMin-.3,bb.XMax+.3,-100,bb.YMax+.4,bb.ZMin-.3,zr+.2),
        box(cup.XMin-.3,cup.XMax+.3,-100,cup.YMax+.4,zr-.1,bb.ZMax+.3)]

def sf_final_frame(p):
    sh=_sf_frame_before_xt60_service(p).cut(sf_xt60_service_clearance(p))
    body,cuts,hook=xt60_cradle(p)
    # Restore only the real mounting cradle's stock-sized stop/rim, whose
    # accessible gate hangs on it. The motor service relief remains outside it.
    sh=sh.fuse(body.cut(cuts).cut(xt60_tail_clearance(p))).fuse(hook)
    for cutter in sf_xt60_entry_cuts(p):sh=sh.cut(cutter)
    if not sh.isValid()or len(sh.Solids)!=1:raise RuntimeError('XT60 service channel invalid/disconnected frame')
    return sh

BUILDERS.update({'FinalFrame':sf_final_frame,'XT60Gate':sf_xt60_gate})


# Exposed corner relief permits the existing stepdown rail to flex for insertion.
# The CNC board is removed before this service operation. Both retained rails
# remain connected; the cut creates no roof or closed support cavity.
_sf_frame_before_stepdown_release_relief = sf_final_frame

def sf_stepdown_release_clearance(p):
    b = board(p, 'cnc')
    u0, u1, v0, v1 = ends(b)
    n0, n1 = pcb_n(p, b)
    top = n1 + p.pcb_groove_fit + p.pcb_groove_depth + p.board_fit + p.tray_lip_thickness
    outer = v1 + p.board_fit + p.tray_wall
    return placed(box(u0 - .5, u1 + .5, outer - .55, outer + .06, top - .4, top + .1), b['th'])

def sf_final_frame(p):
    before = _sf_frame_before_stepdown_release_relief(p)
    after = before.cut(sf_stepdown_release_clearance(p))
    if not after.isValid() or len(after.Solids) != 1 or after.Volume > before.Volume + .000001:
        raise RuntimeError('Invalid stepdown release edge relief')
    return after

BUILDERS['FinalFrame'] = sf_final_frame


# Simple revision: integral cap catches, broad winding spools and fixed trim cup.
_simple_previous_frame=sf_final_frame

def simple_cap_mounts(p):
    he=holder_end(p);parts=[]
    for a in CAP_MOUNT_ANGLES:
        q=sf_safe_union([box(he-12.5,he-9.5,28,50.1,-3.8,3.8),
          box(he-12.5,he+2.2,46.7,51.5,-3.8,3.8)])
        q=q.cut(box(he-10.0,he-7.95,50.2,54.,-4.2,4.2))
        parts.append(rx(q,a))
    q=sf_safe_union(parts);return sf_safe_union([q,_mx(q,-1)])

def simple_cap_tabs(p,sx,release=0.):
    he=holder_end(p);parts=[]
    for a in CAP_MOUNT_ANGLES:
        # Root grows out of the existing radial spoke; long exposed leaf is integral.
        root=box(he+2.4,he+4.0,30,53.2,-3.8,3.8)
        pts=[]
        outline=[(he-9.8,52.),(he+2.6,52.),(he+2.6,53.2),(he-9.8,53.2)]
        for i,(x,y) in enumerate(outline):
            x1,y1=outline[(i+1)%len(outline)]
            for j in range(33):
                t=j/33.;u=x+(x1-x)*t;v=y+(y1-y)*t;f=max(0,min(1,(he+2.6-u)/12.4));pts.append((u,v+release*f*f))
        beam=prism(pts,'xy',-3.8,3.8)
        hook=prism([(he-9.8,52.1+release),(he-8.8,50.5+release),(he-8.1,50.5+release),(he-8.1,52.2+release)],'xy',-3.8,3.8)
        parts.append(rx(sf_safe_union([root,beam,hook]),a))
    return _mx(sf_safe_union(parts),sx)

def simple_winder_parts(p):
    """Earlier integral stadium spools, with central top entry kept open.

    Broad continuous cores replace little grooved pegs. Only the rounded ends
    have integral flared lips: the straight centre has no wall or roof. A
    connected cable lays over the centre and wraps around the accessible sides.
    Frame x-up printing requires accessible external support under the lips.
    """
    out=[]
    for name,(x,y0,y1,floor) in sf_winder_specs(p).items():
        base=math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+3)**2)-.5
        q=sf_stadium(x,y0,y1,3.,base,floor+5.).fuse(sf_stadium(x,y0,y1,5.4,floor-1.,floor))
        for y in (y0,y1):
            q=q.fuse(Part.makeCone(3.,4.8,1.8,V(x,y,floor+5.)))
            q=q.fuse(Part.makeCylinder(4.8,1.2,V(x,y,floor+6.8)))
        out.append(q)
    return out

def simple_balance_geom(p):
    return dict(x=float(getattr(p._vs,'balance_x',-35.)),z=-69.,y0=-25.,y1=14.,ri=9.9,ro=11.4,n=24)

def simple_balance_trough(p):
    g=simple_balance_geom(p);x,z,y0,y1,ri,ro=(g[k]for k in ('x','z','y0','y1','ri','ro'))
    outer=Part.makeCylinder(ro,y1-y0,V(x,y0,z),V(0,1,0))
    bore=Part.makeCylinder(ri,y1-y0-3.2,V(x,y0+1.6,z),V(0,1,0))
    top=box(x-ro-1,x+ro+1,y0+1.6,y1-1.6,z+.5,z+ro+1)
    return outer.cut(bore).cut(top)

def simple_balance_clearance(p):
    g=simple_balance_geom(p);x,z,y0,y1,ri=(g[k]for k in ('x','z','y0','y1','ri'))
    return sf_safe_union([Part.makeCylinder(ri,y1-y0-3.2,V(x,y0+1.6,z),V(0,1,0)),
       box(x-ri,x+ri,y0+1.6,y1-1.6,z,z+30)])

def simple_balance_cover(p,release=0.):
    g=simple_balance_geom(p);x,z,y0,y1,ri,ro=(g[k]for k in ('x','z','y0','y1','ri','ro'))
    out=Part.makeCylinder(ro+.3,y1-y0,V(x,y0,z),V(0,1,0)).cut(Part.makeCylinder(ri+.25,y1-y0+.4,V(x,y0-.2,z),V(0,1,0)))
    out=out.common(box(x-ro-1,x+ro+1,y0-.1,y1+.1,z+.8,z+ro+1))
    out=out.fuse(box(x-13.6,x+13.6,y0,y1,z+10.4,z+11.8))
    root=z+10.4
    for sign in(-1,1):
        xa,xb=sorted((x+sign*12.4,x+sign*13.6))
        leaf=box(xa,xb,-9.,-1.,z-2.,root+.01)
        ha,hb=sorted((x+sign*10.9,x+sign*12.6))
        leaf=leaf.fuse(box(ha,hb,-9.,-1.,z-2.,z-.8))
        if release:
            mat=App.Matrix();mat.A13=-sign*release/12.4;mat.A14=sign*release*root/12.4;leaf=leaf.transformGeometry(mat)
        out=out.fuse(leaf)
    return out


def simple_balance_coins(p):
    g=simple_balance_geom(p);t=p.arm_coin_thickness
    return Part.makeCompound([Part.makeCylinder(p.arm_coin_diameter/2,t,V(g['x'],g['y0']+1.8+i*t,g['z']),V(0,1,0))for i in range(g['n'])])

def sf_final_frame(p):
    base=_simple_previous_frame(p)
    q=base.fuse(simple_balance_trough(p)).cut(simple_balance_clearance(p))
    if not q.isValid()or len(q.Solids)!=1:raise RuntimeError('Simple trim trough disconnected or invalid')
    return q

BUILDERS.update({'CapMounts':simple_cap_mounts,'CapTabsR':lambda p:simple_cap_tabs(p,1),'CapTabsL':lambda p:simple_cap_tabs(p,-1),
  'CapClearanceR':lambda p:dummy(p),'CapClearanceL':lambda p:dummy(p),
  'CableRibs':lambda p:sf_safe_union(simple_winder_parts(p)),'FinalFrame':sf_final_frame,
  'BalanceCover':simple_balance_cover,'BalanceCoins':simple_balance_coins})

# The entire large coin pod slides along an externally open T rail for real trim.
def simple_balance_rail(p,release=0.):
    track=sf_safe_union([box(-66.,-20.,6.5,13.5,-58.,-55.),box(-66.,-20.,8.5,11.5,-55.,-51.),
       box(-22.,-15.5,8.,12.,-64.,-44.),box(-21.,-19.,4.5,15.5,-60.5,-51.),
       box(-68.,-64.,3.,11.5,-60.,-54.)])
    # Long exposed integral stop; pull towards -Y to release the whole pod.
    pts=[]
    outline=[(-66.,3.),(-49.,3.),(-49.,4.2),(-66.,4.2)]
    for i,(x,y)in enumerate(outline):
        xx,yy=outline[(i+1)%len(outline)]
        for j in range(41):
            t=j/41.;u=x+(xx-x)*t;v=y+(yy-y)*t;f=max(0,min(1,(u+66.)/17.));pts.append((u,v-release*f*f))
    track=track.fuse(prism(pts,'xy',-60.,-53.))
    track=track.fuse(box(-49.7,-48.5,4.1-release,6.2-release,-60.,-52.))
    # One-millimetre continuous rack, extruded2mm: no separate little pins.
    phase=float(getattr(p._vs,'balance_x',-35.))
    for i in range(-40,41):
        xc=phase+i*1.
        if -48.<xc<-21.:
            track=track.fuse(prism([(xc-.5,13.5),(xc,13.95),(xc+.5,13.5)],'xy',-57.5,-55.5))
    return track

_simple_trough_base=simple_balance_trough

def simple_balance_pod(p,release=0.):
    g=simple_balance_geom(p);x=g['x']
    q=_simple_trough_base(p)
    carriage=box(x-9.,x+9.,4.5,15.5,-60.5,-51.5)
    slot=sf_safe_union([box(x-9.2,x+9.2,6.2,13.8,-58.3,-54.7),
      box(x-9.2,x+9.2,8.2,11.8,-54.9,-51.3)])
    carriage=carriage.cut(slot)
    # Open relief gives the broad spring pawl twelve millimetres of free length.
    carriage=carriage.cut(box(x-7.5,x+6.5,13.8,15.7,-59.,-53.))
    leaf=box(x-7.,x+7.,14.15+release,15.15+release,-58.5,-53.5)
    tooth=prism([(x-7.,14.2+release),(x-6.5,13.55+release),(x-6.,14.2+release)],'xy',-57.4,-55.6)
    q=sf_safe_union([q,carriage,leaf,tooth])
    return q.cut(slot)


def simple_balance_track_clearance(p):
    # Only this small lower-bay interface is relieved. The new cross rail
    # bypasses it and roots into the battery-bay wall above and below.
    return sf_safe_union([box(-52.,-18.,-25.2,14.2,-81.,-56.9),box(-50.,-20.,4.2,15.7,-60.8,-51.2)])


def sf_final_frame(p):
    base=_simple_previous_frame(p)
    q=base.cut(simple_balance_track_clearance(p)).fuse(simple_balance_rail(p))
    if not q.isValid()or len(q.Solids)!=1:raise RuntimeError('Simple trim rail disconnected or invalid')
    return q

_simple_cap_tabs_untrimmed=simple_cap_tabs

def simple_cap_tabs(p,sx,release=0.):
    q=_simple_cap_tabs_untrimmed(p,sx,release)
    return q.common(Part.makeSphere(p.inner_ball_radius-p.rotation_gap))

BUILDERS.update({'CapTabsR':lambda p:simple_cap_tabs(p,1),'CapTabsL':lambda p:simple_cap_tabs(p,-1),
 'BalancePod':simple_balance_pod,'FinalFrame':sf_final_frame})

# High trim-pod feasibility revision: fixed upper ballast improves the weaker
# lean rather than adding more restoring moment below the axle.
_low_balance_rail=simple_balance_rail

def simple_balance_geom(p):
    return dict(x=float(getattr(p._vs,'balance_x',-29.)),z=45.,y0=-43.5,y1=15.4,ri=9.9,ro=11.4,n=38)

def simple_balance_rail(p,release=0.):
    # Keep the already exposed stop/root layout; reflect the T profile so it
    # supports the pod from below and roots in the holder crown, away from PCBs.
    q=_low_balance_rail(p,release)
    q=q.mirror(V(0,0,-12.),V(0,0,1));q.translate(V(9.,0,0))
    # Earlier right stop is removed, replaced by the stated -25mm travel end.
    q=q.cut(box(-12.1,-9.9,4.4,15.6,26.9,36.6))
    q=q.fuse(box(-16.,-14.8,4.5,15.5,27.5,36.5))
    return q

def simple_balance_pod(p,release=0.):
    g=simple_balance_geom(p);x=g['x'];q=_simple_trough_base(p)
    carriage=box(x-9.,x+9.,4.5,15.5,27.5,36.5)
    slot=sf_safe_union([box(x-9.2,x+9.2,6.2,13.8,30.7,34.3),box(x-9.2,x+9.2,8.2,11.8,27.3,31.1)])
    carriage=carriage.cut(slot).cut(box(x-7.5,x+6.5,13.8,15.7,29.,35.))
    leaf=box(x-7.,x+7.,14.15+release,15.15+release,29.5,34.5)
    tooth=prism([(x-7.,14.2+release),(x-6.5,13.55+release),(x-6.,14.2+release)],'xy',31.6,33.4)
    return sf_safe_union([q,carriage,leaf,tooth]).cut(slot)

def simple_balance_track_clearance(p):
    return sf_safe_union([box(-46.,-10.,-43.7,15.7,33.3,57.1),box(-46.,-10.,2.7,15.85,27.2,36.8)])

BUILDERS.update({'BalancePod':simple_balance_pod,'FinalFrame':sf_final_frame})

_high_rail_with_sliding_stops=simple_balance_rail

def simple_balance_rail(p,release=0.):
    q=_high_rail_with_sliding_stops(p,0.)
    # Remove the obsolete sliding-only leaf and stops. Broad fixed end lands
    # bound calibration travel; the pod now snaps on vertically for assembly.
    q=q.cut(box(-59.5,-38.,-.2,6.3,28.8,36.1))
    q=q.cut(box(-16.1,-14.7,4.4,15.6,27.4,36.6))
    q=q.fuse(box(-44.1,-43.,4.5,15.5,27.5,36.5))
    q=q.fuse(box(-13.,-11.8,4.5,15.5,27.5,36.5))
    return q


def simple_balance_pod(p,release=0.,pawl_release=None):
    """One large open cup with four exposed14mm snap leaves, no little keys.

    With CNC removed, spread the front pair towards−Y and rear pair towards+Y,
    lower the pod over its broad T rail, then release. One rear leaf is also
    the 1mm trim-index pawl. It alone releases for left/right calibration.
    The real leaf solids shear about the fixed43.5mm root, conserving material.
    """
    g=simple_balance_geom(p);x=g['x'];cup=_simple_trough_base(p)
    slot=sf_safe_union([box(x-12.8,x+12.8,6.2,13.8,30.7,34.3),box(x-12.8,x+12.8,8.2,11.8,27.0,31.1)])
    cup=cup.cut(slot)
    # Open gaps isolate the actual flexing leaves below their fixed root plane.
    # Without these, the nominal wall would swallow part of a deflected leaf.
    for xs in(-1,1):
        xa,xb=sorted((x+xs*9.6,x+xs*12.8))
        cup=cup.cut(box(xa,xb,2.8,6.3,29.3,43.5)).cut(box(xa,xb,13.1,15.9,29.3,43.5))
    parts=[cup]
    for xs in(-1,1):
        xa,xb=sorted((x+xs*9.8,x+xs*12.6))
        parts.append(box(xa,xb,4.9,15.1,43.5,45.5))
        for ys in(-1,1):
            ya,yb=(4.9,6.1)if ys<0 else(13.3,14.3)
            leaf=box(xa,xb,ya,yb,29.5,43.6)
            ha,hb=(6.0,8.1)if ys<0 else(11.9,14.0)
            leaf=leaf.fuse(box(xa,xb,ha,hb,29.5,30.7))
            if xs<0 and ys>0:
                leaf=leaf.fuse(prism([(x-12.,13.3),(x-11.5,12.55),(x-11.,13.3)],'xy',31.6,33.4))
            rel=release if ys<0 else (release*1.4/1.9 if pawl_release is None else pawl_release)
            if rel:
                mat=App.Matrix();mat.A23=-ys*rel/14.;mat.A24=ys*rel*43.5/14.;leaf=leaf.transformGeometry(mat)
            parts.append(leaf)
    return sf_safe_union(parts)

BUILDERS.update({'BalancePod':simple_balance_pod,'FinalFrame':sf_final_frame})


_simple_old_side_ext = side_ext

def simple_side_ext(p, sx, release=0.):
    """Integral two-leaf head:6mm relaxed/4.8mm released; passes8mm bearing.

    A1.6mm through split is open at the print bed and from the exposed tip.
    Print tip-down: both leaf tips start on the bed and join at the root.
    Release shears the actual two rooted leaves, conserving each leaf volume;
    this bounded clearance model does not certify PETG fatigue or snap force.
    """
    end=arm_x(p)[4];root=end-9.;stop=end+2.4
    old=_simple_old_side_ext(p,1).cut(box(end-.8,end+8.,-12.,12.,-12.,12.))
    head=fuse([xcyl(2.4,end-.81,end+.2),xcyl(3.,end+.2,end+1.1),Part.makeCone(3.,2.4,1.3,V(end+1.1,0,0),V(1,0,0))])
    head=head.cut(box(end+.1,stop+.1,1.8,12.,-12.,12.)).cut(box(end+.1,stop+.1,-12.,-1.8,-12.,12.))
    whole=old.fuse(head).cut(box(root,stop+.1,-12.,12.,-.8,.8))
    if release:
        fixed=whole.common(box(-100,root,-100,100,-100,100));pieces=[fixed]
        for sign in (-1,1):
            leaf=whole.common(box(root,stop+.01,-100,100,0 if sign>0 else -100,100 if sign>0 else 0))
            slope=-sign*release/(end+.2-root)
            mat=App.Matrix();mat.A31=slope;mat.A34=-slope*root
            pieces.append(leaf.transformGeometry(mat))
        whole=fuse(pieces)
    return _mx(whole,sx)

side_ext=simple_side_ext
BUILDERS.update({'SideExtR':lambda p:side_ext(p,1),'SideExtL':lambda p:side_ext(p,-1)})



_simple_four_leaf_pod=simple_balance_pod
def simple_balance_pod(p,release=0.,pawl_release=None):
    q=_simple_four_leaf_pod(p,release,pawl_release);x=simple_balance_geom(p)['x']
    # Two broad25mm release pads link each pair: two pads, never four tiny tips.
    for ys in(-1,1):
        ya,yb=(4.9,6.1)if ys<0 else(13.3,14.3)
        bar=box(x-12.6,x+12.6,ya,yb,31.,33.)
        rel=release if ys<0 else (release*1.4/1.9 if pawl_release is None else pawl_release)
        if rel:
            mat=App.Matrix();mat.A23=-ys*rel/14.;mat.A24=ys*rel*43.5/14.;bar=bar.transformGeometry(mat)
        q=q.fuse(bar)
    return q

_small_ws_retainer=sf_ws_retainer
def sf_ws_retainer(p,release=0.):
    q=_small_ws_retainer(p,release);end=ws_geom(p)['gy1'];y0,y1=end+2.3,end+4.3
    loop=Part.makeCylinder(6.,y1-y0,V(0,y0,10.),V(0,1,0)).cut(Part.makeCylinder(4.,y1-y0+.4,V(0,y0-.2,10.),V(0,1,0)))
    return q.fuse(box(-1.5,1.5,y0,y1,2.6,5.5)).fuse(loop)

BUILDERS.update({'BalancePod':simple_balance_pod,'WSRetainerClip':sf_ws_retainer})

_wide_T_rail=simple_balance_rail
def simple_balance_rail(p,release=0.):
    q=_wide_T_rail(p,release)
    # Narrow only the rear cap lip; the rear release stays forward of the
    # untouched PCB bridge (Y16mm), even while the pod is unclipped.
    q=q.cut(box(-58.,-13.1,12.8,15.7,30.9,34.1))
    phase=float(getattr(p._vs,'balance_x',-29.))
    for i in range(-40,41):
        xc=phase+i
        if -43.<xc<-14.:q=q.fuse(prism([(xc-.5,12.8),(xc,13.25),(xc+.5,12.8)],'xy',31.5,33.5))
    return q
BUILDERS.update({'BalancePod':simple_balance_pod,'FinalFrame':sf_final_frame})

_plain_trough_before_cover_windows=_simple_trough_base
def _simple_trough_base(p):
    q=_plain_trough_before_cover_windows(p);g=simple_balance_geom(p);x,z=g['x'],g['z']
    # Exterior1.6mm-high hook windows,1.5mm wall depth: direct1.3mm pick
    # access from outside; there is no support behind a smaller hidden opening.
    return q.cut(box(x-14.,x-9.7,-9.2,-.8,z-2.2,z-.6)).cut(box(x+9.7,x+14.,-9.2,-.8,z-2.2,z-.6))
BUILDERS.update({'BalanceCover':simple_balance_cover})

# Final high rail, directly constructed without obsolete sliding-stop material.
def simple_balance_rail(p,release=0.):
    q=sf_safe_union([box(-57.,-11.,6.5,12.5,31.,34.),box(-57.,-11.,8.5,11.5,27.,31.),
      box(-15.,-6.5,8.,12.,20.,40.),box(-44.1,-43.,4.5,15.5,27.5,36.5),box(-13.,-11.8,4.5,15.5,27.5,36.5)])
    phase=float(getattr(p._vs,'balance_x',-29.))
    for i in (-13,-12,-11,-10):
        xc=phase+i
        q=q.fuse(prism([(xc-.5,12.5),(xc,12.95),(xc+.5,12.5)],'xy',31.5,33.5))
    return q
BUILDERS['FinalFrame']=sf_final_frame

_trough_endwall_profile=_simple_trough_base
def _simple_trough_base(p):
    g=simple_balance_geom(p);q=_trough_endwall_profile(p)
    # Lower end walls retain the coin stack axially; the broad cover supplies
    # its upper enclosure. Full-height circular end walls would clash with it.
    return q.cut(box(g['x']-13,g['x']+13,g['y0']-.1,g['y1']+.1,g['z']+.5,g['z']+13))

# The lower cap leaf also passes a neighboring crown patch. Relieve the
# complete exterior window, not only the separately generated cap post.
_frame_before_complete_cap_window=sf_final_frame
def simple_cap_window_tools(p):
    he=holder_end(p);parts=[]
    for a in CAP_MOUNT_ANGLES:parts.append(rx(box(he-10.2,he-7.95,50.,55.2,-4.3,4.3),a))
    q=sf_safe_union(parts);return sf_safe_union([q,_mx(q,-1)])
def sf_final_frame(p):
    q=_frame_before_complete_cap_window(p).cut(simple_cap_window_tools(p))
    if not q.isValid()or len(q.Solids)!=1:raise RuntimeError('Cap release window disconnected frame')
    return q
BUILDERS['FinalFrame']=sf_final_frame

# Existing-mass layout: no auxiliary balance pod or coins. Only the fixed
# battery bay moves; the weight-shift stub and sun stay on the original axis.
DEFAULTS.update(battery_x=-4.9)
_layout_bay_box_original=bay_box
_layout_bay_cavity_original=bay_cavity
_layout_bay_snap_original=bay_snap
_layout_lid_original=sf_lid_released

def _layout_translate_x(shape,x):
    shape=shape.copy();shape.translate(V(x,0,0));return shape

def bay_box(p):
    B=bay_geom(p);x=p.battery_x
    q=_layout_translate_x(_layout_bay_box_original(p),x)
    # Broad bridge remains rooted to the shifted sleeve and reaches both sides
    # of the unchanged stub. Print X-up; transverse underside needs accessible
    # support, removed from the fully open cradle bay before installation.
    lo=min(x-B['xo'],-p.ws_stub_radius-2.)
    hi=max(x+B['xo'],p.ws_stub_radius+2.)
    bridge=box(lo,hi,B['y1']-.4,B['yo1'],min(B['zo1'],-6.)-.5,6.)
    return q.fuse(bridge)

def bay_web(p):
    B=bay_geom(p);x=p.battery_x
    x1=p.side_stepper_position-p.motor_clearance-p.motor_back_wall+.5
    return fuse([box(x+B['xo']-.5,x1,B['yo0'],B['yo1']-.01,-1.5,1.5),
                 box(-x1,x-B['xo']+.5,B['yo0'],B['yo1']-.01,-1.5,1.5)])

def bay_cavity(p):return _layout_translate_x(_layout_bay_cavity_original(p),p.battery_x)
def bay_snap(p):return _layout_translate_x(_layout_bay_snap_original(p),p.battery_x)

def sf_lid_released(p,sx,release=1.3):
    # Apply main-drive clearance after all locators and flexible leaves exist.
    # This same live motor envelope serves both sides for the centered layout.
    return _layout_lid_original(p,sx,release).cut(main_drive_clearance(p,.8))

def arm_lid(p,sx):return sf_lid_released(p,sx,0.)

def sf_final_frame(p):
    q=_simple_previous_frame(p).cut(simple_cap_window_tools(p))
    # Preserve the independently checked axial cap datums from the published
    # native (the old builder applied these as a final exact material delta).
    he=holder_end(p);lands=[]
    for a in CAP_MOUNT_ANGLES:
        lands.append(rx(sf_safe_union([box(he+1.2,he+2.2,46.7,51.5,-3.8,3.8),
            box(he-7.95,he-7.7,50.2,51.5,-3.8,3.8)]),a))
    right=sf_safe_union(lands);q=q.fuse(right).fuse(_mx(right,-1))
    if not q.isValid()or len(q.Solids)!=1:raise RuntimeError('Existing-mass frame invalid/disconnected')
    return q

BUILDERS.update({'SledBlock':bay_box,'WebSled':bay_web,
 'SledChannel':lambda p:fuse([bay_cavity(p),back_bore(p),arm_sweep(p),xt60_cradle(p)[1],switch_keepout(p)]),
 'MainLatchHooks':lambda p:fuse([rx(main_latch_hooks(p),p.main_tilt),bay_snap(p),xt60_cradle(p)[2],stub(p),switch_heads(p)]).cut(arm_hatch_passage(p)),
 'ArmLidR':lambda p:arm_lid(p,1),'ArmLidL':lambda p:arm_lid(p,-1),'FinalFrame':sf_final_frame})

# The previous negative-Y CNC arch used the old main-holder back/front as its
# polygon vertices. Centering the motor inverted that polygon and created
# detached spikes aboveZ72. Keep the actual board rails and positive-Y arch;
# root its negative edge at the central gap between the two motor hatches.
def cnc_stand(p):
    b=board(p,'cnc');bf=p.board_fit;u0,u1,v0,v1=ends(b);F=frame_refs(p);ce=-F['cyl_end']
    ua,ub=u0-bf-2.,u1+bf+p.tray_wall
    wm,(mlo,mhi,nb,nt)=rail_u(p,b,-1,ua,ub,True)
    wp,(plo,phi,_,_)=rail_u(p,b,1,ua,ub,False)
    top=nb+.1;zc=cnc_arch_foot(p);h=top-zc
    parts=[wm,wp,box(-3.1,3.1,mlo,mhi,min(top-1.,58.),63.)]
    parts.append(bx(ua,ce+.5,plo,phi,zc,top))
    parts.append(prism([(ce,zc),(ce+.5,zc),(ce+.5+h,top),(-ce-.5-h,top),(-ce-.5,zc),(-ce,zc),(-ce,top+.1),(ce,top+.1)],'xz',plo,phi))
    if ub>F['cyl_end']:parts.append(bx(F['cyl_end']-.5,ub,plo,phi,zc,top))
    s=fuse(parts)
    zr=math.sqrt(p.side_holder_radius**2-mhi**2)+.5
    s=s.cut(bx(u0+6,u0+6+p.snap_slit,mlo-1,mhi+1,zr,nt+1))
    return placed(s,b['th'])

def sf_lid_released(p,sx,release=1.3):
    q=_layout_lid_original(p,sx,release)
    if sx<0:
        # Inboard/-Y motor-top foot is intersected by the centered main body.
        # Omit that named foot, like the established three-foot right lid.
        # The other three support points form a triangle; all six-axis actual
        # motor captures are required by the independent mechanical audit.
        h=arm_hatch_geom(p);xa=p.arm_motor_x+4.;ya=p.arm_axis_y-14.
        foot=box(xa-.001,xa+3.001,ya-.001,ya+4.001,p.arm_axis_z+21.15+.199,h['pad1']+.101)
        q=q.cut(_mx(foot,-1))
    return q.cut(main_drive_clearance(p,.8))
BUILDERS.update({'ElectronicsTrays':fixed_trays,'ArmLidR':lambda p:arm_lid(p,1),'ArmLidL':lambda p:arm_lid(p,-1)})


def layout_cnc_root(p):
    """Broad underside rib in the6.3mm central gap, rooted at positiveY rail.

    Top60.4mm stays below the actual PCB60.7mm. The rib is above the whole
    WS radius46.6mm and main-module entry plane56.81mm. PrintX-up with
    exposed support beneath the transverse rib, cleaned before assembly.
    """
    return box(-3.,3.,-34.8,24.2,58.5,60.4).fuse(box(-3.,3.,-34.8,-32.3,58.5,67.2))

# Stable main-drive attachment: the axial waist tongue remains sized for its
# real gear groove, while the outside ring, long load-bearing web and grip
# are3.4mm wide. The leaf's bend thickness stays1.4mm; only its width grows.
_layout_main_fork_thin=sf_main_fork

def sf_main_fork(p,release=0.):
    q=_layout_main_fork_thin(p,release);c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0));x=p.main_motor_front_x+9.3;cy,cz=c.y,c.z;xa,xb=x-1.,x+2.4
    rim=Part.makeCylinder(10.5,xb-xa,V(xa,cy,cz),V(1,0,0)).cut(Part.makeCylinder(8.4,xb-xa+.4,V(xa-.2,cy,cz),V(1,0,0)))
    rim=rim.cut(box(xa-.2,xb+.2,cy-14,cy,cz-8.4,cz+8.4))
    parts=[q,rim,box(xa,xb,cy+10.7,17.7,cz-3.8,cz+3.8),
      box(xa,xb,cy+10.7,cy+12.2,cz-10.4,cz+10.4),
      box(xa,xb,cy+3,-2,cz+9,cz+10.4),
      box(xa,xb,cy+3,15.9,cz-10.4,cz-8),
      box(xa,xb,-3.5,-1.5,cz+3.7,cz+10.4),
      box(xa,xb,15.7,17.7,cz-13.6,cz+13.6)]
    def dz(y):return-release*max(0.,(y+2)/14)**2
    ys=[-2+17*i/32 for i in range(33)]
    parts.append(prism([(y,cz+9+dz(y))for y in ys]+[(y,cz+10.4+dz(y))for y in reversed(ys)],'yz',xa,xb))
    parts.append(prism([(y,cz+z+dz(y))for y,z in[(10.2,10.3),(12.5,11.4),(13.,11.4),(13.,10.3)]],'yz',xa,xb))
    return sf_safe_union(parts)

def sf_main_fork_slots(p):
    c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0));x=p.main_motor_front_x+9.3
    return box(x-1.2,x+2.6,c.y+10.5,100.,c.z-14,c.z+14)

def sf_main_fork_receiver(p):
    c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0));x=p.main_motor_front_x+9.3;parts=[]
    for sg in(-1,1):
        za,zb=sorted((c.z+sg*3,c.z+sg*13.3))
        parts.extend([box(x-3.8,x-1.2,5,15.5,za,zb),box(x+2.6,x+5.2,5,15.5,za,zb)])
        if sg>0:
            back=box(x-3.8,x+5.2,5,15.5,c.z+10.7,c.z+13.3)
            back=back.cut(box(x-1.25,x+2.65,10,13.2,c.z+10.6,c.z+14.3))
        else:back=box(x-3.8,x+5.2,5,15.5,c.z-13.3,c.z-10.7)
        parts.append(back)
    return sf_safe_union(parts)

def layout_cnc_root(p):
    return box(-3.,3.,-34.8,24.2,57.4,60.4).fuse(box(-3.,3.,-34.8,-32.3,57.4,67.2))
BUILDERS.update({'MainPinionFork':sf_main_fork,'MainForkReceiver':sf_main_fork_receiver,'MainForkSlots':sf_main_fork_slots})

# Real connector leaves through the same open-Y mouth as the square stator.
# Its90degree clock is assigned to the whole stock assembly by the builder.
# No connector notch remains in the upper load wall.
def main_latch_cuts(p):
    mr,c,w,zi,zo,yo,yedge=main_geom(p);xc=p.main_latch_x;tw=p.latch_tongue_width;sl=p.latch_slit;x0,x1=xc-tw/2,xc+tw/2;y0,y1=yedge-1,yedge+p.latch_length;t=p.latch_tongue_thickness;parts=[]
    for sg in(1,-1):
        za,zb=sorted((sg*(zi-.1),sg*(zo+.1)))
        parts.extend([box(x0-sl,x0,y0,y1,za,zb),box(x1,x1+sl,y0,y1,za,zb)])
        ta,tb=sorted((sg*(zi+t),sg*(zo+.1)));parts.append(box(x0,x1,y0,y1,ta,tb))
    return fuse(parts)

_layout_original_moving_groove=sf_main_groove
class _FixedRetentionDatum:
    def __init__(self,p):self.p=p
    def __getattr__(self,name):return 30. if name=='main_motor_front_x'else getattr(self.p,name)
def sf_main_groove(p):return _layout_original_moving_groove(_FixedRetentionDatum(p))

def sf_main_fork(p,release=0.):
    q=_layout_main_fork_thin(_FixedRetentionDatum(p),release);c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0));x=39.3;cy,cz=c.y,c.z;xa,xb=x,x+3.4
    rim=Part.makeCylinder(10.5,xb-xa,V(xa,cy,cz),V(1,0,0)).cut(Part.makeCylinder(8.4,xb-xa+.4,V(xa-.2,cy,cz),V(1,0,0)));rim=rim.cut(box(xa-.2,xb+.2,cy-14,cy,cz-8.4,cz+8.4))
    parts=[q,rim,box(xa,xb,cy+10.7,17.7,cz-3.8,cz+3.8),box(xa,xb,cy+10.7,cy+12.2,cz-10.4,cz+10.4),box(xa,xb,cy+3,-2,cz+9,cz+10.4),box(xa,xb,cy+3,15.9,cz-10.4,cz-8),box(xa,xb,-3.5,-1.5,cz+3.7,cz+10.4),box(xa,xb,15.7,17.7,cz-13.6,cz+13.6)]
    def dz(y):return-release*max(0.,(y+2)/14)**2
    ys=[-2+17*i/32 for i in range(33)];parts.append(prism([(y,cz+9+dz(y))for y in ys]+[(y,cz+10.4+dz(y))for y in reversed(ys)],'yz',xa,xb));parts.append(prism([(y,cz+z+dz(y))for y,z in[(10.2,10.3),(12.5,11.4),(13.,11.4),(13.,10.3)]],'yz',xa,xb))
    return sf_safe_union(parts)

def sf_main_fork_slots(p):
    c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0));return box(39.1,42.9,c.y+10.5,100.,c.z-14,c.z+14)

def sf_main_fork_receiver(p):
    c=App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0));parts=[]
    for sg in(-1,1):
        za,zb=sorted((c.z+sg*3,c.z+sg*13.3));parts.extend([box(36.5,39.1,5,15.5,za,zb),box(42.9,45.5,5,15.5,za,zb)])
        if sg>0:back=box(36.5,45.5,5,15.5,c.z+10.7,c.z+13.3).cut(box(39.05,42.95,10,13.2,c.z+10.6,c.z+14.3))
        else:back=box(36.5,45.5,5,15.5,c.z-13.3,c.z-10.7)
        parts.append(back)
    return sf_safe_union(parts)

# Accessible lead entries with full11mm roof shoulders and a broad rigid
# front band. The short lead end faces+Z. A preconnected lead lays into the
# negativeY opening; no XT60 plug is threaded through a closed roof window.
def layout_battery_wire_tools(p):
    return box(p.battery_x-6,p.battery_x+6,-20,13,-9,6),box(-5.8,3.5,-20,-3,-6,18)
def layout_battery_rigid_roots(p):
    B=bay_geom(p);front=box(min(p.battery_x-B['xo'],-p.ws_stub_radius-2.),max(p.battery_x+B['xo'],p.ws_stub_radius+2.),13,18.5,-3,3)
    left=box(p.battery_x-B['xo'],p.battery_x-6,B['yo0'],13,B['z1'],B['z1']+3.)
    right=box(p.battery_x+6,p.battery_x+B['xo'],B['yo0'],13,B['z1'],B['z1']+3.)
    return sf_safe_union([front,left,right])
_layout_frame_before_open_leads=sf_final_frame

def sf_final_frame(p):
    q=_layout_frame_before_open_leads(p)
    for tool in layout_battery_wire_tools(p):q=q.cut(tool)
    q=q.fuse(layout_battery_rigid_roots(p))
    if not q.isValid()or len(q.Solids)!=1:raise RuntimeError('Open lead ports or rigid battery roots invalid/disconnected')
    return q
BUILDERS.update({'MainLatchCuts':lambda p:rx(main_latch_cuts(p),p.main_tilt),'MainBore':main_bore,'MainPinionFork':sf_main_fork,'MainForkReceiver':sf_main_fork_receiver,'MainForkSlots':sf_main_fork_slots,'FinalFrame':sf_final_frame})

# The main stadium fits completely between the real boss-entry column and
# pinion-entry column. Its smaller bottom flange still catches the cable,
# while retaining the complete broad core and both rounded upper lips.
def sf_winder_specs(p):
    return {'R':(52.,4.75,26.75,44.5),'L':(-52.,4.75,26.75,44.5),'Main':(53.5,-15.7,-3.7,38.)}
def simple_winder_parts(p):
    out=[]
    for name,(x,y0,y1,floor)in sf_winder_specs(p).items():
        base=math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+3)**2)-.5
        flange=p.main_winder_floor_radius if name=='Main' else 5.4
        q=sf_stadium(x,y0,y1,3.,base,floor+5.).fuse(sf_stadium(x,y0,y1,flange,floor-1.,floor))
        for y in(y0,y1):q=q.fuse(Part.makeCone(3.,4.8,1.8,V(x,y,floor+5.))).fuse(Part.makeCylinder(4.8,1.2,V(x,y,floor+6.8)))
        out.append(q)
    return out

def layout_battery_wire_tools(p):
    B=bay_geom(p)
    top=box(p.battery_x-6,p.battery_x+6,-20,13,-9,12)
    rear=box(p.battery_x-6,p.battery_x+6,-20,B['y0']+.1,B['zo0']-.5,12)
    return top.fuse(rear),box(-5.8,3.5,-20,-3,-6,18)

def layout_battery_rigid_roots(p):
    B=bay_geom(p);front=box(min(p.battery_x-B['xo'],-p.ws_stub_radius-2.),max(p.battery_x+B['xo'],p.ws_stub_radius+2.),13,18.5,-3,3)
    left=box(p.battery_x-B['xo'],p.battery_x-6,B['yo0'],13,B['z1'],B['z1']+3.)
    right=box(p.battery_x+6,p.battery_x+B['xo'],B['yo0'],13,B['z1'],B['z1']+3.)
    # Reinforce the outer rear rails to2mm. The original inner rail profile
    # beside the XT60 gate is retained, so its hanger/service windows survive.
    gate=sf_xt60_gate(p).BoundBox;pieces=[front,left,right]
    la,lb=p.battery_x-B['xo'],min(p.battery_x-6,gate.XMin-.5)
    ra,rb=max(p.battery_x+6,gate.XMax+.5),p.battery_x+B['xo']
    if lb>la:pieces.append(box(la,lb,B['y0']-2.,B['y0'],B['zo0'],B['z1']+3.))
    if rb>ra:pieces.append(box(ra,rb,B['y0']-2.,B['y0'],B['zo0'],B['z1']+3.))
    return sf_safe_union(pieces)
BUILDERS['CableRibs']=lambda p:sf_safe_union(simple_winder_parts(p))

# Native editable controls reflect the exact validated main-bobbin geometry.
DEFAULTS.update(main_winder_floor_radius=5.)
def sf_winder_specs(p):
    return {'R':(52.,4.75,26.75,44.5),'L':(-52.,4.75,26.75,44.5),'Main':(p.main_winder_x,p.main_winder_y0,p.main_winder_y1,38.)}

# Integral retention revision: the proven main D press-fit remains unchanged.
# No separate main thrust key, XT60 gate or WS motor keeper is assembled.
def integral_ws_roof_slots(p):
    g=ws_geom(p);zt=-g['d']+21.15;parts=[]
    for sg in(-1,1):
        xa,xb=sorted((sg*11.8,sg*20.2))
        parts.append(box(xa,xb,g['y0']-3.1,g['yf']-2.5,zt-.15,5.))
    return sf_safe_union(parts)


def integral_ws_top_latches(p,release=0.):
    """Two top-access roof tongues, rooted at the front and hooked at the rear.

    Raise the exposed rear pads3.2mm, then slide the motor axially from rear
    into its prelocated pinion. Root-fixed quadratic2mm-thick leaf displacement
    is material-conserving clearance geometry, not a fatigue/force prediction.
    With +Y-up printing, the rear tips sit on the bed. The original back
    face begins1.5mm higher and needs external supports, accessible through
    the open motor mouth before hardware. No floating tip is called self-supporting.
    """
    g=ws_geom(p);zt=-g['d']+21.15;yroot=g['yf']-2.;ya=g['y0']-1.5;yb=g['y0']-.3
    bottom,top=zt+.35,zt+2.35
    # All segments use the same z-only shear so leaf volume is conserved.
    outline=[(ya,zt-2.5),(yb,zt-2.5),(yb,bottom),(yroot,bottom),
        (yroot,top),(g['y0']+3.,top),(g['y0']+3.,zt+4.35),(ya,zt+4.35)]
    poly=[]
    for i,(y,z)in enumerate(outline):
        yy,zz=outline[(i+1)%len(outline)];count=max(1,int(abs(yy-y)/.4)+1)
        for j in range(count):
            t=j/count;v=y+(yy-y)*t;w=z+(zz-z)*t
            w+=release*max(0.,min(1.,((g['yf']-2.5)-v)/((g['yf']-2.5)-ya)))**2
            poly.append((v,w))
    return sf_safe_union([prism(poly,'yz',*sorted((sg*12.2,sg*19.8)))for sg in(-1,1)])


def integral_ws_saddle(p):
    """One broad lower bridge integrated into the cradle, not a loose keeper.

    It supports the stock motor from below. Top latches prevent rearward axial
    withdrawal. Back-face-down printing needs external support under this
    bridge, removed through the completely open motor mouth before loading.
    """
    g=ws_geom(p);z=-g['d']-21.15;ya,yb=g['y0']+22.5,g['y0']+30.5
    parts=[box(-g['ho'],g['ho'],ya,yb,z-3.35,z-.3)]
    for sg in(-1,1):
        xa,xb=sorted((sg*g['hi'],sg*g['ho']))
        parts.append(box(xa,xb,ya,yb,z-3.35,p.ws_side_bottom+.25))
    return sf_safe_union(parts)


def integral_ws_cradle(p,release=0.):
    """Flat faces here take support. A 45 degree tip would float on the X-up frame."""
    d=p._vs.Document
    base=d.CaseCut.Shape.copy().common(d.Travel0.Shape.copy()).common(d.Travel1.Shape.copy())
    out=sf_safe_union([base.cut(integral_ws_roof_slots(p)),integral_ws_saddle(p),integral_ws_top_latches(p,release)])
    # Fill the cup groove only where it tunnels into the neighbouring bridge.
    # That closes a 0.25 mm skin into at least 1.9 mm. The open groove stays.
    ro=p.arm_coin_diameter/2+p.arm_coin_fit+1.5;g=ws_geom(p)
    for x,z,y0,y1 in arm_coin_tubes(p):
        mouth=y0-.6
        ring=Part.makeCylinder(ro+.15,1.,V(x,mouth+6.,z),V(0,1,0)).cut(
            Part.makeCylinder(ro-.4,1.2,V(x,mouth+5.9,z),V(0,1,0)))
        xa,xb=sorted((math.copysign(g['hi'],x),math.copysign(g['ho'],x)))
        out=out.fuse(ring.common(box(xa,xb,mouth+5.9,mouth+7.1,z-4.,z+4.)))
    return out


def integral_xt60_slots(p):
    stock=xt60_model(p);bb=stock.BoundBox;xm=(bb.XMin+bb.XMax)/2;g=xt60_geom(p)
    parts=[]
    for sg in(-1,1):
        xa,xb=sorted((xm+sg*3.7,xm+sg*7.0))
        parts.append(box(xa,xb,-21.3,-10.2,g['zr']-26.5,g['zr']-3.8))
    return sf_safe_union(parts)


def integral_xt60_latches(p,release=0.):
    """Two vertical top-rooted fingers retain the plug shoulder and open track.

    Spread the exposed lower jaws1.8mm outward to remove the entire mated plug
    along-Y. Both roots stay fixed. The lead tail remains in an open central
    throat. X-up printing needs accessible outer support under crosswise roofs;
    no captive gate socket or small loose part is used.
    """
    stock=xt60_model(p);bb=stock.BoundBox;xm=(bb.XMin+bb.XMax)/2;g=xt60_geom(p)
    root=g['zr']-1.8;foot=g['zf']-8.1;shoulder=g['zf']-6.7;parts=[]
    for sg in(-1,1):
        def shift(z):
            flex_root=g['zr']-3.8
            return sg*release*max(0.,min(1.,(flex_root-z)/(flex_root-foot)))**2
        def poly(points,ya,yb):
            pts=[]
            for i,(u,z)in enumerate(points):
                uu,zz=points[(i+1)%len(points)];count=max(1,int(abs(zz-z)/.3)+1)
                for j in range(count):
                    t=j/count;v=u+(uu-u)*t;w=z+(zz-z)*t;pts.append((xm+sg*v+shift(w),w))
            return prism(pts,'xz',ya,yb)
        # Outer leaf and inward lip; both directions share a fixed upper root.
        parts.append(poly([(4.4,root),(5.8,root),(5.8,foot),(3.25,foot),
            (3.25,shoulder),(4.4,shoulder)],-20.3,-11.8))
        # This front barb blocks the track's otherwise open-Y exit.
        parts.append(poly([(3.25,foot),(5.8,foot),(5.8,shoulder+3.6),(3.25,shoulder+3.6)],-20.3,-19.15))
    return sf_safe_union(parts)


def integral_xt60_frame(p,base,release=0.):
    out=base.cut(integral_xt60_slots(p))
    g=ws_geom(p);zt=-g['d']+21.15
    for sg in(-1,1):
        xa,xb=sorted((sg*11.8,sg*20.2))
        out=out.cut(box(xa,xb,g['y0']-1.8,g['y0']-.1,zt-2.8,zt+4.8))
    return sf_safe_union([out,integral_xt60_latches(p,release)])


_integral_layout_frame=sf_final_frame
def integral_ws_rear_swept_relief(p):
    """Continuous radial clearance for rear top-hooks through all swing angles.

    Only the rear hook tips occupyY18..19.2 behind the main cradle clearance.
    Their radial bounds14.32..24.45mm remain invariant through rotation. This
    open front annular relief keeps0.82mm+radial margin and preserves the entire
    central27mm-diameter load root and lower battery bay. Relief begins
    atY17.2 to remove former0.35mm rear skins; the broad web remains4.2mm
    deep outside the preserved center. It opens to+Y for
    support removal with the WS module off, not into a trapped support cavity.
    """
    g=ws_geom(p);ya=g['y0']-2.3;length=2.2
    outer=Part.makeCylinder(25.5,length,V(0,ya,0),V(0,1,0))
    inner=Part.makeCylinder(13.5,length+.4,V(0,ya-.2,0),V(0,1,0))
    return outer.cut(inner)

def sf_final_frame(p):
    out=integral_xt60_frame(p,_integral_layout_frame(p)).cut(integral_ws_rear_swept_relief(p))
    if not out.isValid()or len(out.Solids)!=1:raise RuntimeError('Integral XT60 frame invalid/disconnected')
    return out


_integral_layout_swing_tools=sf_simple_swing_tools
def sf_simple_swing_tools(p):
    out=[(n,s)for n,s in _integral_layout_swing_tools(p)if n!='keeper'];g=ws_geom(p);s=integral_ws_saddle(p);bb=s.BoundBox
    out.append(('integral_saddle',box(bb.XMin-.8,bb.XMax+.8,bb.YMin-.7,bb.YMax+.7,bb.ZMin-.8,bb.ZMax+.8)))
    return out


BUILDERS.update({'FinalFrame':sf_final_frame,'IntegralCradle':integral_ws_cradle})

# Practical revision: stock pinion fits retain all four pinions. No thrust fork.
# The user has physically tested the stepper press fit. Bores, shafts, hubs,
# external waists and teeth deliberately remain exactly as published.
def arm_outer0(p):
    return _sf_arm_outer_promoted(p)


def practical_cap_leaves(p,sx,release=0.):
    """Two broad integral 2x7.6mm leaves with about20mm free axial span.

    The broad receiver moves inward on the same radial post, giving the real
    hook about19mm flex span and0.6mm positive engagement. Lift both large
    outside pads1.1mm radially, then withdraw the cap. Root-fixed quadratic
    shear conserves leaf material. Estimated outer-fiber strain is below1%;
    this is a clearance model, not a printed force/fatigue certification.
    Print face-down X-up. Transverse leaves need external supports removed
    through the completely open outside before hardware installation.
    """
    he=holder_end(p);root=he+1.5;tip=he-20.;parts=[]
    grid=sorted(set([tip,root,he-18.2,he-17.2,he-16.5,tip+3.2]+[tip+.2*i for i in range(int((root-tip)/.2)+1)]))
    def deform(points):
        out=[]
        for i,(x,y)in enumerate(points):
            xx,yy=points[(i+1)%len(points)]
            if abs(xx-x)<1e-12:values=[x]
            else:values=sorted(set([x]+[v for v in grid if min(x,xx)<v<max(x,xx)]),reverse=xx<x)
            for u in values:
                f=0. if abs(xx-x)<1e-12 else(u-x)/(xx-x);v=y+(yy-y)*f;t=max(0.,min(1.,(root-u)/(root-tip)))
                out.append((u,v+release*t*t))
        return out
    for angle in CAP_MOUNT_ANGLES:
        leaf=prism(deform([(tip,51.8),(root,51.8),(root,53.8),(tip,53.8)]),'xy',-3.8,3.8)
        hook=prism(deform([(he-18.2,52.0),(he-17.2,50.9),(he-16.5,50.9),(he-16.5,52.1)]),'xy',-3.8,3.8)
        grip=prism(deform([(tip,53.7),(tip+3.2,53.7),(tip+3.2,55.3),(tip,55.3)]),'xy',-3.8,3.8)
        parts.append(rx(sf_safe_union([leaf,hook,grip]),angle))
    return _mx(sf_safe_union(parts),sx)


def simple_cap_tabs(p,sx,release=0.):
    he=holder_end(p);roots=[]
    for angle in CAP_MOUNT_ANGLES:
        roots.append(rx(sf_safe_union([box(he+2.4,he+4.,30.,53.8,-3.8,3.8),
            box(he+.9,he+4.,51.8,53.8,-3.8,3.8)]),angle))
    fixed=_mx(sf_safe_union(roots),sx).common(Part.makeSphere(p.inner_ball_radius-p.rotation_gap))
    return sf_safe_union([fixed,practical_cap_leaves(p,sx,release)])


def simple_cap_mounts(p):
    """Broad existing radial posts with an inward extension for the long catch."""
    he=holder_end(p);parts=[]
    for angle in CAP_MOUNT_ANGLES:
        q=sf_safe_union([box(he-12.5,he-9.5,28.,50.1,-3.8,3.8),
            box(he-20.5,he+2.2,46.7,51.5,-3.8,3.8)])
        q=q.cut(box(he-18.6,he-16.3,50.2,55.5,-4.3,4.3))
        parts.append(rx(q,angle))
    right=sf_safe_union(parts);return sf_safe_union([right,_mx(right,-1)])


def simple_cap_window_tools(p):
    he=holder_end(p);parts=[rx(sf_safe_union([box(he-18.6,he-16.3,50.0,56.8,-4.3,4.3),box(he-20.4,he+.8,51.6,56.8,-4.3,4.3)]),a)for a in CAP_MOUNT_ANGLES]
    right=sf_safe_union(parts);return sf_safe_union([right,_mx(right,-1)])


_practical_original_sun=fixed_gear

def practical_sun_slots(p):
    """Open axial slots isolate two compact 2x5mm leaves outside the D socket."""
    g=ws_geom(p);parts=[]
    for sg in(-1,1):
        xa,xb=sorted((sg*3.9,sg*8.1))
        parts.append(box(xa,xb,g['gy0']+.8,g['gy1']+8.,-2.8,2.8))
        # Outer 2 mm lane continues through the back-face floor. The leaf
        # root beside it, the D-socket, the hook and the pad stay.
        xa,xb=sorted((sg*6.1,sg*8.1))
        parts.append(box(xa,xb,g['gy0']-.1,g['gy0']+.81,-2.8,2.8))
    return sf_safe_union(parts)


def practical_sun_leaves(p,release=0.):
    """Opposed axial fingers snap onto the existing stub neck and head.

    Roots are integral in the sun's rear 0.8mm band; 2mm radial thickness,
    5mm width and 11.5mm hook span replace the separate key and finger loop.
    Exposed broad outer pads spread 0.8mm each for axial removal. The D-key
    socket, complete outer teeth and the existing stub are preserved.
    The lip catches the 3.6mm neck behind the 4.8mm head. Root-fixed radial
    shear conserves material throughout release. Force/fatigue need a print
    trial. Back-face-down Y-up printing needs accessible external support
    under the inward lip, removed through the open slots before assembly.
    """
    g=ws_geom(p);root=g['gy0']+.8;tip=g['gy1']+6.3;parts=[]
    outline=[(4.1,root-.15),(6.1,root-.15),(6.1,g['gy1']+5.2),
        (7.6,g['gy1']+5.2),(7.6,g['gy1']+8.7),(4.1,g['gy1']+8.7),
        (4.1,tip),(1.95,tip),(1.95,g['gy1']+4.9),(4.1,g['gy1']+4.9)]
    lo=min(v for u,v in outline);hi=max(v for u,v in outline)
    grid=sorted(set([v for u,v in outline]+[root,tip]+[lo+.1*i for i in range(int((hi-lo)/.1)+1)]))
    for sg in(-1,1):
        pts=[]
        for i,(x,y)in enumerate(outline):
            xx,yy=outline[(i+1)%len(outline)]
            if abs(yy-y)<1e-12:values=[y]
            else:values=sorted(set([y]+[v for v in grid if min(y,yy)<v<max(y,yy)]),reverse=yy<y)
            for v in values:
                f=0. if abs(yy-y)<1e-12 else(v-y)/(yy-y);u=x+(xx-x)*f;t=max(0.,min(1.,(v-root)/(tip-root)))
                pts.append((sg*(u+release*t*t),v))
        parts.append(prism(pts,'xy',-2.5,2.5))
    return sf_safe_union(parts)


def fixed_gear(p,release=0.):
    return sf_safe_union([_practical_original_sun(p).cut(practical_sun_slots(p)),practical_sun_leaves(p,release)])

BUILDERS.update({'CapTabsR':lambda p:simple_cap_tabs(p,1),'CapTabsL':lambda p:simple_cap_tabs(p,-1),'ArmPlateR':fixed_gear})

# Restore the original familiar continuous oval spool, at the established
# validated working centres. Full flare and cap are never scalloped or clipped.
def simple_winder_parts(p):
    """Three smooth continuous stadium spools with broad integral oval caps.

    Original 3mm core, 7mm 45-degree flare and 1.5mm continuous top cap.
    Connected leads lay around the open outside below the cap before closing
    hardware. In the actual Frame X-up print the flare tips float: external
    supports are required and must be removed through the open outside first.
    """
    out=[]
    for name,(x,y0,y1,floor)in sf_winder_specs(p).items():
        base=math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+3)**2)-.5
        flange=p.main_winder_floor_radius if name=='Main' else 5.4
        q=winder(p,'y',V(x,(y0+y1)/2,0),y1-y0,base,floor+5.)
        q=q.fuse(sf_stadium(x,y0,y1,flange,floor-1.,floor))
        out.append(q)
    return out

BUILDERS['CableRibs']=lambda p:sf_safe_union(simple_winder_parts(p))

# Whole smooth spools move inward to clear the original reused right shell.
def sf_winder_specs(p):
    return {'R':(p.side_winder_x,7.75,7.75+p.side_winder_length,44.),'L':(-p.side_winder_x,7.75,7.75+p.side_winder_length,44.),'Main':(p.main_winder_x,p.main_winder_y0,p.main_winder_y1,38.)}
BUILDERS['CapMounts']=simple_cap_mounts

# Preserve the journal, complete D torque key and gear seat; only the narrow
# printed tail before the neck/head gains2mm for the long axial sun leaves.
_practical_previous_stub=stub
def stub(p):
    """Original journal/Dkey; 2mm longer4.8mm tail, same neck/head profiles.

    Frame X-up needs accessible external support under the crosswise neck
    and head, removed from the open front before installing the WS module.
    This is a printed stub tail; no stock motor shaft or pinion fit changes.
    """
    B=bay_geom(p);ys=gear_y0(p);end=ws_geom(p)['gy1']
    return sf_safe_union([d_section_cyl(p.ws_stub_radius,B['yo1']-1,ys),
        d_section_cyl(p.ws_key_radius,ys-.01,end-.2),
        Part.makeCylinder(2.4,4.5,V(0,end-.3,0),V(0,1,0)),
        Part.makeCylinder(1.8,2.4,V(0,end+4.1,0),V(0,1,0)),
        Part.makeCone(1.8,2.4,.6,V(0,end+6.5,0),V(0,1,0)),
        Part.makeCylinder(2.4,.8,V(0,end+7.1,0),V(0,1,0))])
BUILDERS['Stub']=stub
# The upper catch moves30degrees forward to clear the broad main spool
# and the actual main-gear/top-entry column. Lower catch stays at270degrees.
CAP_MOUNT_ANGLES=(60.,270.)


def practical_source_frame(p):
    """Equivalent original keep-outs applied separately, never as a mixed fuse.

    The original valid fused23-tool cutter returned an empty result for a
    valid820892mm3 base, although sequential application leaves297kmm3.
    Every original cutter is retained in its native input order. All cuts use
    a bounded1e-8mm OCC numerical tolerance, no refinement, no largest-solid
    filtering and no cached Shape replacement. The spherical trim is last.
    """
    import json
    o=p._vs.Document.getObject('GPracticalFrameSource');sh=o.BaseSolids.Shape.copy();rows=[]
    def row(name,tool=None):
        q={'stage':name,'valid':sh.isValid(),'solids':len(sh.Solids),'volume_mm3':sh.Volume}
        if tool is not None:q.update(tool_valid=tool.isValid(),tool_solids=len(tool.Solids),tool_volume_mm3=tool.Volume)
        rows.append(q)
        if not q['valid']or not q['solids']or not math.isfinite(q['volume_mm3'])or q['volume_mm3']<=0:raise RuntimeError('Invalid/empty practical sequential frame at '+name)
    row('base')
    for cutter in o.OriginalCutters:
        tool=cutter.Shape.copy();before=sh.Volume
        if not tool.isValid()or not math.isfinite(tool.Volume)or tool.Volume<-.000001:raise RuntimeError('Invalid original cutter '+cutter.Name)
        sh=sh.cut(tool,1e-8);row(cutter.Name,tool);rows[-1]['removed_mm3']=before-sh.Volume
        if sh.Volume>before+.05:raise RuntimeError('Non-subtractive original cutter '+cutter.Name)
    sh=sh.common(o.BallSpace.Shape.copy(),1e-8);row('original_spherical_trim')
    o.ConstructionAudit=json.dumps({'complete':True,'OCC_fuzzy_tolerance_mm':1e-8,'all_original_cutters_in_order':[q.Name for q in o.OriginalCutters],'rows':rows},sort_keys=True)
    return sh

BUILDERS['PracticalFrameSource']=practical_source_frame

_practical_frame_before_complete_spools=sf_final_frame

def sf_final_frame(p):
    """Retain complete working oval spools after conservative old loading cuts.

    All original SourceBase cutters remain applied. The former straight85mm
    side-loading keep-out cropped the new broad caps even where actual stock
    parts do not operate. Complete working spools are explicit final additions;
    actual original straight-loading paths and full continuous operating/wire sweeps
    are required before release. Only support stems below the flange may be
    relieved by the existing motor-motion keep-outs.
    """
    import json
    sh=_practical_frame_before_complete_spools(p);rows=[]
    for name,q in zip(('R','L','Main'),simple_winder_parts(p)):
        x,y0,y1,floor=sf_winder_specs(p)[name]
        work=practical_winder_working(p,name,q)
        retained=work.common(sh,1e-8).Volume;before=sh.Volume;sh=sh.fuse(work,1e-8)
        rows.append({'name':name,'full_working_mm3':work.Volume,'before_retained_mm3':retained,'added_mm3':sh.Volume-before})
    if not sh.isValid()or len(sh.Solids)!=1:raise RuntimeError('Complete spool additions invalid/disconnected')
    o=p._vs.Document.PendulumFrame
    if 'PracticalSpoolAudit'in o.PropertiesList:o.PracticalSpoolAudit=json.dumps(rows,sort_keys=True)
    return sh

BUILDERS['FinalFrame']=sf_final_frame

# Final bounded placement: the familiar main spool follows its original
# main-holder roof transform; side rounded front ends clear the actual lids.
def sf_winder_specs(p):
    main_floor=frame_refs(p)['main_top']+p.main_winder_height-5.
    return {'R':(p.side_winder_x,10.75,10.75+p.side_winder_length,44.),
        'L':(-p.side_winder_x,10.75,10.75+p.side_winder_length,44.),
        'Main':(p.main_winder_x,p.main_winder_y0,p.main_winder_y1,main_floor)}

def practical_winder_world(p,name,shape):
    return rx(shape,p.main_tilt)if name=='Main'else shape.copy()

def simple_winder_parts(p):
    """Complete original smooth r3/flare7/lip1.5 profiles, with5mm winding height.

    The main bobbin uses the original rigid main-roof transform. Side front
    ends move3mm forward while their rear ends stay fixed, preserving the
    coin/WS axial gap. Frame X-up printing needs exposed external supports;
    a tilted45degree flare is not called self-supporting in that orientation.
    """
    out=[]
    for name,(x,y0,y1,floor)in sf_winder_specs(p).items():
        base=frame_refs(p)['main_top']-1. if name=='Main'else math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+3)**2)-.5
        flange=p.main_winder_floor_radius if name=='Main'else 5.4
        q=winder(p,'y',V(x,(y0+y1)/2,0),y1-y0,base,floor+5.)
        q=q.fuse(sf_stadium(x,y0,y1,flange,floor-1.,floor))
        out.append(practical_winder_world(p,name,q))
    return out

def practical_winder_working(p,name,shape):
    x,y0,y1,floor=sf_winder_specs(p)[name]
    raw=rx(shape,-p.main_tilt)if name=='Main'else shape.copy()
    work=raw.common(box(x-11,x+11,y0-11,y1+11,floor-1.001,floor+14.))
    return practical_winder_world(p,name,work)

BUILDERS['CableRibs']=lambda p:sf_safe_union(simple_winder_parts(p))
