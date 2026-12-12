"""Parametric generator features for Ball_ringgear_v2.FCStd (static rack; the weight-shift motor rides on the
battery carriage).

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


# ---------------------------------------------------------------- twist locks
LUG_ANGLES = (0.0, 180.0, 270.0)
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
    return p.sled_top_z


def sled_block(p):
    hl, hw, hh, cz = case_dims(p)
    g = p.sled_gap; w = p.sled_wall; L = sled_half_len(p)
    s = box(-L, L, -(hw + g + w), hw + g + w, cz - hh - g - w, sled_top(p))
    if p.ws_tilt:
        r = p.ws_module * (p.ws_gear_teeth / 2 + 1) + 0.5
        xt = p.shift_max + p.endstop_overtravel + r
        s = s.cut(rx(box(-xt, xt, p.ws_gear_y - 0.5, p.ws_gear_y + p.ws_gear_width + 0.5, p.ws_axis_z - r, p.ws_axis_z + r),
                     -p.ws_tilt))
    return s


def sled_channel(p):
    """Channel for the case, plus the weight-shift gear's path beyond the rack ends (notches the side holder back
    walls at full travel)."""
    hl, hw, hh, cz = case_dims(p); g = p.sled_gap
    ch = box(-120, 120, -(hw + g), hw + g, cz - hh - g, cz + hh + g)
    r = p.ws_module * (p.ws_gear_teeth / 2 + 1) + 0.5
    xt = p.shift_max + p.endstop_overtravel + r
    ce = frame_refs(p)["cyl_end"]
    xr = min(p.ws_rack_teeth * math.pi * p.ws_module / 2, ce - 0.01)
    if xt <= xr:
        return ch
    xt = max(xt, ce + p.motor_back_wall + 0.1)  # through the back wall into the motor pocket, no thin skin
    y0, y1 = p.ws_gear_y - 0.5, p.ws_gear_y + p.ws_gear_width + p.ws_hub_length + 0.5
    return ch.fuse([rx(bx(sx * xr, sx * xt, y0, y1, p.ws_axis_z - r, p.ws_axis_z + r), -p.ws_tilt) for sx in (1, -1)])


def carriage_geom(p):
    hl, hw, hh, cz = case_dims(p)
    yf = p.ws_motor_face_y; c = p.motor_clearance; s = p.shift
    zt = cz + hh
    g = dict(x0=-hl + s, x1=hl + s, yp0=yf - p.motor_plate_thickness, yp1=yf,
             zb=zt - p.carriage_bridge_thickness, zt=zt,
             xi0=s - 21.15 - c, xi1=s + 21.15 + c, zi0=p.ws_axis_z - 21.15 - c, zi1=p.ws_axis_z + 21.15 + c,
             yi1=yf + 38 + c, yr1=yf + 28.6 - c)
    g["zr"] = min(g["zi1"] + p.motor_plate_thickness, p.side_winder_z - 5 - p.winder_radius - 1)
    g["yb"] = g["yi1"] + 3.5
    g["xt"] = s + 13.5
    g["xr"] = g["xt"] - p.latch_length - 3.5
    return g


def plate_face_y(p, y0, z):
    """World y of the tilted motor plate face (y0 before the tilt) at world height z."""
    a = math.radians(-p.ws_tilt)
    zl = (z - y0 * math.sin(a)) / math.cos(a)
    return y0 * math.cos(a) - zl * math.sin(a)


def motor_mount(p):
    """Pocket for the weight-shift motor, like the main motor holder: the motor slides in from +y along its shaft
    (the gear passes the round boss hole) and a latch finger in the floor snaps behind it. Front plate, floor, roof
    (ends in front of the connector) and two side walls, all motor_plate_thickness thick and only as wide as the
    motor; the side walls touch its flat sides over the full length. The pocket, motor, gear and rack are tilted down
    by ws_tilt about the axle; the flat bridge on the case top reaches through the sled wall slot to the plate, and
    whatever of the tilted pocket would enter the sled is cut off. With the carriage standing on its closed -x end
    the holder's -x face needs a support from the build plate, and the +x side wall bridges over the motor."""
    hw = case_dims(p)[1]; c = carriage_geom(p); t = p.motor_plate_thickness
    yp0, yp1, zb, zt = c["yp0"], c["yp1"], c["zb"], c["zt"]
    xi0, xi1, zi0, zi1, yi1, yr1, yb = c["xi0"], c["xi1"], c["zi0"], c["zi1"], c["yi1"], c["yr1"], c["yb"]
    xm0, xm1 = xi0 - t, xi1 + t
    f = p.motor_plate_fillet; zr = c["zr"]
    xt, h = c["xt"], p.latch_hook_depth
    pocket = [box(xm0, xm1, yp0, yp1, zb, zr),
              box(xm0, xm1, yp1 - 0.1, yb, zi0 - t, zi0),
              box(xm0, xm1, yp0, yr1, zi1, zr),
              box(xi1, xm1, yp1 - 0.1, yi1, zi0 - 0.01, zi1 + 0.01), box(xm0, xi0, yp1 - 0.1, yi1, zi0 - 0.01, zi1 + 0.01),
              prism([(yi1, zi0 - 0.05), (yi1, zi0 + h), (yb, zi0 - 0.05)], "yz", xt - p.latch_tongue_width + 0.5, xt - 0.5)]
    if not p.ws_tilt:
        pocket += [prism([(yp0 - f, zt - 0.01), (yp0 + 0.01, zt - 0.01), (yp0 + 0.01, zt + f)], "yz", xm0, xm1),
                   prism([(yp1 - 0.01, zt - 0.01), (yp1 + f, zt - 0.01), (yp1 - 0.01, zt + f)], "yz", xm0, xm1)]
    body = rx(fuse(pocket), -p.ws_tilt)
    yj = min(plate_face_y(p, yp1, zb), plate_face_y(p, yp1, zt))
    bridge = box(xm0, xm1, hw - 0.5, yj, zb, zt)
    if p.ws_tilt:
        F = frame_refs(p); g = p.sled_gap
        body = body.cut(box(-300, 300, -300, F["sled_y"] + g, -300, F["sled_top"] + g).cut(
            box(-301, 301, hw - 0.5, F["sled_y"] + g + 1, zb, zt)))
    return fuse([bridge, body])


def motor_mount_holes(p):
    """Boss hole (the gear on the shaft passes through it), the latch finger (a strip along the floor's back edge,
    rooted at -x and free at +x so it points up in print, tip gap roofed at 45 deg) and a roof groove the flared
    lips of the side winders pass through, during travel and when the carriage slides out through the -x end."""
    c = carriage_geom(p); s = p.shift; z = p.ws_axis_z; sl = p.latch_slit
    y0, y1 = c["yp0"] - 0.5, c["yp1"] + 0.5
    zf0, zf1 = c["zi0"] - p.motor_plate_thickness - 0.1, c["zi0"] + 0.1
    yb, xr, xt = c["yb"], c["xr"], c["xt"]
    ys1 = c["yi1"] - 2.5; ys0 = ys1 - sl
    tip = [(xt, ys0), (xt, yb + 0.1), (xt + sl + yb + 0.1 - ys0, yb + 0.1), (xt + sl, ys0)]
    R = frame_refs(p)["R"]; rw, fl = p.winder_radius, p.winder_flare
    yt = math.sqrt(R * R - (p.side_winder_z - 5 - rw) ** 2) + p.side_winder_height
    return fuse([rx(fuse([Part.makeCylinder(11 + p.motor_clearance + 0.2, y1 - y0, V(s, y0, z), V(0, 1, 0)),
                          box(xr, xt + sl, ys0, ys1, zf0, zf1),
                          prism(tip, "xy", zf0, zf1)]), -p.ws_tilt),
                 box(s - 100, s + 100, yt - 1, yt + fl + 2, c["zi1"], c["zr"] + 0.1)])


def carriage_winder(p):
    """Winder for the weight-shift motor cable on the pocket roof, centred on the motor just in front of its
    connector; rides with the carriage. Same round-ended stadium post as the side winders (straight part along x).
    yc keeps the lip clear of the connector's plug and puts the post beyond the flank winders' lips when the
    carriage slides out."""
    c = carriage_geom(p)
    s, L, h, zr = p.shift, 10.0, p.side_winder_height, c["zr"]
    yc = c["yr1"] - 8.3
    return rx(winder(p, "x", V(s, yc, 0), L, zr - 0.5, zr + h), -p.ws_tilt)


def case_outer(p):
    hl, hw, hh, cz = case_dims(p)
    return fuse([box(-hl + p.shift, hl + p.shift, -hw, hw, cz - hh, cz + hh), cable_carrier(p), motor_mount(p),
                 carriage_winder(p)])


def case_cavity(p):
    """Battery pocket: open at +x, with a flexible roof tongue and snap bump at the +x end; at -x a window with a
    case_wall wide rim that stops the battery, so it can be seen from both ends. Below the +x end the case is cut
    back to clear the right shell's internal ring gear by rotation_gap at the +x hard stop (the floor end is in
    that zone, which is why the snap tongue is in the roof)."""
    hl, hw, hh, cz = case_dims(p)
    s = p.shift
    bl, bw, bh, f = p.battery_length / 2, p.battery_width / 2, p.battery_height / 2, p.battery_fit
    rim = p.case_wall
    cav = box(-bl - f + s, 50 + s, -bw - f, bw + f, cz - bh - f, cz + bh + f).fuse(
        box(-hl - 1 + s, -bl - f + s + 0.1, -bw - f + rim, bw + f - rim, cz - bh - f + rim, cz + bh + f - rim))
    roof0 = cz + bh + f - 0.1; roof1 = cz + hh + 0.1
    tw = p.battery_tongue_width / 2; tl = p.battery_tongue_length; sl = 0.8
    x0 = bl + f - tl + s
    slits = [box(x0, 50 + s, tw, tw + sl, roof0, roof1), box(x0, 50 + s, -tw - sl, -tw, roof0, roof1)]
    rc = p.ring_pitch_radius - p.module_size - p.rotation_gap
    xr = p.ring_x - p.rotation_gap - (p.shift_max + p.endstop_overtravel) + s
    relief = box(xr, xr + 100, -150, 150, -150, 150).cut(Part.makeCylinder(rc, 102, V(xr - 1, 0, 0), V(1, 0, 0)))
    return fuse([cav, striker_pocket(p), motor_mount_holes(p), relief] + slits)


def case_snap(p):
    hl, hw, hh, cz = case_dims(p)
    s = p.shift
    bl, bh, f = p.battery_length / 2, p.battery_height / 2, p.battery_fit
    tw = p.battery_tongue_width / 2
    zr = cz + bh + f
    xf = bl + f + s
    return prism([(xf, zr + 0.1), (hl + s, zr + 0.1), (xf, zr - p.battery_snap)], "xz", -tw + 0.2, tw - 0.2)


def rack(p):
    """Static rack, teeth up, on a beam lying on the +y edge of the sled top; 45 deg gusset under the part that
    overhangs the sled wall (part of the printed frame). Tilted with the weight-shift motor (ws_tilt), which sinks
    it into the sled top."""
    m = p.ws_module; n = int(p.ws_rack_teeth); al = math.radians(20)
    pitch = math.pi * m
    zp = rack_pitch_z(p)
    top = sled_top(p); ys = frame_refs(p)["sled_y"]
    y0, y1 = p.ws_gear_y, p.ws_gear_y + p.ws_gear_width
    bl = p.gear_backlash / (2 * math.cos(al))
    tp = pitch / 2 - bl
    add, ded = m, 1.25 * m
    L = n * pitch / 2
    pts = [(-L, top - 0.1), (-L, zp - ded)]
    for i in range(n):
        xc = -L + (i + 0.5) * pitch
        pts += [(xc - tp / 2 - ded * math.tan(al), zp - ded), (xc - tp / 2 + add * math.tan(al), zp + add),
                (xc + tp / 2 - add * math.tan(al), zp + add), (xc + tp / 2 + ded * math.tan(al), zp - ded)]
    pts += [(L, zp - ded), (L, top - 0.1)]
    return rx(fuse([prism(pts, "xz", y0, y1), box(-L, L, ys - p.sled_wall, y1, top - 0.1, zp - ded),
                    prism([(ys - 0.1, top), (y1, top), (ys - 0.1, top - (y1 - ys + 0.1))], "yz", -L, L)]), -p.ws_tilt)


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
    xb = p.side_stepper_position + 61.5 + 0.5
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


def column_v(p, b, sg):
    """Upright column holding one board end in a groove (PCB edge, or the breadboard's whole thickness); top part
    is a flexing finger with a snap hook."""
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
    sy, sb = -F["sled_y"] + 0.15, F["sled_bot"] + 0.4
    # gusset underside at 45 deg (or steeper) from the sled block's bottom edge; below it the columns are chamfered
    zf = max(z_bot, sb + (sy - y_front))
    outer = [(gm["a_out"], u0 - bf), (u1 + bf, gp["a_out"])]
    for xa, xb in outer:
        xa, xb = min(xa, xb), max(xa, xb)
        parts.append(prism([(sy, sb), (y_front, zf), (y_front, z_bot + 14), (sy, z_bot + 14)], "yz", xa, xb))
    zt = z_bot + 1.5
    if zf > z_bot:
        toe = [(sy, sb), (sy - (zt - sb), zt), (sy, zt)]
    else:
        toe = [(sy, sb), (y_front, z_bot), (y_front, zt), (sy, zt)]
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
    stand = fuse(parts)
    if zf > z_bot:
        chamfer = prism([(sy, sb), (y_front - 1.0, zf + 1.0), (y_front - 1.0, sb - 5.0), (sy, sb - 5.0)], "yz",
                        min(gm["a_out"], gp["a_out"]) - 1.0, max(gm["a_out"], gp["a_out"]) + 1.0)
        stand = stand.cut(chamfer)
    return stand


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
    return fuse([cnc_stand(p), steck_stand(p), stepdown_stand(p)])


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


def esp_adapter(p):
    """Slab that slides into the Steckboard stand like the breadboard (same grip thickness at the gripped ends,
    thin web between). The ESP rests on its four corners (mounting holes, no parts), its bottom end tucks under a
    rigid lip and its top end clicks under two snap fingers either side of the USB socket. Everything in front of
    the slab stays inside the stand's front lips so it slides in from the top."""
    b = board(p, "steck")
    u0, u1, v0, v1 = ends(b)
    n0, n1 = pcb_n(p, b)
    uc, hw, ve0, ve1, e0, e1 = esp_geom(p)
    f, bf, sn = p.pcb_groove_fit, p.board_fit, p.board_snap_height
    hu = (u1 - u0) / 2
    so = hw + bf
    wo = min(so + 1.2, hu - p.pcb_groove_depth - 0.3)
    lip0, lip1 = e1 + f, e1 + f + 1.5
    fv0, fv1 = ve1 + bf, ve1 + bf + 1.0
    hook_top = lip0 + 0.4 + sn + bf
    parts = [box(u0, u1, v0, v1, n0, n0 + ESP_WEB)]
    for sg in (-1, 1):
        a, c = sorted((uc + sg * (hu - 2.4), uc + sg * hu))
        parts.append(box(a, c, v0, v1, n0, n1))
        a, c = sorted((uc + sg * so, uc + sg * wo))
        parts += [box(a, c, ve0 - bf - 2.0, ve0 + 6, n0, e1 + 0.5), box(a, c, ve1 - 6, ve1, n0, e1 + 0.5)]
        a, c = sorted((uc + sg * 12.5, uc + sg * so))
        parts += [box(a, c, ve0, ve0 + 3.5, n0, e0), box(a, c, ve1 - 3.5, ve1, n0, e0)]
        a, c = sorted((uc + sg * 7.0, uc + sg * hw))
        parts += [box(a, c, fv0, fv1, n0, hook_top + 0.6),
                  prism([(fv0 + 0.01, lip0), (ve1 - sn, lip0), (ve1 - sn, lip0 + 0.4), (fv0 + 0.01, hook_top)], "yz", a, c)]
    parts += [box(uc - wo, uc + wo, ve0 - bf - 2.0, ve0 - bf, n0, lip1),
              box(uc - so, uc + so, ve0 - bf - 0.01, ve0 + 1.0, lip0, lip1)]
    cuts = [box(uc - 9, uc + 9, ve0 - bf - 1.0, ve0 + 0.01, n0 + ESP_WEB, e0 - f),
            box(uc - (hu - 2.4) + 0.01, uc + (hu - 2.4) - 0.01, fv1, v1 + 1, n0 - 1, n0 + ESP_WEB + 0.01),
            box(uc - 6.5, uc + 6.5, fv0, v1 + 1, n0 - 1, n0 + ESP_WEB + 0.01)]
    return placed(fuse(parts).cut(fuse(cuts)), b["th"])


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
    """Stepper cables: from the winders up the outer faces of the CNC stand walls to the board edge. Carriage
    bundle (battery + weight-shift motor): riser on the right side holder's +y flank, outside the plate's travel."""
    F = frame_refs(p)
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
    xr, yr, z0, z1 = bundle_riser(p)
    rib, cut = raceway(p, "quad", V(xr, yr, z0), V(xr, yr, z1), Y, Y, bottom="taper")
    # filler back to the holder cylinder, 45 deg underside
    ri = raceway_size(p, "quad")[0]; ro = ri + p.raceway_wall * math.sqrt(2)
    Rc = F["R"]; yb = yr - ri - p.raceway_floor - 0.2
    ycyl = lambda z: math.sqrt(Rc * Rc - z * z) - 0.5
    zb = -Rc / math.sqrt(2)
    fill = prism([(yb, z1), (ycyl(z1), z1), (ycyl(zb), zb), (yb, zb + yb - ycyl(zb))], "yz", xr - ro, xr + ro)
    R.append((rib.fuse(fill), cut))
    return R


def bundle_riser(p):
    """Riser x (clear of the carriage plate at full overtravel, and ending before the holder end where the side cap
    sits), chamber y (just outside the side motor's connector slit), bottom z (lowest point where the 45 deg filler
    under the bottom wedge still starts on the cylinder) and top z."""
    ri = raceway_size(p, "quad")[0]
    ro = ri + p.raceway_wall * math.sqrt(2)
    x_plate = case_dims(p)[0] + p.shift_max + p.endstop_overtravel
    xr = min(x_plate + 1.2 + ro, holder_end(p) - 0.3 - ro)
    return xr, p.side_holder_radius + 1.75 + ri, -2.0, 21.0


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
    """Side-motor winders mirrored on the holder flanks (the right one also takes the carriage bundle), main on the
    main-motor holder roof beside the release tongue."""
    F = frame_refs(p)
    return fuse([flank_winder(p, 1), flank_winder(p, -1),
                 rx(winder(p, "y", V(27, -53, 0), 20, F["main_top"] - 1, F["main_top"] + p.main_winder_height), p.main_tilt)])


def lane_geom(p):
    """Rolling loop for the carriage bundle (2 battery wires + 4 weight-shift motor wires lying side by side) in a
    lane on the +y side of the sled block: the lower strand lies on the lane floor (fixed, leaves through a notch at
    lane_exit_x), the upper strand runs through a fork hanging from the carriage bridge; the loop rolls along with
    half the carriage travel."""
    F = frame_refs(p); d = p.wire_diameter
    y0 = F["sled_y"]; pr = 1.2
    g = dict(y0=y0, y_in=y0 + 0.55)
    g["y_p0"] = g["y_in"] + pr
    g["y_p1"] = g["y_p0"] + 2 * d + 4 * p.stepper_wire_diameter - 0.1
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
    return fuse([box(x0, x1, y0 - 0.3, yw, zb, zf), box(x0, x1, yl, yw, zb, zf + d + 1.5)])


def lane_cuts(p):
    """Full-length slot in the sled's +y wall for the carriage bridge, exit notch for the fixed strand."""
    g = lane_geom(p); d = p.wire_diameter; c = carriage_geom(p); sg = p.sled_gap
    xe = p.lane_exit_x
    return [box(-130, 130, g["y0"] - p.sled_wall - 0.1, g["y0"] + 0.1, c["zb"] - sg, c["zt"] + sg),
            box(xe - 3, xe + 3, g["y_lane"] - 0.1, g["y_wall"] + 0.1, g["z_floor"], g["z_floor"] + d + 1.6)]


def cable_carrier(p):
    """Fork hanging from the carriage bridge into the loop lane: the upper strand is threaded through the tunnel
    between its prongs. The -x side rises at 45 deg into the bridge, so the carriage prints on its closed end."""
    g = lane_geom(p); s = p.shift; c = carriage_geom(p)
    xa, xb = g["xa"] + s, g["xb"] + s
    z0, z1, top = g["z_p0"], g["z_p1"], c["zb"] + 0.1
    h = top - z0
    fork = prism([(xa, z0), (xb, z0), (xb, top), (xa - h, top)], "xz", g["y_in"], g["y_out"])
    fork = fork.cut(box(xa - h - 1, xb + 1, g["y_p0"], g["y_p1"], z1, top + 1))
    if p.ws_tilt:
        # stays under the tilted pocket floor
        fork = fork.common(rx(box(-300, 300, -300, 300, -300, c["zi0"] - p.motor_plate_thickness + 0.3), -p.ws_tilt))
    return fork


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
    "MainLatchCuts": lambda p: rx(main_latch_cuts(p), p.main_tilt),
    "MainLatchHooks": lambda p: rx(main_latch_hooks(p), p.main_tilt),
    "WebMain": lambda p: rx(web_main(p), p.main_tilt), "WebSled": web_sled,
    "SledBlock": sled_block, "SledChannel": sled_channel,
    "CaseOuter": case_outer, "CaseCavity": case_cavity, "CaseSnap": case_snap, "Rack": rack,
    "MainBore": main_bore, "WSBore": ws_bore, "WSHub": ws_hub,
    "ElectronicsTrays": fixed_trays,
    "PinionPass": lambda p: rx(pinion_pass(p), p.main_tilt),
    "SideExtR": lambda p: side_ext(p, 1), "SideExtL": lambda p: side_ext(p, -1),
    "ExtPocketR": lambda p: ext_pocket(p, 1), "ExtPocketL": lambda p: ext_pocket(p, -1),
    "ArmR": lambda p: arm(p, 1), "ArmL": lambda p: arm(p, -1),
    "EndstopCuts": endstop_cuts, "Striker": striker,
    "SwitchA": lambda p: switch_model(p, 1), "SwitchB": lambda p: switch_model(p, -1),
    "SwitchHolderA": lambda p: switch_holder(p, 1), "SwitchHolderB": lambda p: switch_holder(p, -1),
    "CableRibs": cable_ribs, "CableCuts": cable_cuts,
    "JointCollar": joint_collar, "JointLugs": joint_lugs, "JointBore": joint_bore, "JointSweep": joint_sweep,
    "EspBoard": esp_board, "EspAdapter": esp_adapter,
    "PoleAdapterR": lambda p: pole_adapter(p, 1), "PoleAdapterL": lambda p: pole_adapter(p, -1),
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
