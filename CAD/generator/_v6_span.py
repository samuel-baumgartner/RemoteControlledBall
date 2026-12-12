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
    beyond the shoulder, M3 pilot in its end."""
    B = bay_geom(p)
    ys = gear_y0(p)
    w = p.ws_gear_width if not bevel(p) else p.ws_bevel_back + p.ws_bevel_face * 0.5
    ye = ys + w - 1.8
    s = fuse([d_section_cyl(p.ws_stub_radius, B["yo1"] - 1.0, ys), d_section_cyl(p.ws_key_radius, ys - 0.01, ye)])
    return s.cut(Part.makeCylinder(1.25, 10, V(0, ye - 10, 0), V(0, 1, 0)))


def fixed_gear_bore(p, y0, y1):
    """D bore for the stub key, closed by a front web with the M3 clearance hole."""
    f = 0.15
    return fuse([d_section_cyl(p.ws_key_radius, y0 - 1, y1 - 1.5, f),
                 Part.makeCylinder(1.7, 4, V(0, y1 - 2, 0), V(0, 1, 0))])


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
    """The gear the motor rolls round, pushed onto the stub's D key and held by an M3 screw. A: spur sun gear;
    A2: bevel gear. Prints back face down."""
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
        s.rotate(V(0, 0, 0), V(0, 1, 0), p.ws_gear_phase - pinion_self(p))
        s.translate(V(0, 0, -g["d"]))
    return ry(s, p.swing)


def ws_hub(p):
    """A: hub in front of the pinion teeth (more grip on the shaft). A2: the whole bevel pinion."""
    g = ws_geom(p)
    if bevel(p):
        return ry(bevel_pinion0(p), p.swing)
    s = Part.makeCylinder(p.ws_hub_radius, p.ws_hub_length + 0.2, V(0, g["gy1"] - 0.2, -g["d"]), V(0, 1, 0))
    return ry(s, p.swing)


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
    stub is rooted in it)."""
    f, w = p.battery_fit, p.bay_wall
    xb = p.battery_width / 2 + f
    y0, y1 = p.battery_y0 - f, p.battery_y0 + p.battery_height + f
    z0, z1 = p.battery_z0 - f, p.battery_z0 + p.battery_length + f
    return dict(f=f, w=w, xb=xb, xo=xb + w, y0=y0, y1=y1, z0=z0, z1=z1, yo0=y0 - w, yo1=y1 + p.ws_front_wall,
                zo0=z0 - 3.0, zo1=z1 + w)


def bay_box(p):
    B = bay_geom(p)
    return box(-B["xo"], B["xo"], B["yo0"], B["yo1"], B["zo0"], B["zo1"])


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


