"""Parametric generator features for Ball_v3_1.FCStd (v3 with a fixed battery: only the weight-shift stepper and
its coin tube ride along the static rack beam, high on the +y side; battery, ballast and main motor sit lower;
side caps clip on; ESP mounted on the frame).

Every generated part reads its dimensions from the document's `Params` VarSet
on each recompute, so changing a parameter updates the geometry.
"""
import math
import FreeCAD as App
import Part

V = App.Vector
# used when the document's Params lack them
DEFAULTS = dict(switch_pin_pitch=6.5, switch_pin_spacing=4.5, switch_leg_clear=0.5, switch_joint_room=1.6,
                switch_rib=3.2, switch_bay=6.0)


class P:
    def __init__(self, vs):
        self.__dict__["_vs"] = vs

    def __getattr__(self, k):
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
    return shapes[0].fuse(shapes[1:]).removeSplitter()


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
    """Skirt on the cap's inner face that pushes over the holder end: tangential snap arms (rooted at their
    low-angle end, so they lie flat on the bed when the cap prints skirt down) whose hooks click into the
    holder's groove, and a key tab in the connector slit that stops it turning. Pry an arm's free end outwards
    to take the cap off."""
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
    key = box(he - 2.0, he + 0.01, -w, w, 21.15 + p.motor_clearance + 0.5, R)
    s = fuse(parts).cut(fuse(cuts)).fuse(key)
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def clip_groove(p, sx):
    """Groove around the holder end for the cap hooks (under the skirt only), and a 45 deg lead-in chamfer on the
    holder end's outer edge."""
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
    xc = p.main_motor_front_x - p.motor_length / 2; tw = p.latch_tongue_width; sl = p.latch_slit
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
    parts.append(box(xm - c, xm + 9.4 + c, -150, -mr + 8.1 + c, zi - 0.1, zo + 1))
    return fuse(parts)


def main_latch_hooks(p):
    mr, c, w, zi, zo, yo, yedge = main_geom(p)
    xc = p.main_motor_front_x - p.motor_length / 2; tw = p.latch_tongue_width
    x0, x1 = xc - tw / 2 + 0.5, xc + tw / 2 - 0.5
    h = p.latch_hook_depth
    yc = yo - c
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


def web_tray(p):
    """Web from the spine to the battery tray's inner face (in the tray frame, then turned with it)."""
    hl, hw, bot, top = tray_dims(p)
    xh = 0.66 * hl
    t = p.tray_web_thickness / 2
    return tframe(rounded_plate(-xh, xh, -t, t, top - 1.4, 0, 6.0, axis="y"), p)


# ---------------------------------------------------------------- frames of the v3.1 layout
def mframe(s, p):
    """Weight-shift motor frame -> world. Local y is tau (along the circle around the axle, towards the motor's
    back), local z is -rho (rho radial out from the axle along ws_angle, measured from +y towards +z)."""
    return rx(s, 90.0 + p.ws_angle)


def mbox(x0, x1, r0, r1, t0, t1):
    """Box in the motor frame from rho and tau ranges."""
    return box(x0, x1, t0, t1, -r1, -r0)


def mprism(pts_rt, x0, x1):
    """Prism along x of a (rho, tau) outline in the motor frame."""
    return prism([(t, -r) for r, t in pts_rt], "yz", x0, x1)


def mcyl_x(r, rho, tau, x0, x1):
    return Part.makeCylinder(r, x1 - x0, V(x0, tau, -rho), V(1, 0, 0))


def tframe(s, p):
    """Battery tray frame -> world: built hanging straight down (-z), then turned towards -y by battery_tilt."""
    return rx(s, -p.battery_tilt)


# ---------------------------------------------------------------- fixed battery tray (frame)
def ballast_dims(p):
    """Ballast coin compartment under the battery (tray frame): x0, x1, half width, z bottom, z top. Two coins per
    layer along x, they slide in from the open -x end and a low ridge keeps them in."""
    n = int(p.coin_layers)
    if n <= 0:
        return None
    bl, f = p.battery_length / 2, p.battery_fit
    zt = p.case_center_z - p.battery_height / 2 - f - p.coin_shelf
    zb = zt - n * p.coin_thickness - p.coin_fit
    x0 = -bl - f
    return x0, x0 + 2 * (p.coin_diameter + p.coin_fit) + 0.5, p.coin_diameter / 2 + p.coin_fit, zb, zt


def tray_dims(p):
    """Tray box in the tray frame: half length, half width, z bottom, z top."""
    bl, bw, bh, f, w = p.battery_length / 2, p.battery_width / 2, p.battery_height / 2, p.battery_fit, p.case_wall
    zc = p.case_center_z
    top = zc + bh + f + w
    hw = bw + f
    bot = zc - bh - f
    c = ballast_dims(p)
    if c:
        hw = max(hw, c[2])
        bot = c[3]
    return bl + f + w, hw + w, bot - w, top


def tray_block(p):
    hl, hw, bot, top = tray_dims(p)
    return tframe(box(-hl, hl, -hw, hw, bot, top), p)


def tray_cavity(p):
    """Battery pocket open at -x (the battery slides in from the left with the left shell half off); at +x a window
    with a case_wall wide rim stops it. A flexible tongue in the roof (the face towards the axle) with a snap bump
    at the -x end holds it: push the tongue towards the axle to pull the battery out. Below the battery, behind a
    shelf, the ballast coin compartment, also open at -x with a low ridge on its floor; a hole in the +x end pushes
    the coins out."""
    hl, hw, bot, top = tray_dims(p)
    bl, bw, bh, f = p.battery_length / 2, p.battery_width / 2, p.battery_height / 2, p.battery_fit
    rim = p.case_wall
    zb = p.case_center_z
    cav = box(-60, bl + f, -bw - f, bw + f, zb - bh - f, zb + bh + f).fuse(
        box(bl + f - 0.1, hl + 1, -bw - f + rim, bw + f - rim, zb - bh - f + rim, zb + bh + f - rim))
    c = ballast_dims(p)
    if c:
        x0, x1, cw, z0, z1 = c
        rg = 0.5
        coins = box(-60, x1, -cw, cw, z0, z1).cut(
            prism([(x0 - rg, z0 - 0.01), (x0 + rg, z0 - 0.01), (x0, z0 + rg)], "xz", -cw - 1, cw + 1))
        push = Part.makeCylinder(3.0, hl + 1 - (x1 - 0.1), V(x1 - 0.1, 0, (z0 + z1) / 2), V(1, 0, 0))
        cav = cav.fuse([coins, push])
    roof0 = zb + bh + f - 0.1; roof1 = top + 0.1
    tw = p.battery_tongue_width / 2; tl = p.battery_tongue_length; sl = 0.8
    x1 = -bl - f + tl
    slits = [box(-60, x1, tw, tw + sl, roof0, roof1), box(-60, x1, -tw - sl, -tw, roof0, roof1)]
    return tframe(fuse([cav] + slits), p)


def tray_snap(p):
    hl = tray_dims(p)[0]
    bl, bh, f = p.battery_length / 2, p.battery_height / 2, p.battery_fit
    tw = p.battery_tongue_width / 2
    zr = p.case_center_z + bh + f
    xf = -bl - f
    return tframe(prism([(xf, zr + 0.1), (-hl, zr + 0.1), (xf, zr - p.battery_snap)], "xz", -tw + 0.2, tw - 0.2), p)


def tray_solid(p):
    """Tray block with its snap bump (the frame cutters take the cavity out afterwards, the bump is added back by
    TraySnap) and the web to the spine."""
    return fuse([tray_block(p), web_tray(p)])


def battery_model(p):
    bl, bw, bh = p.battery_length / 2, p.battery_width / 2, p.battery_height / 2
    zc = p.case_center_z
    return tframe(box(-bl, bl, -bw, bw, zc - bh, zc + bh), p)


def ballast_model(p):
    """5 CHF coins in the tray's ballast compartment (2 per layer along x)."""
    c = ballast_dims(p)
    if not c:
        return Part.makeSphere(0.01)
    x0, x1, cw, z0, z1 = c
    d, t = p.coin_diameter, p.coin_thickness
    parts = []
    for k in range(int(p.coin_layers)):
        for i in range(2):
            xc = x1 - p.coin_fit / 2 - d / 2 - i * (d + p.coin_fit / 2)
            parts.append(Part.makeCylinder(d / 2, t, V(xc, 0, z0 + k * t)))
    return tframe(fuse(parts), p)


# ---------------------------------------------------------------- weight-shift carriage (rides on the rack beam)
def carriage_geom(p):
    """Motor frame stations: axis rho, face/back tau, plate bottom tau, half length, rack pitch rho, beam rho/tau,
    shoe and arm tau, the C back rho, V-guide centre rho."""
    c, w = p.motor_clearance, p.carriage_wall
    ra = -p.ws_axis_z
    tf = p.ws_motor_face_y
    m = p.ws_module
    rp = ra - m * p.ws_gear_teeth / 2
    g = p.guide_gap
    G = dict(ra=ra, tf=tf, tp=tf - p.motor_plate_thickness, tb=tf + p.motor_length, xi=21.15 + c, hx=21.15 + c + w,
             r0=ra - 21.15, r1=ra + 21.15, rp=rp, rr=rp - 1.25 * m, rb0=p.rack_r0, bt0=p.rack_t0, bt1=p.rack_t1,
             ts=p.rack_t1 + g, ta1=p.rack_t0 - g, ta0=p.arm_t0, rs1=rp + 0.5,
             rk0=ra + m * (p.ws_gear_teeth / 2 + 1) + 1.0)
    G["rk1"] = G["rk0"] + p.carriage_wall + 0.6
    G["rv"] = (G["rb0"] + G["rr"]) / 2
    return G


def v_ridge(p, G, t_face, sg, x0, x1, grow=0.0):
    """45 deg V ridge on a face at t_face pointing to sg*tau (sg=-1: down from the shoe, +1: up from the arm); with
    grow > 0 the matching groove cut into the beam (it points into the beam from the beam face at t_face)."""
    h = p.guide_v + grow
    rv = G["rv"]
    return mprism([(rv - h, t_face - sg * 0.01), (rv + h, t_face - sg * 0.01), (rv, t_face + sg * h)], x0, x1)


def coin_tube_geom(p):
    """Coin tube (motor frame): centre rho/tau, inner/outer radius, inner x half length (around the carriage centre)."""
    n = int(p.carriage_coins)
    ri = p.coin_diameter / 2 + p.coin_fit
    return p.coin_rho, p.coin_tau, ri, ri + p.coin_tube_wall, (n * p.coin_thickness + p.coin_fit) / 2


def carriage_outer(p):
    """Carriage around the weight-shift motor, sliding along the fixed rack beam:
    - face plate under the motor (boss hole locates it) and two side walls along its flat x faces, with snap
      tongues hooking over the motor's back face (the motor drops in face first along -tau);
    - shoe under the plate riding on the beam top and a bottom arm under the beam, both with 45 deg V ridges in the
      beam's V grooves; a C back outside the gear joins the arm to the plate and the arm carries the shaft tip;
    - coin tube hanging from the bottom arm (coins standing on edge, stacked along x)."""
    G = carriage_geom(p); s = p.shift
    hx = G["hx"]
    x0, x1 = s - hx, s + hx
    xc0, xc1 = s - 12.0, s + 12.0
    parts = [mbox(x0, x1, G["r0"], G["r1"], G["tp"], G["tf"]),
             mbox(s + G["xi"], x1, G["r0"], G["r1"], G["tf"] - 0.01, G["tb"]),
             mbox(x0, s - G["xi"], G["r0"], G["r1"], G["tf"] - 0.01, G["tb"]),
             mbox(x0, x1, G["rb0"], G["rs1"], G["ts"], G["tp"] + 0.01),
             mbox(x0, x1, G["rb0"], G["rr"] + 2.25, G["ta0"], G["ta1"]),
             mbox(xc0, xc1, G["rr"] + 2.0, G["rk1"], G["ta0"], G["ta1"]),
             mbox(xc0, xc1, G["rk0"], G["rk1"], G["ta0"] + 0.01, G["tp"] + 0.01),
             v_ridge(p, G, G["ts"], -1, x0, x1),
             v_ridge(p, G, G["ta1"], 1, x0, x1)]
    rc, tc, ri, ro, hl = coin_tube_geom(p)
    xt0, xt1 = s - hl - p.coin_gate_lip_x, s + hl + p.coin_tube_wall
    parts.append(mcyl_x(ro, rc, tc, xt0, xt1))
    # web between the bottom arm and the tube
    pts = [(G["rb0"], G["ta1"]), (G["rb0"] + 8.0, G["ta1"]), (G["rb0"] + 8.0, G["ta0"])]
    pts += [(rc + ro * math.cos(a), tc + ro * math.sin(a)) for a in [math.radians(k * 15) for k in range(24)]]
    parts.append(mprism(hull_2d(pts), xt0, xt1))
    return mframe(fuse(parts), p)


def carriage_cavity(p):
    """Boss hole, shaft clearance in the bottom arm, motor space, connector window in the -x wall, snap tongue slits,
    coin bore with its gate tongue, and the relief that clears the shell's internal gear at the +x hard stop."""
    G = carriage_geom(p); s = p.shift; c = p.motor_clearance
    ra = G["ra"]
    cuts = [Part.makeCylinder(11 + c + 0.2, G["tf"] + 0.5 - (G["tp"] - 0.5), V(s, G["tp"] - 0.5, -ra), V(0, 1, 0)),
            Part.makeCylinder(2.5 + 0.5, G["ta1"] + 1 - (G["ta0"] - 1), V(s, G["ta0"] - 1, -ra), V(0, 1, 0)),
            mbox(s - G["xi"], s + G["xi"], G["r0"] - 1, G["r1"] + 1, G["tf"], G["tb"] + 20),
            mbox(s - G["hx"] - 1, s - G["xi"] + 0.01, ra - 8.1 - c - 0.2, ra + 8.1 + c + 0.2, G["tb"] - 9.4 - c - 0.5, G["tb"] + 20)]
    # snap tongues in both side walls, beside the connector window (outer part of the motor)
    tw0, tw1 = ra + 10.5, ra + 18.5
    tl, sl = p.carriage_tongue_length, p.latch_slit
    for x0, x1 in ((s + G["xi"] - 0.01, s + G["hx"] + 1), (s - G["hx"] - 1, s - G["xi"] + 0.01)):
        cuts += [mbox(x0, x1, tw0 - sl, tw0, G["tb"] - tl, G["tb"] + 20), mbox(x0, x1, tw1, tw1 + sl, G["tb"] - tl, G["tb"] + 20)]
    rc, tc, ri, ro, hl = coin_tube_geom(p)
    xt0 = s - hl - p.coin_gate_lip_x
    cuts.append(mcyl_x(ri, rc, tc, xt0 - 5, s + hl))
    # gate tongue on the tube's outer side at the open -x end
    phi = math.atan2(tc, rc)
    ga = math.radians(p.coin_gate_angle / 2)
    gl = p.coin_gate_length
    for a in (phi - ga, phi + ga):
        q0 = (rc + (ri - 0.5) * math.cos(a), tc + (ri - 0.5) * math.sin(a))
        q1 = (rc + (ro + 0.5) * math.cos(a), tc + (ro + 0.5) * math.sin(a))
        n = (-math.sin(a) * 0.5, math.cos(a) * 0.5)
        cuts.append(mprism([(q0[0] - n[0], q0[1] - n[1]), (q1[0] - n[0], q1[1] - n[1]), (q1[0] + n[0], q1[1] + n[1]),
                            (q0[0] + n[0], q0[1] + n[1])], xt0 - 5, xt0 + gl))
    rcg = p.ring_pitch_radius - p.module_size - p.rotation_gap
    xr = p.ring_x - p.rotation_gap - (p.shift_max + p.endstop_overtravel) + s
    relief = box(xr, xr + 100, -150, 150, -150, 150).cut(Part.makeCylinder(rcg, 102, V(xr - 1, 0, 0), V(1, 0, 0)))
    return fuse([mframe(fuse(cuts), p), relief])


def carriage_snaps(p):
    """Hooks on the side wall tongues over the motor's back face (lead-in on top), and the coin gate's lip."""
    G = carriage_geom(p); s = p.shift
    ra, tb, h = G["ra"], G["tb"], p.latch_hook_depth
    tw0, tw1 = ra + 10.5 + 0.2, ra + 18.5 - 0.2
    parts = []
    for sx in (1, -1):
        xw = s + sx * G["xi"]
        sec = [(xw + sx * 0.01, tb + 0.05), (xw - sx * h, tb + 0.05), (xw + sx * 0.01, tb + 0.05 + 2 * h)]
        parts.append(prism(sec, "xy", -tw1, -tw0))
        parts.append(mbox(min(xw, xw + sx * (G["hx"] - G["xi"])), max(xw, xw + sx * (G["hx"] - G["xi"])), tw0, tw1,
                          tb - 0.01, tb + 0.05 + 2 * h))
    rc, tc, ri, ro, hl = coin_tube_geom(p)
    phi = math.atan2(tc, rc)
    ga = math.radians(p.coin_gate_angle / 2 - 3)
    lip = []
    for k in range(7):
        a = phi - ga + 2 * ga * k / 6
        lip.append((rc + (ri - p.coin_gate_lip) * math.cos(a), tc + (ri - p.coin_gate_lip) * math.sin(a)))
    for k in range(7):
        a = phi + ga - 2 * ga * k / 6
        lip.append((rc + (ri + 0.3) * math.cos(a), tc + (ri + 0.3) * math.sin(a)))
    x0 = s - hl - p.coin_gate_lip_x
    gate = mprism(lip, x0, x0 + p.coin_gate_lip_x - 0.2)
    return mframe(fuse(parts + [gate]), p)


def coins_model(p):
    """5 CHF coins standing on edge in the carriage's tube."""
    rc, tc, ri, ro, hl = coin_tube_geom(p)
    d, t, s = p.coin_diameter, p.coin_thickness, p.shift
    n = int(p.carriage_coins)
    if n <= 0:
        return Part.makeSphere(0.01)
    parts = [mcyl_x(d / 2, rc, tc, s + hl - (k + 1) * t, s + hl - k * t) for k in range(n)]
    return mframe(fuse(parts), p)


# ---------------------------------------------------------------- fixed rack beam (frame)
def beam_end(p):
    """x of the beam's +x end face (under the switch holder's end wall)."""
    xs = endstop_geom(p)[0]
    return xs + holder_len(p) - p.endstop_wall - p.holder_fit


def rack_beam(p):
    """Static rack beam along x radially inside the gear, teeth facing out, carried by a radial fin from the spine
    and the side holders. 45 deg V grooves in its top and bottom faces guide the carriage and the switch holders;
    notches in the bottom face near the ends take the holders' snap bumps."""
    G = carriage_geom(p)
    m = p.ws_module; n = int(p.ws_rack_teeth); al = math.radians(20)
    pitch = math.pi * m
    rp, rr = G["rp"], G["rr"]
    add, ded = m, 1.25 * m
    bl = p.gear_backlash / (2 * math.cos(al))
    tp = pitch / 2 - bl
    L = n * pitch / 2
    xe = beam_end(p)
    beam = mbox(-xe, xe, G["rb0"], rr, G["bt0"], G["bt1"])
    ta = math.tan(al)
    pts = [(-L, -(rr - 0.1))]
    for i in range(n):
        xc = -L + (i + 0.5) * pitch
        pts += [(xc - tp / 2 - ded * ta, -(rp - ded)), (xc - tp / 2 + add * ta, -(rp + add)),
                (xc + tp / 2 - add * ta, -(rp + add)), (xc + tp / 2 + ded * ta, -(rp - ded))]
    pts += [(L, -(rr - 0.1))]
    teeth = prism(pts, "xz", G["bt0"], G["bt1"])
    tm = (G["bt0"] + G["bt1"]) / 2
    d = math.hypot(G["rb0"] + 0.5, tm)
    a = math.atan2(tm, G["rb0"] + 0.5)
    w = p.rack_fin_thickness / 2
    u, nrm = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    fin = mprism([(4 * u[0] - w * nrm[0], 4 * u[1] - w * nrm[1]), (d * u[0] - w * nrm[0], d * u[1] - w * nrm[1]),
                  (d * u[0] + w * nrm[0], d * u[1] + w * nrm[1]), (4 * u[0] + w * nrm[0], 4 * u[1] + w * nrm[1])], -xe, xe)
    grooves = [v_ridge(p, G, G["bt1"], -1, -xe - 1, xe + 1, grow=p.guide_gap),
               v_ridge(p, G, G["bt0"], 1, -xe - 1, xe + 1, grow=p.guide_gap)]
    notches = [_mx(holder_notch(p), sx) for sx in (1, -1)]
    if switch_joint_drop(p) > 0:
        notches += [_mx(bay_dip(p), sx) for sx in (1, -1)]
    return mframe(fuse([beam, teeth, fin]).cut(fuse(grooves + notches)), p)


# ---------------------------------------------------------------- end-stop switches on the beam ends
def switch_bay_half(p):
    """Half width of the wire bay behind the switch across its leg rows: the legs plus room for a solder joint with
    heat-shrink on each."""
    return p.switch_pin_pitch / 2 + p.switch_joint_room


def switch_joint_drop(p):
    """How far the bay floor goes below the switch body for the joints on the lower legs."""
    return max(0.0, p.switch_pin_spacing / 2 + p.switch_joint_room - p.switch_size / 2)


def endstop_geom(p):
    """+x side (B mirrored), motor frame: hard-stop face x (the holder's -x face, the carriage's end face reaches it
    at +shift_max + overtravel), plunger tip x, switch front x, plunger axis rho and tau. The switch sits on the
    beam top, its plunger meets the carriage's shoe/plate end face; it sits far enough in that the wire bay's outer
    side stops 0.3 mm into the holder's outer wall."""
    G = carriage_geom(p)
    xs = G["hx"] + p.shift_max + p.endstop_overtravel
    x_pt = G["hx"] + p.shift_max - p.endstop_approach
    xf = x_pt + p.switch_plunger_height
    rc = min((G["rb0"] + G["rs1"]) / 2, G["rr"] + p.guide_gap + 0.3 - switch_bay_half(p))
    return xs, x_pt, xf, rc, G["bt1"] + p.switch_size / 2


def holder_len(p):
    xs, x_pt, xf = endstop_geom(p)[:3]
    return (xf - xs) + p.switch_body_height + p.switch_bay + p.endstop_wall


def switch_model(p, sx):
    """6x6 tact switch: body, round plunger along -x, 4 legs pointing +x. The legs stand just outside the +-rho
    faces (switch_pin_pitch apart, switch_pin_spacing apart along tau), so the switch is wider across them."""
    xs, x_pt, xf, rc, tc = endstop_geom(p)
    a, h = p.switch_size / 2, p.switch_body_height
    pt, pw = p.switch_pin_thickness, p.switch_pin_width
    parts = [mbox(xf, xf + h, rc - a, rc + a, tc - a, tc + a), mcyl_x(p.switch_plunger_diameter / 2, rc, tc, x_pt, xf + 0.01)]
    for rl in (rc - p.switch_pin_pitch / 2, rc + p.switch_pin_pitch / 2):
        for tl in (tc - p.switch_pin_spacing / 2, tc + p.switch_pin_spacing / 2):
            parts.append(mbox(xf + h / 2, xf + h + p.switch_pin_length, rl - pt / 2, rl + pt / 2, tl - pw / 2, tl + pw / 2))
    return mframe(_mx(fuse(parts), sx), p)


def bay_dip(p):
    """Dip in the beam top under the +x holder's wire bay (the carriage never gets there) for the solder joints on
    the lower switch legs."""
    G = carriage_geom(p)
    xs, x_pt, xf, rc, tc = endstop_geom(p)
    wb = switch_bay_half(p)
    return mbox(xf + p.switch_body_height + 0.5, beam_end(p) + 1, rc - wb, rc + wb, G["bt1"] - switch_joint_drop(p),
                G["bt1"] + 1)


def holder_notch(p):
    """Notch across the beam bottom near the +x end for the holder's snap bump."""
    G = carriage_geom(p)
    xb = endstop_geom(p)[0] + 3.0
    return Part.makeCylinder(p.holder_bump + p.holder_fit, G["rr"] - G["rb0"] + 4, V(xb, G["bt0"], -(G["rb0"] - 2)),
                             V(0, 0, -1))


def switch_holder(p, sx):
    """Clip-on switch holder for one beam end, slid onto the beam end after the carriage is on: a C around the beam
    (top block over the switch, outer wall, bottom lip with the V ridge and a snap bump that clicks into the beam
    bottom's notch; pull the lip down to slide it off) and an end wall. The switch sits in a pocket open towards
    the beam top (put it in before sliding the holder on), plunger through the -x face, legs towards +-rho (it only
    fits that way). Behind it a wire bay open at the roof takes the legs and their solder joints: one side bay per
    leg row, split by a rib that backs the switch body; the beam top dips under it for the lower legs' joints. Its
    -x face is the carriage's hard stop. Print standing on the end wall; B is the mirror image."""
    G = carriage_geom(p)
    xs, x_pt, xf, rc, tc = endstop_geom(p)
    a, h, sf, e, w = p.switch_size / 2, p.switch_body_height, p.switch_fit, p.endstop_wall, p.endstop_wall
    g = p.guide_gap
    x1 = xs + holder_len(p)
    wb = switch_bay_half(p)
    rl = p.switch_pin_pitch / 2 + p.switch_pin_thickness / 2 + p.switch_leg_clear
    rib = p.switch_rib / 2
    ro0, ro1 = G["rr"] + g, G["rr"] + g + w
    tbot = G["ta1"] - w
    ttop = tc + a + sf + w
    body = fuse([mbox(xs, x1, rc - max(a + sf, wb) - w, max(ro1, rc + wb + w), G["bt1"] + g, ttop),
                 mbox(xs, x1, ro0, ro1, tbot, G["bt1"] + g + 0.01),
                 mbox(xs, x1, G["rb0"], ro1, tbot, G["ta1"]),
                 mbox(x1 - e, x1, G["rb0"], ro1, tbot, ttop),
                 v_ridge(p, G, G["ta1"], 1, xs, x1 - e)])
    cuts = [mbox(xf - sf, xf + h + sf, rc - a - sf, rc + a + sf, G["bt1"] - 1, tc + a + sf),
            mcyl_x(p.switch_plunger_diameter / 2 + 0.3, rc, tc, xs - 1, xf + 0.01),
            mbox(xf + h / 2, xf + h + 0.01, rc - rl, rc + rl, G["bt1"] - 1, tc + a + sf)]
    for s in (-1, 1):
        r0_, r1_ = sorted((rc + s * rib, rc + s * wb))
        cuts.append(mbox(xf + h - 0.01, x1 - e, r0_, r1_, G["bt1"] - switch_joint_drop(p) - 0.01, ttop + 1))
    bump = Part.makeCylinder(p.holder_bump, G["rr"] - G["rb0"], V(xs + 3.0, G["ta1"], -G["rb0"]), V(0, 0, -1))
    # the bottom lip flexes: slit it off the end wall
    cuts.append(mbox(x1 - e - p.latch_slit, x1 + 1, G["rb0"] - 1, ro0, tbot - 1, G["ta1"] + 0.01))
    s = body.cut(fuse(cuts)).fuse(bump)
    return mframe(_mx(s, sx), p)


def _mx(s, sx):
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def holder_free(p):
    """Room the carriage sweeps (the frame keeps out of it), for checks."""
    G = carriage_geom(p)
    return mframe(mbox(-G["hx"] - p.shift_max, G["hx"] + p.shift_max, G["rb0"], G["r1"], G["ta0"], G["tb"]), p)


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
    return d_bore(p, V(p.main_motor_front_x + 2, -p.main_motor_radius, 0), (1, 0, 0), 21.5, p.main_motor_front_x)


def ws_bore(p):
    return d_bore(p, V(p.shift, p.ws_gear_y - 1, p.ws_axis_z), (0, 1, 0), p.ws_gear_width + p.ws_hub_length + 2,
                  p.ws_motor_face_y)


def ws_hub(p):
    """Hub on the motor side of the teeth, so the gear's flat toothed face prints on the bed."""
    return Part.makeCylinder(p.ws_hub_radius, p.ws_hub_length + 0.2, V(p.shift, p.ws_gear_y + p.ws_gear_width - 0.2, p.ws_axis_z), V(0, 1, 0))


def pinion_pass(p):
    r = p.module_size * (p.pinion_teeth / 2 + 1) + p.rotation_gap
    x0, x1 = p.ring_x - p.rotation_gap, p.ring_x + p.ring_width + p.rotation_gap
    return Part.makeCylinder(r, x1 - x0, V(x0, -p.main_motor_radius, 0), V(1, 0, 0))


# ---------------------------------------------------------------- side motor shaft extension
def xcyl(r, x0, x1):
    return Part.makeCylinder(r, x1 - x0, V(x0, 0, 0), V(1, 0, 0))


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



def side_ext(p, sx):
    """Tube over the motor shaft through the cap, flange trapped in the cap; its end face is the shoulder for the
    pole bearing's inner race, which sits on a journal over the motor shaft. Outside the shell a keyed tapered hex
    spigot for the arm (small enough to pass the bearing bore), with a bore and an undercut groove the arm's snap
    pin clicks into."""
    face, x0, xf, x_st = ext_x(p)
    xs, x_sh = arm_x(p)[:2]
    xj = bearing_x(p)[0]
    rj = p.bearing_bore / 2 - p.bearing_shaft_fit
    body = fuse([xcyl(p.ext_od / 2, x0, xj), xcyl(rj, xj - 0.01, x_sh), xcyl(p.ext_flange_radius, x0, xf),
                 taper_hex(p, x_sh - 0.01, x_st)])
    xb = p.side_stepper_position + p.motor_length + 23.5 + 0.5
    bore = d_bore(p, V(x0 - 1, 0, 0), (1, 0, 0), xb - (x0 - 1), face)
    rs = 2.5 + p.shaft_bore_fit
    bore = bore.fuse(Part.makeCone(rs, 0.2, rs - 0.2, V(xb, 0, 0), V(1, 0, 0)))
    rp, h, rb, x_t, x_g0, x_g1, rg = pin_geom(p)
    d = rg - rb
    pin_bore = revolve_xr([(x_t - 0.6, 0), (x_t - 0.6, rb), (x_g0, rb), (x_g0 + d, rg), (x_g1 - d, rg), (x_g1, rb),
                           (x_st - 0.6, rb), (x_st + 0.01, rb + 0.6), (x_st + 1, rb + 0.6), (x_st + 1, 0)])
    s = body.cut(fuse([bore, pin_bore]))
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def arm(p, sx):
    """Push-on arm: hub with the matching keyed taper pocket (zero play, one orientation) and a split snap pin
    that clicks into the spigot groove and pulls the hub onto the taper. Prints outer face down, no support."""
    xs, x_sh, x_st, x_fl, x_o = arm_x(p)
    rh = p.arm_hub_od / 2; rt = p.arm_width / 2; L = p.arm_length - rt
    xp = x_o - p.arm_thickness
    D = L; sphi = (rh - rt) / D; cphi = math.sqrt(1 - sphi * sphi)
    tang = [(side * rh * cphi, -rh * sphi) for side in (1, -1)]
    tang = [tang[0], (rt * cphi, -L - rt * sphi), (-rt * cphi, -L - rt * sphi), tang[1]]
    plate = fuse([prism(tang, "yz", xp, x_o), Part.makeCylinder(rt, x_o - xp, V(xp, 0, -L), V(1, 0, 0))])
    rib_w = 1.5
    rib = prism([(xp + 0.01, -rh + 1), (xs + 0.5, -rh + 1), (xp + 0.01, -L + 1)], "xz", -rib_w, rib_w)
    hub = Part.makeCylinder(rh, x_o - xs, V(xs, 0, 0), V(1, 0, 0))
    s = fuse([hub, plate, rib]).cut(taper_hex(p, xs - 1, x_fl))
    rp, h, rb, x_t, x_g0, x_g1, rg = pin_geom(p)
    pin = revolve_xr([(x_t, 0), (x_t, rp - 0.3), (x_t + 0.3 + h, rp + h), (x_t + 0.7 + h, rp + h), (x_t + 0.7 + 2 * h, rp),
                      (x_fl - 0.8, rp), (x_fl + 0.01, rp + 0.8), (x_fl + 0.01, 0)])
    slit = box(x_t - 1, x_st, -p.arm_pin_slit / 2, p.arm_pin_slit / 2, -rp - h - 1, rp + h + 1)
    s = s.fuse(pin.cut(slit))
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def ext_pocket(p, sx):
    face, x0, xf, xe = ext_x(p)
    s = xcyl(p.ext_flange_radius + p.ext_fit, face + 2.2, xf + p.ext_fit)
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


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


SNAP_RAMP = 4.0  # lead-in length of the slide-in boards' snap noses (along the slide direction)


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
        ramp = min(SNAP_RAMP, u0 - bf - ua)
        s = s.fuse(prism([(u0 - bf - ramp, a_back + sg * 0.2), (u0 - bf, e - sg * p.board_snap_height), (u0 - bf, a_back + sg * 0.2)],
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
    hl, hw, bot, top = tray_dims(p)
    a = math.radians(-p.battery_tilt)
    yl, zl = -hw + 0.6, top - 0.6
    return dict(main_back=p.main_motor_front_x - p.motor_length - c - p.motor_back_wall, main_top=21.15 + c + w,
                cyl_end=p.side_stepper_position - c - p.motor_back_wall, R=p.side_holder_radius,
                tray_y=yl * math.cos(a) - zl * math.sin(a), tray_z=yl * math.sin(a) + zl * math.cos(a))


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
    # entry end only as long as the snap nose's lead-in: the left flank winder's cable coil sits just beyond it
    ua, ub = u0 - bf - SNAP_RAMP, u1 + bf + p.tray_wall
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
    """Two upright columns on 45 deg gussets from the battery tray's -y top edge, tied by bars behind the board area,
    carrying the ESP8266 mount between them."""
    b = board(p, "steck"); th = b["th"]; bf = p.board_fit
    u0, u1, v0, v1 = ends(b)
    F = frame_refs(p)
    cm, gm = column_v(p, b, -1, solid=True)
    cp, gp = column_v(p, b, 1, solid=True)
    parts = [placed(cm, th), placed(cp, th)]
    R = rot(th)
    ys = [R.multVec(V(0, 0, n)).y for n in (gm["nb"], gm["nt"])]
    y_back, y_front = max(ys), min(ys)
    z_bot = min(R.multVec(V(0, gm["v_lo"], 0)).z, R.multVec(V(0, gm["v_hi"], 0)).z)
    sy, sb = F["tray_y"], F["tray_z"]
    # gussets from the battery tray's -y top edge (just inside it) under the column bottoms
    outer = [(gm["a_out"], u0 - bf), (u1 + bf, gp["a_out"])]
    for xa, xb in outer:
        xa, xb = min(xa, xb), max(xa, xb)
        parts.append(prism([(sy, sb), (y_front, z_bot), (y_front, z_bot + 14), (sy, sb + 10)], "yz", xa, xb))
    toe = [(sy, sb), (y_front, z_bot), (y_front, z_bot + 1.5), (sy, sb + 1.5)]
    for xa, xb in ((u0 - bf, gm["a_in"]), (gp["a_in"], u1 + bf)):
        parts.append(prism(toe, "yz", min(xa, xb), max(xa, xb)))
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
    return fuse(parts)


def stepdown_stand(p):
    """Board lies near the ball wall at its tilt, above the weight-shift motor's travel. It slides in along +x from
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
    # landing angles on the cylinder (from +y towards +z): above ~55 deg the plate reaches the CNC board's slide
    # path, below 15 deg the weight-shift carriage
    outline = hull_2d([wpt(v, n) for v in (m_lo, p_hi) for n in (nb, nt)] + [cyl(50.0), cyl(15.0)])
    plates = [prism(outline, "yz", ua - tw, ua + 0.5), prism(outline, "yz", ub - 0.5, ub + tw)]
    ntop = b["d0"] + p.tray_ledge + b["T"]
    # room below the free rail end to spring out over the snap nose
    flex = p.board_snap_height + bf + 1.0
    window = placed(bx(ua - tw - 1, ua + 0.6, m_lo - flex, v1 + bf + 0.2, nb - 1.0, ntop + 0.7), th)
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


ESP_WEB = 2.0


def esp_geom(p):
    """ESP8266 NodeMCU on the adapter, in the Steckboard stand's board frame (u along x, v up the stand, n out of
    it): components face the stand, header pins point out. Returns uc, half width, v bottom/top, PCB back/front."""
    b = board(p, "steck")
    u0, u1, v0, v1 = ends(b)
    n0 = pcb_n(p, b)[0]
    ve1 = v1 - p.esp_top_gap
    e0 = n0 + ESP_WEB + 0.5 + p.esp_comp_height
    return (u0 + u1) / 2, p.esp_wid / 2, ve1 - p.esp_len, ve1, e0, e0 + p.pcb_thickness


def esp_board(p):
    """PCB, component block towards the stand, two 15-pin header rows (1.1 in apart) pointing out."""
    uc, hw, ve0, ve1, e0, e1 = esp_geom(p)
    vc, hl = (ve0 + ve1) / 2, 15 * 2.54 / 2
    parts = [box(uc - hw, uc + hw, ve0, ve1, e0, e1), box(uc - 11, uc + 11, ve0, ve1, e0 - p.esp_comp_height, e0)]
    for sg in (-1, 1):
        x = uc + sg * 13.97
        parts += [box(x - 1.27, x + 1.27, vc - hl, vc + hl, e1, e1 + 2.5),
                  box(x - 0.32, x + 0.32, vc - hl, vc + hl, e1 + 2.5, e1 + p.esp_pin_height)]
    return placed(fuse(parts), board(p, "steck")["th"])


ESP_FINGER_SLOPE = 0.7  # du/dn of the snap fingers' undersides: 55 deg overhang from the vertical in x-up print
ESP_FINGER_T = 0.8  # snap finger thickness along v (two perimeters)
ESP_ROOT_RELIEF = 3.0  # web thinned to 0.8 mm this far below each finger, so the finger bends from the web's back


def esp_mount(p):
    """ESP8266 holder printed with the frame between the Steckboard stand's columns: a web the component side faces,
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
    fv0, fv1 = ve1 + bf, ve1 + bf + ESP_FINGER_T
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
    # root reliefs under the fingers, clear of the corner rests
    for a, c in ((uc + 6.6, uc + 12.5), (uc - 12.5, uc - 7.0)):
        cuts.append(box(a, c, fv0 - ESP_ROOT_RELIEF, fv0, n0 + 0.8, n0 + W + 0.01))
    return placed(fuse(parts).cut(fuse(cuts)), b["th"])


def esp_free(p):
    """Keep-out in front of the ESP: 14 mm Dupont housings on both header rows."""
    uc, hw, ve0, ve1, e0, e1 = esp_geom(p)
    vc, hl = (ve0 + ve1) / 2, 15 * 2.54 / 2
    rows = [box(uc + sg * 13.97 - 1.3, uc + sg * 13.97 + 1.3, vc - hl, vc + hl, e1 + 2.5, e1 + 2.5 + 14.0) for sg in (-1, 1)]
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
    """Stepper cables: from the winders up the outer faces of the CNC stand walls to the board edge."""
    b = board(p, "cnc"); u0, u1, v0, v1 = ends(b)
    top = pcb_n(p, b)[1] + p.pcb_groove_fit + p.pcb_groove_depth + p.board_fit + p.tray_lip_thickness
    ym, yp = v0 - p.board_fit - p.tray_wall, v1 + p.board_fit + p.tray_wall
    Y = V(0, 1, 0)
    ri = raceway_size(p, "stepper")[0]
    ds = ri + p.raceway_floor
    z0 = main_roof_z(p, ym - ds - ri - p.raceway_wall * math.sqrt(2)) + p.raceway_floor
    R = [raceway(p, "stepper", V(10, ym - ds, z0), V(10, ym - ds, top), -Y, -Y, bottom="window")]
    for x in (-30.0, 30.0):
        R.append(raceway(p, "stepper", V(x, yp + ds, 29.0), V(x, yp + ds, top), Y, Y, bottom="taper"))
    return R


XT60_WALL = 1.5      # cradle walls and rear stop
XT60_FLOOR = 1.2     # cradle floor
XT60_HOOK = 0.7      # snap hook overlap on the housing's +x face
XT60_LIP = 1.0       # rear stop rim left beside the wire slot


def xt60_geom(p):
    """Battery XT60 male on the right holder's +y flank, in a local frame that p.xt60_angle turns about the axle
    (local y radial, local z the plug axis, the female plugs in from +z): the cradle's inner face is tangent to the
    holder cylinder, housing long side along x. Pocket x (floor, hook underside, top), local y (inner, outer) and
    local z (housing rear, cradle top, mating face)."""
    W, T, f = p.xt60_width, p.xt60_thickness, p.xt60_fit
    xt = holder_end(p) - 0.3
    xh = xt - 0.2 - XT60_HOOK
    y0 = p.side_holder_radius + 0.2
    zt = (p.xt60_hold + XT60_WALL) / 2
    zr = zt - p.xt60_hold
    return dict(x0=xh - W - 2 * f, xh=xh, xt=xt, y0=y0, y1=y0 + T + 2 * f, zr=zr, zt=zt, zf=zr + p.xt60_length)


def xt60_cradle(p):
    """Clip-in cradle for the battery's XT60 male, open towards +x (the top in print, so nothing needs support):
    press the housing in along -x and the outer wall flexes until its hook snaps over the housing. The rear stop
    takes the plugging force (open wire slot up the middle) and the front sticks out of the cradle so the female
    plugs on. The outer wall is slit off the rear stop, so it bends as a cantilever from the floor. The floor stands
    on a 45 deg wedge from the holder cylinder, cut back where the weight-shift carriage reaches at full shift."""
    g = xt60_geom(p); t, h, lip = XT60_WALL, XT60_HOOK, XT60_LIP
    x0, xh, xt, y0, y1, zr, zt = g["x0"], g["xh"], g["xt"], g["y0"], g["y1"], g["zr"], g["zt"]
    yo, zb, xf = y1 + t, zr - t, x0 - XT60_FLOOR
    yc = math.sqrt(p.side_holder_radius ** 2 - zt ** 2) - 0.5
    # the 45 deg wedge under the floor stops where the weight-shift carriage's travel ends
    xc = carriage_geom(p)["hx"] + p.shift_max + p.endstop_overtravel + 0.5
    wedge = prism([(xf, yo), (xf, yc), (xf - (yo - yc), yc)], "xy", zb, zt).common(box(xc, xt, yc - 1, yo + 1, zb - 1, zt + 1))
    body = fuse([box(xf, xt, yc, yo, zb, zt), wedge])
    hook = prism([(xh, y1 + 0.01), (xh, y1 - h), (xh + 0.2, y1 - h), (xh + 0.2 + h, y1 + 0.01)], "xy", zr + 2.3, zt)
    cuts = [box(x0, xt + 1, y0, y1, zr, zt + 1),
            box(x0 + lip, xt + 1, y0 + lip, y1 - lip, zb - 1, zr + 0.01),
            box(x0 + 1.0, xt + 1, y1 - h - 0.1, yo + 0.1, zr + 0.7, zr + 1.5)]
    return rx(body.cut(fuse(cuts)).fuse(hook), p.xt60_angle)


def xt60_model(p):
    """XT60 male in the cradle (housing with its two chamfered corners, solder cups) and the mated female on it."""
    g = xt60_geom(p); W, T, f = p.xt60_width, p.xt60_thickness, p.xt60_fit
    xa, xb, ya, yb = g["x0"] + f, g["x0"] + f + W, g["y0"] + f, g["y0"] + f + T
    c = 2.0
    sec = [(xa, ya), (xb, ya), (xb, yb - c), (xb - c, yb), (xa + c, yb), (xa, yb - c)]
    xm, ym = (xa + xb) / 2, (ya + yb) / 2
    return rx(fuse([prism(sec, "xy", g["zr"], g["zf"] + 6.5),
                    box(xm - 6.0, xm + 6.0, ym - 2.8, ym + 2.8, g["zr"] - 8.0, g["zr"]),
                    box(xm - 6.0, xm + 6.0, ym - 3.0, ym + 3.0, g["zf"] + 6.5, g["zf"] + 16.0)]), p.xt60_angle)


def winder(p, axis, c, s, z0, z1):
    """Stadium post (centres c -+ s/2 along axis) to coil surplus cable on, flat stadium lip (post radius +
    winder_flare) on top."""
    r, fl, lip = p.winder_radius, p.winder_flare, p.winder_lip
    d = V(1, 0, 0) if axis == "x" else V(0, 1, 0)
    a0, a1 = c - d * (s / 2), c + d * (s / 2)
    parts = []
    for q in (a0, a1):
        parts += [Part.makeCylinder(r, z1 - z0 + 0.01, V(q.x, q.y, z0)), Part.makeCylinder(r + fl, lip, V(q.x, q.y, z1))]
    if axis == "y":
        parts += [box(c.x - r, c.x + r, a0.y, a1.y, z0, z1 + 0.01), box(c.x - r - fl, c.x + r + fl, a0.y, a1.y, z1, z1 + lip)]
    else:
        parts += [box(a0.x, a1.x, c.y - r, c.y + r, z0, z1 + 0.01), box(a0.x, a1.x, c.y - r - fl, c.y + r + fl, z1, z1 + lip)]
    return fuse(parts)


def flank_winder(p, sx):
    """Side-motor winder: the same stadium post lying along +y out of the holder flank; the motor cable leaves the
    connector slit on top of the holder and wraps down onto it. Mirrored for left and right. The post starts inside
    the holder cylinder, so its sides run down onto the curved flank over the whole outline (the motor pocket cutter
    takes back what reaches into the pocket)."""
    F = frame_refs(p); R = F["R"]; r = p.winder_radius
    za, zb = p.side_winder_z - 5, p.side_winder_z + 5
    y0 = math.sqrt(max(R * R - (zb + r) ** 2, 0.0)) - 1.0
    yt = math.sqrt(R * R - (za - r) ** 2) + p.side_winder_height
    s = winder(p, "y", V(sx * p.side_winder_x, -(za + zb) / 2, 0), zb - za, y0, yt)
    s.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    return s


def cable_winders(p):
    """Side-motor winders mirrored on the holder flanks, main on the main-motor holder roof beside the release
    tongue."""
    F = frame_refs(p)
    return fuse([flank_winder(p, 1), flank_winder(p, -1),
                 rx(winder(p, "y", V(27, -53, 0), 20, F["main_top"] - 1, F["main_top"] + p.main_winder_height), p.main_tilt)])




def cable_ribs(p):
    return fuse([r for r, c in cable_raceways(p)] + [cable_winders(p), xt60_cradle(p)])


def cable_cuts(p):
    return fuse([c for r, c in cable_raceways(p)])


BUILDERS = {
    "ClipGrooveR": lambda p: clip_groove(p, 1), "ClipGrooveL": lambda p: clip_groove(p, -1),
    "CapClipR": lambda p: cap_clip(p, 1), "CapClipL": lambda p: cap_clip(p, -1),
    "MainLatchCuts": lambda p: rx(main_latch_cuts(p), p.main_tilt),
    "MainLatchHooks": lambda p: rx(main_latch_hooks(p), p.main_tilt),
    "WebMain": lambda p: rx(web_main(p), p.main_tilt), "WebTray": web_tray,
    "Tray": tray_block, "TrayCavity": tray_cavity, "TraySnap": tray_snap,
    "BatteryModel": battery_model, "Ballast": ballast_model,
    "CarriageOuter": carriage_outer, "CarriageCavity": carriage_cavity, "CarriageSnaps": carriage_snaps,
    "RackBeam": rack_beam, "CarriageSweep": holder_free,
    "MainBore": main_bore, "WSBore": ws_bore, "WSHub": ws_hub,
    "ElectronicsTrays": fixed_trays,
    "PinionPass": lambda p: rx(pinion_pass(p), p.main_tilt),
    "SideExtR": lambda p: side_ext(p, 1), "SideExtL": lambda p: side_ext(p, -1),
    "ExtPocketR": lambda p: ext_pocket(p, 1), "ExtPocketL": lambda p: ext_pocket(p, -1),
    "ArmR": lambda p: arm(p, 1), "ArmL": lambda p: arm(p, -1),
    "SwitchA": lambda p: switch_model(p, 1), "SwitchB": lambda p: switch_model(p, -1),
    "SwitchHolderA": lambda p: switch_holder(p, 1), "SwitchHolderB": lambda p: switch_holder(p, -1),
    "CableRibs": cable_ribs, "CableCuts": cable_cuts,
    "JointCollar": joint_collar, "JointLugs": joint_lugs, "JointBore": joint_bore, "JointSweep": joint_sweep,
    "EspBoard": esp_board, "EspFree": esp_free, "Coins": coins_model, "XT60": xt60_model,
}
for _k in BOARDS:
    BUILDERS["Board_" + _k] = (lambda k: (lambda p: board_box(p, k)))(_k)
    BUILDERS["Free_" + _k] = (lambda k: (lambda p: board_box(p, k, True)))(_k)


class Gen:
    def __init__(self, obj, kind, params):
        obj.addProperty("App::PropertyString", "Kind", "Generator", "Which part this generates")
        obj.addProperty("App::PropertyLink", "Params", "Generator", "Parameter set")
        obj.Kind = kind
        obj.Params = params
        obj.Proxy = self

    def execute(self, obj):
        s = BUILDERS[obj.Kind](P(obj.Params))
        # the feature overwrites Shape.Placement with its own; a compound keeps the child's placement
        if not s.Placement.isIdentity():
            s = Part.makeCompound([s])
        obj.Shape = s

    def onDocumentRestored(self, obj):
        obj.Proxy = self

    def dumps(self):
        return None

    def loads(self, state):
        return None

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
