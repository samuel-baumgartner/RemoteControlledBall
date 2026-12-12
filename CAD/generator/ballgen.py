"""Parametric generator features for Ball_ringgear_concept.FCStd.

Every generated part reads its dimensions from the document's `Params` VarSet
on each recompute, so changing a parameter updates the geometry.
"""
import math
import FreeCAD as App
import Part

V = App.Vector


class P:
    def __init__(self, vs):
        self.__dict__["_vs"] = vs

    def __getattr__(self, k):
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


# ---------------------------------------------------------------- twist locks
LUG_ANGLES = (90.0, 180.0, 270.0)
DETENT_ANGLES = (40.0, 220.0)


def holder_end(p):
    return p.side_stepper_position + 38 + p.motor_clearance


def twist_lugs(p, sx):
    he = holder_end(p); f = p.fit_twist
    ri, ro = p.lug_inner_radius, p.lug_outer_radius
    parts = [Part.makeCylinder(p.detent_radius + 1, 0.5, V(he, 0, 0), V(1, 0, 0)).cut(Part.makeCylinder(ri, 0.5, V(he, 0, 0), V(1, 0, 0)))]
    for a in LUG_ANGLES:
        parts.append(sector(ri, ro, a, a + p.lug_stem_angle, he - 5.7, he + 0.5))
        parts.append(sector(ri, ro, a + p.lug_stem_angle - 0.5, a + p.lug_stem_angle + p.lug_foot_angle,
                            he - 5.7, he - 5.7 + p.lug_foot_thickness))
    for a in DETENT_ANGLES:
        y, z = yz_point(p.detent_radius, a)
        parts.append(Part.makeSphere(p.detent_bump, V(he, y, z)))
    s = fuse(parts)
    if sx < 0:
        s = s.mirror(V(0, 0, 0), V(1, 0, 0))
    return s


def twist_slots(p, sx):
    he = holder_end(p); f = p.fit_twist
    ri, ro = p.lug_inner_radius - f, p.lug_outer_radius + f
    rm = 0.5 * (ri + ro)
    da = math.degrees(f / rm)
    tw = p.twist_angle
    parts = []
    for a in LUG_ANGLES:
        a_face0 = a - tw - da
        a_face1 = a + p.lug_stem_angle + da
        parts.append(sector(ri, ro, a_face0, a_face1, he - 6.0, he + 0.5))
        parts.append(sector(ri, ro, a_face1 - 0.5, a + p.lug_stem_angle + p.lug_foot_angle + da,
                            he - 5.7 - f, he - 5.7 + p.lug_foot_thickness + f))
    for a in DETENT_ANGLES:
        y, z = yz_point(p.detent_radius, a)
        parts.append(Part.makeSphere(p.detent_bump + 0.2, V(he, y, z)))
    s = fuse(parts)
    if sx < 0:
        s = s.mirror(V(0, 0, 0), V(1, 0, 0))
    return s


# ---------------------------------------------------------------- main motor snap latch
def main_geom(p):
    mr, c, w = p.main_motor_radius, p.motor_clearance, p.motor_wall
    zi = 21.15 + c
    yo = -mr - 21.15
    return mr, c, w, zi, zi + w, yo, yo - c - w


def main_latch_cuts(p):
    """Motor slides in from -y: flexing tongues in the top and bottom walls, connector slit in the top wall."""
    mr, c, w, zi, zo, yo, yedge = main_geom(p)
    xc = p.main_motor_front_x - 19; tw = p.latch_tongue_width; sl = p.latch_slit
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
    xm = p.main_motor_front_x - 38
    parts.append(box(xm - c, xm + 9.4 + c, -150, -mr + 8.1 + c, zi - 0.1, zo + 1))
    return fuse(parts)


def main_latch_hooks(p):
    mr, c, w, zi, zo, yo, yedge = main_geom(p)
    xc = p.main_motor_front_x - 19; tw = p.latch_tongue_width
    x0, x1 = xc - tw / 2 + 0.5, xc + tw / 2 - 0.5
    h = p.latch_hook_depth
    yc = yo - c
    ya = max(yc - 3.5, yedge + 0.05)
    parts = [prism([(yc, s * (zi + 0.05)), (yc, s * (zi - h)), (ya, s * (zi + 0.05))], "yz", x0, x1) for s in (1, -1)]
    return fuse(parts)


# ---------------------------------------------------------------- weight-shift motor snap latch
def ws_geom(p):
    c, w = p.motor_clearance, p.motor_wall
    xi = 21.15 + c; xo = xi + w
    return xi, xo, p.ws_axis_z, 25 + 38


def ws_latch_bosses(p):
    xi, xo, wz, yb = ws_geom(p)
    return fuse([box(xi, xo, yb, yb + 3, wz - 7, wz + 7), box(-xo, -xi, yb, yb + 3, wz - 7, wz + 7)])


def ws_latch_cuts(p):
    xi, xo, wz, yb = ws_geom(p)
    sl = p.latch_slit; t = p.latch_tongue_thickness
    y0, y1 = yb - 15, yb + 4
    parts = []
    for s in (1, -1):
        xa, xb = sorted((s * (xi - 0.05), s * (xo + 0.05)))
        parts.append(box(xa, xb, y0, y1, wz + 7, wz + 7 + sl))
        parts.append(box(xa, xb, y0, y1, wz - 7 - sl, wz - 7))
        ta, tb = sorted((s * (xi + t), s * (xo + 0.05)))
        parts.append(box(ta, tb, y0, y1, wz - 7, wz + 7))
    return fuse(parts)


def ws_latch_hooks(p):
    xi, xo, wz, yb = ws_geom(p)
    h = p.latch_hook_depth; y0 = yb + p.motor_clearance
    parts = []
    for s in (1, -1):
        pts = [(s * (xi + 0.05), y0), (s * (xi - h), y0), (s * (xi + 0.05), yb + 3)]
        parts.append(prism(pts, "xy", wz - 6.5, wz + 6.5))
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
    x0 = p.main_motor_front_x - 38 - p.motor_clearance - p.motor_back_wall + 1.45
    x1 = p.main_motor_front_x - 0.4
    y0 = -(p.main_motor_radius - 21.15 - p.motor_clearance - p.motor_wall) - 2.05
    t = p.web_thickness / 2
    return rounded_plate(x0, x1, y0, -1.85, -t, t, 3.0)


def web_ws(p):
    xh = 21.15 + p.motor_clearance + p.motor_wall - 1.67
    y1 = 25 - p.motor_clearance - p.motor_front_wall + 1.3
    t = p.web_thickness / 2
    return rounded_plate(-xh, xh, 0, y1, -t, t, 3.0)


def web_sled(p):
    top = sled_top(p)
    xh = 0.66 * sled_half_len(p)
    return rounded_plate(-xh, xh, -8, -2, top - 1.4, 0, 6.0, axis="y")


# ---------------------------------------------------------------- battery sled
def case_dims(p):
    hl = p.battery_length / 2 + p.battery_fit + p.case_wall
    hw = p.battery_width / 2 + p.battery_fit + p.case_wall
    hh = p.battery_height / 2 + p.battery_fit + p.case_wall
    return hl, hw, hh, p.case_center_z


def rack_pitch_z(p):
    return p.ws_axis_z - p.ws_module * p.ws_gear_teeth / 2


def rack_top(p):
    return rack_pitch_z(p) + p.ws_module


def sled_half_len(p):
    return case_dims(p)[0] + p.shift_max


def sled_top(p):
    return rack_top(p) + p.sled_gap + p.sled_wall


def sled_block(p):
    hl, hw, hh, cz = case_dims(p)
    g = p.sled_gap; w = p.sled_wall; L = sled_half_len(p)
    return box(-L, L, -(hw + g + w), hw + g + w, cz - hh - g - w, sled_top(p))


def sled_channel(p):
    hl, hw, hh, cz = case_dims(p); g = p.sled_gap
    return box(-120, 120, -(hw + g), hw + g, cz - hh - g, cz + hh + g)


def sled_rack_slot(p):
    hl, hw, hh, cz = case_dims(p); g = p.sled_gap
    y0 = p.ws_gear_y
    return box(-120, 120, y0 - g, y0 + p.ws_gear_width + g, cz + hh + g - 0.1, rack_top(p) + g)


def ws_gear_clear(p):
    tip = p.ws_module * (p.ws_gear_teeth / 2 + 1); wz = p.ws_axis_z; y0 = p.ws_gear_y
    return box(-(tip + 1), tip + 1, y0 - p.ws_hub_length - 0.5, y0 + p.ws_gear_width + 0.5, wz - tip - 1.7, wz + tip + 1.3)


def case_outer(p):
    hl, hw, hh, cz = case_dims(p)
    return box(-hl + p.shift, hl + p.shift, -hw, hw, cz - hh, cz + hh).fuse(cable_carrier(p))


def case_cavity(p):
    """Battery pocket: closed at -x, open at +x, with a flexible floor tongue and snap bump at the +x end."""
    hl, hw, hh, cz = case_dims(p)
    s = p.shift
    bl, bw, bh, f = p.battery_length / 2, p.battery_width / 2, p.battery_height / 2, p.battery_fit
    cav = box(-bl - f + s, 50 + s, -bw - f, bw + f, cz - bh - f, cz + bh + f)
    floor0 = cz - hh - 0.1; floor1 = cz - bh - f + 0.1
    tw = p.battery_tongue_width / 2; tl = p.battery_tongue_length; sl = 0.8
    x0 = bl + f - tl + s
    slits = [box(x0, 50 + s, tw, tw + sl, floor0, floor1), box(x0, 50 + s, -tw - sl, -tw, floor0, floor1)]
    return fuse([cav, striker_pocket(p)] + slits)


def case_snap(p):
    hl, hw, hh, cz = case_dims(p)
    s = p.shift
    bl, bh, f = p.battery_length / 2, p.battery_height / 2, p.battery_fit
    tw = p.battery_tongue_width / 2
    zf = cz - bh - f
    xf = bl + f + s
    return prism([(xf, zf - 0.1), (hl + s, zf - 0.1), (xf, zf + p.battery_snap)], "xz", -tw + 0.2, tw - 0.2)


def rack(p):
    m = p.ws_module; n = int(p.ws_rack_teeth); al = math.radians(20)
    pitch = math.pi * m
    zp = rack_pitch_z(p)
    hl, hw, hh, cz = case_dims(p)
    zb = cz + hh - 0.5
    bl = p.gear_backlash / (2 * math.cos(al))
    tp = pitch / 2 - bl
    add, ded = m, 1.25 * m
    x_start = p.shift - n * pitch / 2
    pts = [(x_start, zb), (x_start, zp - ded)]
    for i in range(n):
        xc = x_start + (i + 0.5) * pitch
        pts += [(xc - tp / 2 - ded * math.tan(al), zp - ded), (xc - tp / 2 + add * math.tan(al), zp + add),
                (xc + tp / 2 - add * math.tan(al), zp + add), (xc + tp / 2 + ded * math.tan(al), zp - ded)]
    pts += [(x_start + n * pitch, zp - ded), (x_start + n * pitch, zb)]
    return prism(pts, "xz", p.ws_gear_y, p.ws_gear_y + p.ws_gear_width)


# ---------------------------------------------------------------- sled end-stop switches
def endstop_geom(p):
    """Switch A sits in a drawer holder in the sled floor at +x (plunger facing -x), B mirrored. The striker hangs
    from the case bottom through a floor slot; the slot ends are hard stops just past the switch travel.
    Returns lane y, switch top z, plunger tip x, switch front x, slot end x, plunger axis z."""
    hl, hw, hh, cz = case_dims(p)
    zt = cz - hh - p.sled_gap - p.endstop_lip
    x_pt = p.shift_max - p.endstop_approach + p.striker_thickness / 2
    xf = x_pt + p.switch_plunger_height
    xe = p.shift_max + p.endstop_overtravel + p.striker_thickness / 2
    return p.endstop_y, zt, x_pt, xf, xe, zt - p.switch_size / 2


def holder_geom(p):
    """Side A holder: front/back x, bay start x, mouth/inner y, bottom z, sled bottom z, arm x range, bump y."""
    yc, zt, x_pt, xf, xe, zc = endstop_geom(p)
    hl, hw, hh, cz = case_dims(p)
    a, sf = p.switch_size / 2, p.switch_fit
    xb0 = xf + p.switch_body_height + p.endstop_back_wall
    x1 = xb0 + p.holder_bay + p.endstop_wall
    zsb = cz - hh - p.sled_gap - p.sled_wall
    ax0 = x1 + p.holder_fit + 0.6
    return dict(x0=xf - 0.8, x1=x1, xb0=xb0, y0=-(hw + p.sled_gap + p.sled_wall), y1=yc + a + sf + p.endstop_wall,
                zb=zc - a - sf - p.holder_floor, zsb=zsb, ax0=ax0, ax1=ax0 + p.holder_arm_width,
                ya=-(hw + p.sled_gap + p.sled_wall) + 2.5)


def _holder_profile(x0, x1, zb, zt, wg, f=0.0):
    """x-z section with 45 deg wings at the top; f grows it into the matching slide."""
    k = f * math.sqrt(2)
    return [(x0 - f, zb), (x1 + f, zb), (x1 + f, zt - wg + f - k), (x1 + wg + f + k, zt + f),
            (x0 - wg - f - k, zt + f), (x0 - f, zt - wg + f - k)]


def _mx(s, sx):
    return s.mirror(V(0, 0, 0), V(1, 0, 0)) if sx < 0 else s


def switch_model(p, sx):
    """6x6 tact switch: body, round plunger, 4 pins flush with the +-y side faces at the corners."""
    yc, zt, x_pt, xf, xe, zc = endstop_geom(p)
    a, h = p.switch_size / 2, p.switch_body_height
    pt, pw = p.switch_pin_thickness, p.switch_pin_width
    z0 = zc - a
    parts = [box(xf, xf + h, yc - a, yc + a, z0, z0 + 2 * a),
             Part.makeCylinder(p.switch_plunger_diameter / 2, xf - x_pt + 0.01, V(x_pt, yc, zc), V(1, 0, 0))]
    for y0 in (yc - a, yc + a - pt):
        for zp in (z0, z0 + 2 * a - pw):
            parts.append(box(xf + h / 2, xf + h + p.switch_pin_length, y0, y0 + pt, zp, zp + pw))
    return _mx(fuse(parts), sx)


def switch_holder(p, sx):
    """Drawer for one switch, slid into the sled floor from the -y side on 45 deg wings (the frame takes the
    plunger force, the floor skin above keeps the switch down in it). A flexible arm along its bottom carries a
    post whose bump clicks into a notch in the sled bottom; pull the arm tip down to slide it out. Solder the wires first, drop the
    switch in from the top, wires leave through the bay at the mouth. Print bottom down; B is the mirror image."""
    yc, zt, x_pt, xf, xe, zc = endstop_geom(p)
    a, h, sf, pt = p.switch_size / 2, p.switch_body_height, p.switch_fit, p.switch_pin_thickness
    G = holder_geom(p); x0, x1, xb0, y0, y1, zb = G["x0"], G["x1"], G["xb0"], G["y0"], G["y1"], G["zb"]
    wg, f = p.holder_wing, p.holder_fit
    zp = zc - a - sf
    body = prism(_holder_profile(x0, x1, zb, zt, wg), "xz", y0, y1)
    cuts = [box(xf - sf, xf + h + sf, yc - a - sf, yc + a + sf, zp, zt + 1),
            box(x0 - wg - 1, xf + 0.01, yc - 2, yc + 2, zp, zt + 1),
            box(xf + h - 0.01, xb0 + 0.01, yc + a - pt - 0.1, yc + a + sf, zp, zt + 1),
            box(xf + h - 0.01, xb0 + 0.01, yc - a - sf, yc - a + pt + 0.1, zp, zt + 1),
            box(xb0, x1 - p.endstop_wall, y0 - 1, yc + a + sf, zp, zt + 1)]
    zs, ya, ax0, ax1 = G["zsb"] - f, G["ya"], G["ax0"], G["ax1"]
    L, t, rb = p.holder_arm_length, p.holder_arm_thickness, p.holder_bump
    yb = ya + L - 1.5
    arm = [box(x1 - 0.01, ax1, y0, ya, zb, zs), box(ax0, ax1, ya - 0.01, ya + L, zb, zb + t),
           box(ax0, ax1, yb - rb, yb + rb, zb + t - 0.01, zs), Part.makeCylinder(rb, ax1 - ax0, V(ax0, yb, zs), V(1, 0, 0))]
    return _mx(fuse([body.cut(fuse(cuts))] + arm), sx)


def endstop_cuts(p):
    """Floor slot for the striker (its ends in the floor skin are the hard stops), the winged holder slides open to
    the -y side of the sled, and the notches in the sled bottom for the holder arm bumps."""
    yc, zt, x_pt, xf, xe, zc = endstop_geom(p)
    hl, hw, hh, cz = case_dims(p)
    G = holder_geom(p); zsb = G["zsb"]; f = p.holder_fit
    hs = p.striker_width / 2 + 0.5
    parts = [box(-xe, xe, yc - hs, yc + hs, zsb - 1, cz - hh - p.sled_gap + 0.01)]
    side = [prism(_holder_profile(G["x0"], G["x1"], zsb - 1, zt, p.holder_wing, f), "xz", G["y0"] - 1, G["y1"] + f),
            Part.makeCylinder(p.holder_bump + 0.2, G["ax1"] - G["ax0"] + 1,
                              V(G["ax0"] - 0.5, G["ya"] + p.holder_arm_length - 1.5, zsb - f), V(1, 0, 0))]
    parts += side + [_mx(s, -1) for s in side]
    return fuse(parts)


def _striker_barbs(p, grow=0.0):
    """45 deg ridges on both x end faces of the striker foot, near its top (the y faces stay flat to print on)."""
    yc = p.endstop_y
    hl, hw, hh, cz = case_dims(p)
    s, fl, fw, bb = p.shift, p.striker_foot_length, p.striker_foot_width, p.striker_barb + grow
    zm = cz - hh + p.striker_foot_depth - 0.3 - bb
    r = []
    for sx in (1, -1):
        xf = s + sx * (fl / 2 - 0.01)
        r.append(prism([(xf, zm - bb), (xf + sx * bb, zm), (xf, zm + bb)], "xz", yc - fw / 2 + 0.3, yc + fw / 2 - 0.3))
    return r


def striker(p):
    """Separate springy fin hanging from the case bottom. Its foot is pushed up through the floor slot into a pocket
    in the case floor after the case is in; the barbs click into grooves. Print lying on its side."""
    yc, zt, x_pt, xf, xe, zc = endstop_geom(p)
    hl, hw, hh, cz = case_dims(p)
    s, cb = p.shift, cz - hh
    t, w = p.striker_thickness, p.striker_width
    fl, fw, fd = p.striker_foot_length, p.striker_foot_width, p.striker_foot_depth
    bot = zc - p.switch_plunger_diameter / 2 - 0.75
    return fuse([box(s - fl / 2, s + fl / 2, yc - fw / 2, yc + fw / 2, cb, cb + fd),
                 box(s - t / 2, s + t / 2, yc - w / 2, yc + w / 2, bot, cb + 0.01)] + _striker_barbs(p))


def striker_pocket(p):
    yc = p.endstop_y
    hl, hw, hh, cz = case_dims(p)
    s, cb, f = p.shift, cz - hh, p.striker_fit
    fl, fw, fd = p.striker_foot_length, p.striker_foot_width, p.striker_foot_depth
    return fuse([box(s - fl / 2 - f, s + fl / 2 + f, yc - fw / 2 - f, yc + fw / 2 + f, cb - 1, cb + fd)]
                + _striker_barbs(p, f))


def d_bore(p, center, axis, length):
    """Motor shaft bore (5 mm NEMA17 shaft) with the D-flat, along +x or +y."""
    r = 2.5 + p.shaft_bore_fit
    ax = V(*axis)
    cyl = Part.makeCylinder(r, length, center, ax)
    flat_depth = p.shaft_flat_depth - p.shaft_bore_fit
    if ax.x:
        key = box(center.x - 1, center.x + length + 1, center.y - 5, center.y + 5, center.z + 2.5 - flat_depth, center.z + 10)
    else:
        key = box(center.x - 5, center.x + 5, center.y - 1, center.y + length + 1, center.z + 2.5 - flat_depth, center.z + 10)
    return cyl.cut(key)


def main_bore(p):
    return d_bore(p, V(p.main_motor_front_x + 2, -p.main_motor_radius, 0), (1, 0, 0), 21.5)


def ws_bore(p):
    y0 = p.ws_gear_y - p.ws_hub_length - 1
    return d_bore(p, V(0, y0, p.ws_axis_z), (0, 1, 0), p.ws_gear_width + p.ws_hub_length + 2)


def ws_hub(p):
    return Part.makeCylinder(p.ws_hub_radius, p.ws_hub_length + 0.2, V(0, p.ws_gear_y - p.ws_hub_length, p.ws_axis_z), V(0, 1, 0))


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
    face = p.side_stepper_position + 38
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


def side_ext(p, sx):
    """Tube over the motor shaft through the hollow axle, flange trapped in the cap; outside the shell a keyed
    tapered hex spigot for the arm, with a bore and an undercut groove the arm's snap pin clicks into."""
    face, x0, xf, x_st = ext_x(p)
    xs, x_sh = arm_x(p)[:2]
    body = fuse([xcyl(p.ext_od / 2, x0, x_sh), xcyl(p.ext_flange_radius, x0, xf), taper_hex(p, x_sh - 0.01, x_st)])
    xb = p.side_stepper_position + 61.5 + 0.5
    bore = d_bore(p, V(x0 - 1, 0, 0), (1, 0, 0), xb - (x0 - 1))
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
    s = xcyl(p.ext_flange_radius + p.ext_fit, face + 2.2, xf + 0.4)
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
    return dict(L=g("len"), wb=g("wid"), T=g("height"), F=g("free"), xc=g("x"), s=g("s"), d0=g("d"), th=g("tilt"))


def rot(th):
    return App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), -th))


def placed(sh, th):
    sh = sh.copy(); sh.Placement = rot(th).multiply(sh.Placement); return sh


def ends(b):
    return b["xc"] - b["L"] / 2, b["xc"] + b["L"] / 2, b["s"] - b["wb"] / 2, b["s"] + b["wb"] / 2


def pcb_n(p, b):
    n0 = b["d0"] + p.tray_ledge + p.pcb_groove_fit
    return n0, n0 + p.pcb_thickness


def slides_vertically(b):
    """Boards standing on edge slide in from the top along their width; flat boards slide along x."""
    return abs(math.sin(math.radians(b["th"]))) > 0.7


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
    cut = [bx(ua - 1, ge, a_in - sg * 0.1, a_back, n0 - f, n1 + f),
           prism([(a_in - sg * 0.1, n1 + f - 0.01), (a_back, n1 + f - 0.01), (a_in - sg * 0.1, n1 + f + gd + bf + 0.1)], "yz", ua - 1, ge)]
    s = s.cut(fuse(cut))
    if snap:
        s = s.fuse(prism([(u0 - bf - 3, a_back + sg * 0.2), (u0 - bf, e - sg * p.board_snap_height), (u0 - bf, a_back + sg * 0.2)],
                         "xy", n0 - f, n1 + f))
    return s, (min(a_in, a_out), max(a_in, a_out), nb, nt)


def column_v(p, b, sg):
    """Upright column holding one PCB end in a groove; top part is a flexing finger with a snap hook."""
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
    col = bx(a_in, a_out, v_lo, v_hi, nb, nt)
    groove = bx(a_in - sg * 0.1, a_back, vb - dv * f, v_hi + dv, n0 - f, n1 + f)
    slit = bx(a_fing, a_fing + sg * sl, vt + dv * (f - p.snap_finger_length), v_hi + dv, nb - 1, nt + 1)
    hook = prism([(a_back + sg * 0.2, vt + dv * f), (e - sg * p.board_snap_height, vt + dv * f), (a_back + sg * 0.2, vt + dv * (f + hk))],
                 "xy", n0 - f, n1 + f)
    geo = dict(a_in=a_in, a_back=a_back, a_out=a_out, nb=nb, nt=nt, v_lo=v_lo, v_hi=v_hi, root=vt + dv * (f - p.snap_finger_length), dv=dv)
    return col.cut(fuse([groove, slit])).fuse(hook), geo


def frame_refs(p):
    c, w = p.motor_clearance, p.motor_wall
    return dict(main_back=p.main_motor_front_x - 38 - c - p.motor_back_wall, main_top=21.15 + c + w,
                cyl_end=p.side_stepper_position - c - p.motor_back_wall, R=p.side_holder_radius,
                ws_x=21.15 + c + w, ws_roof=p.ws_axis_z + 21.15 + c + w,
                sled_y=case_dims(p)[1] + p.sled_gap + p.sled_wall,
                sled_bot=case_dims(p)[3] - case_dims(p)[2] - p.sled_gap - p.sled_wall, sled_top=sled_top(p))


def arch_ribbon(supports, h0, w):
    """(x, h) outline of a w-thick strip resting flat on the support intervals and rising at 45 deg between them."""
    under = []
    for i, (a, b) in enumerate(supports):
        under += [(a, h0), (b, h0)]
        if i + 1 < len(supports):
            m = (b + supports[i + 1][0]) / 2
            under.append((m, h0 + (m - b)))
    return under + [(x, h + w) for x, h in reversed(under)]


def cnc_stand(p):
    """Two groove walls standing on the main-motor holder, the left side holder and the weight-shift holder."""
    b = board(p, "cnc"); th = b["th"]; bf = p.board_fit
    u0, u1, v0, v1 = ends(b)
    F = frame_refs(p); R = F["R"]; ce = -F["cyl_end"]
    ua, ub = u0 - bf - 4, u1 + bf + p.tray_wall
    wm, (m_lo, m_hi, nb, nt) = rail_u(p, b, -1, ua, ub, True)
    wp, (p_lo, p_hi, _, _) = rail_u(p, b, 1, ua, ub, False)
    top = nb + 0.1
    parts = [wm, wp]
    # -y wall: on the main-motor holder roof, 45 deg arch to the side holder, thin foot on the side holder cylinder
    zl = F["main_top"] - 0.5; xb = F["main_back"] + 0.5
    xf = p.main_motor_front_x + p.motor_clearance + p.motor_front_wall
    parts.append(bx(F["main_back"], min(ub, xf), m_lo, m_hi, zl, top))
    if ub > xf:
        parts.append(prism([(xf - 0.5, zl), (xf, zl), (ub, zl + (ub - xf)), (ub, top), (xf - 0.5, top)], "xz", m_lo, m_hi))
    x_ap = xb - (nb - 0.3 - zl)
    parts.append(prism([(ce, nb - 0.3 - (x_ap - ce)), (x_ap, nb - 0.3), (xb, zl), (xb, top), (ce, top)], "xz", m_lo, m_hi))
    ys = -(R - 0.15)
    parts.append(bx(ua, ce + 0.5, ys, m_hi, 0, top))
    parts.append(prism([(ys, 4.0), (m_lo, 4.0 + (ys - m_lo)), (m_lo, top), (ys, top)], "yz", ua, ce + 0.5))
    # +y wall: on the weight-shift holder roof and the side holder cylinder
    zc = math.sqrt(R * R - p_hi ** 2) - 1.0
    parts.append(bx(-F["ws_x"], min(F["ws_x"], ub), p_lo, p_hi, F["ws_roof"] - 0.5, top))
    parts.append(bx(ua, ce + 0.5, p_lo, p_hi, zc, top))
    parts.append(bx(ce - 2, -F["ws_x"] + 2, p_lo, p_hi, zc, top))
    if ub > F["cyl_end"]:
        parts.append(bx(F["cyl_end"] - 0.5, ub, p_lo, p_hi, zc, top))
        parts.append(bx(F["ws_x"] - 2, F["cyl_end"] + 2, p_lo, p_hi, zc, top))
    s = fuse(parts)
    # entry end of the -y wall becomes a tall finger carrying the snap nub
    zr = math.sqrt(R * R - m_hi ** 2) + 0.5
    s = s.cut(bx(u0 + 6, u0 + 6 + p.snap_slit, m_lo - 1, m_hi + 1, zr, nt + 1))
    return placed(s, th)


def steck_stand(p):
    """Two upright groove columns on 45 deg gussets from the sled block, tied by bars behind the board."""
    b = board(p, "steck"); th = b["th"]; bf = p.board_fit
    u0, u1, v0, v1 = ends(b)
    F = frame_refs(p)
    cm, gm = column_v(p, b, -1)
    cp, gp = column_v(p, b, 1)
    parts = [placed(cm, th), placed(cp, th)]
    R = rot(th)
    ys = [R.multVec(V(0, 0, n)).y for n in (gm["nb"], gm["nt"])]
    y_back, y_front = max(ys), min(ys)
    z_bot = min(R.multVec(V(0, gm["v_lo"], 0)).z, R.multVec(V(0, gm["v_hi"], 0)).z)
    sy = -F["sled_y"] + 0.15
    outer = [(gm["a_out"], u0 - bf), (u1 + bf, gp["a_out"])]
    for xa, xb in outer:
        xa, xb = min(xa, xb), max(xa, xb)
        parts.append(prism([(sy, F["sled_bot"] + 0.4), (y_front, z_bot), (y_front, z_bot + 14), (sy, z_bot + 14)], "yz", xa, xb))
    toe = [(sy, F["sled_bot"] + 0.4), (y_front, z_bot), (y_front, z_bot + 1.5), (sy, z_bot + 1.5)]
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
    """Two upright groove columns on 45 deg gussets from the weight-shift holder, bar + posts behind the board."""
    b = board(p, "stepdown"); th = b["th"]; bf = p.board_fit
    u0, u1, v0, v1 = ends(b)
    F = frame_refs(p)
    cm, gm = column_v(p, b, -1)
    cp, gp = column_v(p, b, 1)
    parts = [placed(cm, th), placed(cp, th)]
    R = rot(th)
    corners = [R.multVec(V(0, gm["v_lo"], n)) for n in (gm["nb"], gm["nt"])]
    z_bot = max(c.z for c in corners); zl = min(c.z for c in corners) - 0.05
    y0, y1 = min(c.y for c in corners), max(c.y for c in corners)
    wx = F["ws_x"] - 0.4
    for sg, a_out in ((-1, gm["a_out"]), (1, gp["a_out"])):
        xo = abs(a_out)
        pts = [(sg * wx, zl - (xo - wx)), (sg * xo, zl), (sg * xo, z_bot + 0.6), (sg * wx, z_bot + 0.6)]
        parts.append(prism(pts, "xz", y0, y1))
    # 45 deg arch strip behind the board below the finger roots, resting on the columns and two posts
    dv = gm["dv"]; w = 5.66; nbk = gm["nb"]
    h0 = dv * gm["root"] - 8
    nb0, nb1 = nbk - 4, nbk - 1
    xo0, xo1 = sorted((gm["a_out"], u0 - bf)); xp0, xp1 = sorted((u1 + bf, gp["a_out"]))
    sup = [(xo0, xo1), (-17.0, -13.0), (13.0, 17.0), (xp0, xp1)]
    local = [prism([(x, dv * h) for x, h in arch_ribbon(sup, h0, w)], "xy", nb0, nb1)]
    d = nbk + 0.3 - nb0
    for xa, xb in (sup[0], sup[-1]):
        local.append(prism([(dv * (h0 - 1.35 * d), nbk + 0.3), (dv * h0, nb0), (dv * (h0 + w), nb0), (dv * (h0 + w), nbk + 0.3)], "yz", xa, xb))
    parts.append(placed(fuse(local), th))
    pts = [R.multVec(V(0, dv * h0, n)) for n in (nb0 + 0.3, nb1 - 0.3)]
    for xa, xb in sup[1:3]:
        parts.append(bx(xa, xb, min(q.y for q in pts), max(q.y for q in pts), F["ws_roof"] - 0.5, max(q.z for q in pts) + 1.5))
    return fuse(parts)


def fixed_trays(p):
    return fuse([cnc_stand(p), steck_stand(p), stepdown_stand(p)])


def board_box(p, k, free=False):
    """Board model: PCB slab plus a component block kept clear of the gripped edges; or its free space."""
    b = board(p, k)
    u0, u1, v0, v1 = ends(b)
    n0, n1 = pcb_n(p, b)
    ntop = b["d0"] + p.tray_ledge + b["T"]
    if free:
        return placed(box(u0, u1, v0, v1, ntop, ntop + b["F"]), b["th"])
    ko = p.board_edge_keepout
    if slides_vertically(b):
        comp = box(u0 + ko, u1 - ko, v0, v1, n1, ntop)
    else:
        comp = box(u0, u1, v0 + ko, v1 - ko, n1, ntop)
    return placed(box(u0, u1, v0, v1, n0, n1).fuse(comp), b["th"])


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
    """Stepper cables: from the winders up the outer faces of the CNC stand walls to the board edge. Battery cable:
    riser on the weight-shift holder side from the loop lane towards the step-down."""
    F = frame_refs(p)
    b = board(p, "cnc"); u0, u1, v0, v1 = ends(b)
    top = pcb_n(p, b)[1] + p.pcb_groove_fit + p.pcb_groove_depth + p.board_fit + p.tray_lip_thickness
    ym, yp = v0 - p.board_fit - p.tray_wall, v1 + p.board_fit + p.tray_wall
    X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
    dm = lambda k: raceway_size(p, k)[0] + p.raceway_floor
    ro = lambda k: raceway_size(p, k)[0] + p.raceway_wall * math.sqrt(2)
    ds, dp = dm("stepper"), dm("pair")
    R = [raceway(p, "stepper", V(10, ym - ds, F["main_top"] + p.raceway_floor), V(10, ym - ds, top), -Y, -Y, bottom="window")]
    for x in (-30.0, -12.0, 30.0):
        R.append(raceway(p, "stepper", V(x, yp + ds, 29.0), V(x, yp + ds, top), Y, Y, bottom="taper"))
    ws_bot = p.ws_axis_z - F["ws_x"]
    zr = ws_bot + dp + ro("pair") + 0.8
    R.append(raceway(p, "pair", V(F["ws_x"] + dp, 40, zr), V(F["ws_x"] + dp, 40, F["ws_roof"]), X, X, bottom="taper"))
    return R


def winder(p, axis, c, s, z0, z1):
    """Stadium post (centres c -+ s/2 along axis) to coil surplus cable on, 45 deg flared lip on top."""
    r, fl = p.winder_radius, p.winder_flare
    d = V(1, 0, 0) if axis == "x" else V(0, 1, 0)
    a0, a1 = c - d * (s / 2), c + d * (s / 2)
    parts = []
    for q in (a0, a1):
        parts += [Part.makeCylinder(r, z1 - z0, V(q.x, q.y, z0)), Part.makeCone(r, r + fl, fl, V(q.x, q.y, z1)),
                  Part.makeCylinder(r + fl, 1.0, V(q.x, q.y, z1 + fl))]
    if axis == "y":
        parts += [box(c.x - r, c.x + r, a0.y, a1.y, z0, z1),
                  prism([(c.x - r, z1), (c.x + r, z1), (c.x + r + fl, z1 + fl), (c.x - r - fl, z1 + fl)], "xz", a0.y, a1.y),
                  box(c.x - r - fl, c.x + r + fl, a0.y, a1.y, z1 + fl, z1 + fl + 1)]
    else:
        parts += [box(a0.x, a1.x, c.y - r, c.y + r, z0, z1),
                  prism([(c.y - r, z1), (c.y + r, z1), (c.y + r + fl, z1 + fl), (c.y - r - fl, z1 + fl)], "yz", a0.x, a1.x),
                  box(a0.x, a1.x, c.y - r - fl, c.y + r + fl, z1 + fl, z1 + fl + 1)]
    return fuse(parts)


def flank_winder(p, sx):
    """Side-motor winder: the same stadium post lying along +y out of the holder flank, just above the connector
    slit where the cable comes out; mirrored for left and right."""
    F = frame_refs(p); R = F["R"]; r = p.winder_radius
    za, zb = p.side_winder_z - 5, p.side_winder_z + 5
    y0 = 21.15 + p.motor_clearance + 1.5
    yt = math.sqrt(R * R - (za - r) ** 2) + p.side_winder_height
    s = winder(p, "y", V(sx * p.side_winder_x, -(za + zb) / 2, 0), zb - za, y0, yt)
    s.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    return s


def cable_winders(p):
    """Weight-shift winder on its holder roof, side-motor winders mirrored on the holder flanks, main on the
    main-motor holder roof beside the release tongue."""
    F = frame_refs(p); zw = F["ws_roof"]
    return fuse([winder(p, "x", V(0, 39.5, 0), 14, zw - 1, zw + p.winder_height),
                 flank_winder(p, 1), flank_winder(p, -1),
                 winder(p, "y", V(27, -57, 0), 20, F["main_top"] - 1, F["main_top"] + p.main_winder_height)])


def lane_geom(p):
    """Rolling loop for the battery cable in a lane on the +y side of the sled block: the lower strand lies on the
    lane floor (fixed, leaves through a notch at lane_exit_x), the upper strand is held by a fork on the case that
    reaches through a slot in the block wall; the loop rolls along with half the case travel."""
    F = frame_refs(p); d = p.wire_diameter
    y0 = F["sled_y"]; pr = 1.2
    g = dict(y0=y0, y_in=y0 + 0.55)
    g["y_p0"] = g["y_in"] + pr
    g["y_p1"] = g["y_p0"] + 2 * d - 0.1
    g["y_out"] = g["y_p1"] + pr
    g["y_lane"] = g["y_out"] + 0.6
    g["y_wall"] = g["y_lane"] + p.lane_wall
    g["zb"] = F["sled_bot"]
    g["z_floor"] = g["zb"] + 1.5
    z_up = g["z_floor"] + d / 2 + 2 * p.loop_radius
    g["z_p1"] = z_up - d / 2
    g["z_p0"] = g["z_p1"] - 1.6
    g["z_fork"] = z_up + d / 2 + 1.5
    hl = case_dims(p)[0]
    g["xa"], g["xb"] = hl - p.carrier_length, hl
    xm0 = hl - p.carrier_length / 2 - p.shift_max
    xl0 = xm0 - p.carrier_length / 2 - 2
    g["x0"] = xl0 - p.loop_radius - 2
    rb = p.inner_ball_radius - p.rotation_gap - 1.5
    g["x1"] = math.sqrt(rb * rb - g["y_wall"] ** 2 - g["zb"] ** 2)
    return g


def cable_lane(p):
    g = lane_geom(p); d = p.wire_diameter
    x0, x1, y0, yl, yw, zb, zf = g["x0"], g["x1"], g["y0"], g["y_lane"], g["y_wall"], g["zb"], g["z_floor"]
    zc = g["z_fork"] + 1 + (g["y_out"] - y0)
    F = frame_refs(p)
    zt = min(zc + 1.5, p.ws_axis_z - F["ws_x"] + p.motor_wall - 0.5)
    return fuse([box(x0, x1, y0 - 0.3, yw, zb, zf), box(x0, x1, yl, yw, zb, zf + d + 1.5),
                 prism([(y0 - 0.3, zc), (y0 - 0.3, zt), (yw, zt), (yw, zc - (yw - y0 + 0.3))], "yz", x0, x1)])


def lane_cuts(p):
    g = lane_geom(p); d = p.wire_diameter
    xe = p.lane_exit_x
    return [box(-130, 130, g["y0"] - p.sled_wall - 0.1, g["y0"] + 0.1, g["z_p0"] - 0.6, g["z_p1"] + 0.6),
            box(xe - 3, xe + 3, g["y_lane"] - 0.1, g["y_wall"] + 0.1, g["z_floor"], g["z_floor"] + d + 1.6)]


def cable_carrier(p):
    """Tab on the case's open end reaching through the block slot, with a fork the upper strand presses into.
    45 deg edges towards -x, so the case still prints standing on its closed end."""
    g = lane_geom(p); hw = case_dims(p)[1]; s = p.shift
    xa, xb = g["xa"] + s, g["xb"] + s
    yw, yo, z0, z1, zf = hw - 0.5, g["y_out"], g["z_p0"], g["z_p1"], g["z_fork"]
    h = zf - z1
    parts = [prism([(xa - (yo - yw), yw), (xb, yw), (xb, yo), (xa, yo)], "xy", z0, z1)]
    for ya, yb in ((g["y_in"], g["y_p0"]), (g["y_p1"], yo)):
        parts.append(prism([(xa, z1 - 0.01), (xb, z1 - 0.01), (xb, zf), (xa + h, zf)], "xz", ya, yb))
    return fuse(parts)


def cable_ribs(p):
    return fuse([r for r, c in cable_raceways(p)] + [cable_winders(p), cable_lane(p)])


def button_grooves(p):
    """Press-in grooves for the switch wires (slit on the face, 45 deg roofs on the horizontal runs). From each
    holder mouth up the sled's -y face, then one run along it below the Steckboard (under the right stand gusset
    it becomes a short tunnel for the B wires), then out along the gusset / column side to the board front."""
    hl, hw, hh, cz = case_dims(p)
    d, op = p.wire_diameter, p.wire_slit
    dep = 0.8 + d + 0.4
    yf = -(hw + p.sled_gap + p.sled_wall)
    y1, y2 = yf + 0.8, yf + dep
    G = holder_geom(p)
    xw = (G["xb0"] + G["x1"] - p.endstop_wall) / 2
    zlo = endstop_geom(p)[1] + p.holder_fit - 0.1
    b = board(p, "steck"); cp, gp = column_v(p, b, 1)
    R = rot(b["th"])
    col_bot = min(R.multVec(V(0, gp["v_lo"], 0)).z, R.multVec(V(0, gp["v_hi"], 0)).z)
    y_col = min(R.multVec(V(0, 0, n)).y for n in (gp["nb"], gp["nt"]))
    xo = gp["a_out"]
    z0 = col_bot + 1.0
    sb = z0 + 3 * (d + 0.2)
    sa = sb - op
    zr = sb - (dep - 0.8)
    x1, x2 = xo - 0.8, xo - dep
    xr, xs = xw + d + 0.2, xw + op / 2
    # slit at the top of each horizontal channel, 45 deg roof behind it: the lip below grows from the channel floor
    cuts = [prism([(y1, z0), (y2, z0), (y2, zr), (y1, sb)], "yz", -xr, xr),
            box(-xs, xs, yf - 0.1, y1 + 0.01, sa, sb),
            prism([(x1, z0), (x2, z0), (x2, zr), (x1, sb)], "xz", y_col - 1, y2),
            box(x1 - 0.01, xo + 0.1, y_col - 1, yf, sa, sb)]
    for sx in (1, -1):
        cuts += [box(sx * xw - (d + 0.2), sx * xw + (d + 0.2), y1, y2, zlo, z0 + 1),
                 box(sx * xw - op / 2, sx * xw + op / 2, yf - 0.1, y1 + 0.01, zlo, sb)]
    return fuse(cuts)


def cable_cuts(p):
    return fuse([c for r, c in cable_raceways(p)] + lane_cuts(p) + [button_grooves(p)])


BUILDERS = {
    "BayonetSlotsR": lambda p: twist_slots(p, 1), "BayonetSlotsL": lambda p: twist_slots(p, -1),
    "CapLugsR": lambda p: twist_lugs(p, 1), "CapLugsL": lambda p: twist_lugs(p, -1),
    "MainLatchCuts": main_latch_cuts, "MainLatchHooks": main_latch_hooks,
    "WSLatchBosses": ws_latch_bosses, "WSLatchCuts": ws_latch_cuts, "WSLatchHooks": ws_latch_hooks,
    "WebMain": web_main, "WebWS": web_ws, "WebSled": web_sled,
    "SledBlock": sled_block, "SledChannel": sled_channel, "SledRackSlot": sled_rack_slot, "WSGearClear": ws_gear_clear,
    "CaseOuter": case_outer, "CaseCavity": case_cavity, "CaseSnap": case_snap, "Rack": rack,
    "MainBore": main_bore, "WSBore": ws_bore, "WSHub": ws_hub,
    "ElectronicsTrays": fixed_trays,
    "PinionPass": pinion_pass,
    "SideExtR": lambda p: side_ext(p, 1), "SideExtL": lambda p: side_ext(p, -1),
    "ExtPocketR": lambda p: ext_pocket(p, 1), "ExtPocketL": lambda p: ext_pocket(p, -1),
    "ArmR": lambda p: arm(p, 1), "ArmL": lambda p: arm(p, -1),
    "EndstopCuts": endstop_cuts, "Striker": striker,
    "SwitchA": lambda p: switch_model(p, 1), "SwitchB": lambda p: switch_model(p, -1),
    "SwitchHolderA": lambda p: switch_holder(p, 1), "SwitchHolderB": lambda p: switch_holder(p, -1),
    "CableRibs": cable_ribs, "CableCuts": cable_cuts,
    "JointCollar": joint_collar, "JointLugs": joint_lugs, "JointBore": joint_bore, "JointSweep": joint_sweep,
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
