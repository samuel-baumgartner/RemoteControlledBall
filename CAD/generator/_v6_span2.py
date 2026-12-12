# ---------------------------------------------------------------- cradle (turns with the motor on the stub)
def screw_points(p):
    """The motor face's four M3 holes (31 mm square) in the face plane, as (a, b) around the motor axis."""
    return [(sa * 15.5, sb * 15.5) for sa in (1, -1) for sb in (1, -1)]


def arm_outer0(p):
    """A: saddle on the motor's top face and side walls down to its axis, a face plate (screwed to the motor face,
    slotted below the boss so the motor goes in from below) and the hub tube on the stub along the top.
    A2: plate on the motor's top face (the face), side cheeks, and a hub with a web behind the fixed gear."""
    g = ws_geom(p)
    hi, ho, tp, rh, y0, y1 = g["hi"], g["ho"], g["tp"], g["rh"], g["y0"], g["y1"]
    if bevel(p):
        zf, dch = g["zf"], p.ws_cheek_depth
        plate = chamfer_edges(box(-ho, ho, y0, y1, zf, zf + tp), 4.5, "z")
        cheeks = [box(hi, ho, y0, y1, zf - dch, zf + 0.01), box(-ho, -hi, y0, y1, zf - dch, zf + 0.01)]
        yh1 = gear_y0(p) - 0.5
        hub = Part.makeCylinder(rh, yh1 - y0, V(0, y0, 0), V(0, 1, 0))
        web = box(-5.0, 5.0, y0, yh1, zf + tp - 0.01, 0)
        return fuse([plate] + cheeks + [hub, web])
    d, yf = g["d"], g["yf"]
    zt = -d + 21.15
    zb, k = -d - 21.15, 7.0
    saddle = box(-ho, ho, y0, yf + 0.01, zt, 0)
    sides = [box(hi, ho, y0, yf + 0.01, -d, zt + 0.01), box(-ho, -hi, y0, yf + 0.01, -d, zt + 0.01)]
    pts = [(-21.15 + k, zb), (21.15 - k, zb), (21.15, zb + k), (21.15, -d), (ho, -d), (ho, 0), (-ho, 0), (-ho, -d),
           (-21.15, -d), (-21.15, zb + k)]
    plate = prism(pts, "xz", yf, yf + tp)
    hub = Part.makeCylinder(rh, yf + tp - y0, V(0, y0, 0), V(0, 1, 0))
    return fuse([saddle] + sides + [plate, hub])


def arm_cavity0(p):
    """Motor (top face against the saddle / plate), boss hole, M3 clearance holes (the top two counterbored for
    the heads, clear of the fixed gear), hub bore."""
    g = ws_geom(p)
    hi, tp, y0, y1, rb = g["hi"], g["tp"], g["y0"], g["y1"], g["rb"]
    cav = []
    if bevel(p):
        yc, zf = g["yc"], g["zf"]
        cav += [box(-hi, hi, y0 - 1, y1 + 1, zf - 60, zf),
                Part.makeCylinder(11 + g["c"], tp + 2, V(0, yc, zf - 1), V(0, 0, 1))]
        cav += [Part.makeCylinder(p.arm_screw_clear / 2, tp + 2, V(a, yc + b, zf - 1), V(0, 0, 1)) for a, b in screw_points(p)]
        cav.append(Part.makeCylinder(rb, gear_y0(p) - y0 + 2, V(0, y0 - 1, 0), V(0, 1, 0)))
        return fuse(cav)
    d, yf = g["d"], g["yf"]
    cav += [box(-hi, hi, y0 - 1, yf, -d - 60, -d + 21.15),
            Part.makeCylinder(11 + g["c"], tp + 2, V(0, yf - 1, -d), V(0, 1, 0)),
            box(-11 - g["c"], 11 + g["c"], yf - 1, yf + tp + 1, -d - 40, -d)]
    for a, b in screw_points(p):
        cav.append(Part.makeCylinder(p.arm_screw_clear / 2, tp + 2, V(a, yf - 1, -d + b), V(0, 1, 0)))
        if b > 0:
            h = p.arm_screw_head_height + 0.4
            cav.append(Part.makeCylinder(p.arm_screw_head / 2 + 0.3, h + 1, V(a, yf + tp - h, -d + b), V(0, 1, 0)))
    cav.append(Part.makeCylinder(rb, yf + tp - y0 + 2, V(0, y0 - 1, 0), V(0, 1, 0)))
    return fuse(cav)


def case_outer(p):
    return ry(arm_outer0(p), p.swing)


def case_cavity(p):
    return ry(arm_cavity0(p), p.swing)


def case_snap(p):
    g = ws_geom(p)
    return ry(Part.makeSphere(0.01, V(0, g["y0"] + 2.0, -g["rh"] + 1.0)), p.swing)


def dummy(p):
    """Placeholder for a document object this layout doesn't use."""
    return Part.makeSphere(0.01, V(0, 0, 0))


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
    return fuse([arm_outer0(p), motor_model0(p), pinion_env0(p)])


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


def polar_sweep_faces(pts, origin, ap, an, dr=0.25):
    """Region covered by a section (boundary points pts in x-z) turned by up to +ap / -an about the y axis. In
    polar form: at each radius the section covers an angle range (from straight down, + towards +x) that the swing
    widens; where that closes the circle the region is a full ring. Returns faces at y = 0."""
    bins = {}
    for x, z in pts:
        i = int(math.hypot(x, z) / dr); f = math.atan2(x, -z)
        lo, hi = bins.get(i, (f, f))
        bins[i] = (min(lo, f), max(hi, f))
    if not bins:
        return []
    i_lo, imax = min(bins), max(bins)
    rng = {}
    for i in range(0 if origin else i_lo, imax + 1):
        near = [bins[j] for j in (i - 1, i, i + 1) if j in bins]
        if not near:
            rng[i] = "full" if origin and i < i_lo else None
            continue
        lo, hi = min(q[0] for q in near) - an, max(q[1] for q in near) + ap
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
            loop = arc(r0, lo0, hi0) + [xz((i + 1) * dr, rng[i][1]) for i in part]
            loop += arc((part[-1] + 1) * dr, hii, loi)[1:-1] + [xz((i + 1) * dr, rng[i][0]) for i in reversed(part)]
            shapes.append(Part.Face(Part.makePolygon(loop + [loop[0]])))
        f = shapes[0].fuse(shapes[1:]).removeSplitter() if len(shapes) > 1 else shapes[0]
        faces += f.Faces
    return faces


ARM_BAND = 4.0        # y length of the sweep's bands
_SWEEP_CACHE = {}


def arm_sweep(p):
    """Keep-out for the frame and caps: cradle, motor and pinion swept from -swing_max_neg to +swing_max (+1.5 deg
    both ends), grown by swing_gap, in 4 mm bands along y (each band uses the outline of its own slice)."""
    names = sorted(n for n in p._vs.PropertiesList if n.startswith(("arm_", "ws_", "swing", "coupler", "motor_")))
    key = tuple((n, str(getattr(p, n))) for n in names if n != "swing")
    if key in _SWEEP_CACHE:
        return _SWEEP_CACHE[key].copy()
    solid = arm_turning_solid(p)
    y0, y1 = solid.BoundBox.YMin, solid.BoundBox.YMax
    ap, an = math.radians(p.swing_max + 1.5), math.radians(swing_neg(p) + 1.5)
    g = p.swing_gap
    edges = [y0]
    while edges[-1] + ARM_BAND < y1 - 0.5:
        edges.append(edges[-1] + ARM_BAND)
    edges.append(y1)
    solids = []
    for k, (ya, yb) in enumerate(zip(edges[:-1], edges[1:])):
        pts, origin = arm_band_section(solid, max(y0, ya - g), min(y1, yb + g))
        e0 = ya - g if k == 0 else ya
        e1 = yb + g if k == len(edges) - 2 else yb
        for f in polar_sweep_faces(pts, origin, ap, an):
            solids.append(f.makeOffset2D(g, 0).translated(V(0, e0, 0)).extrude(V(0, e1 - e0, 0)))
    s = fuse(solids)
    if not s.Solids or s.Volume < max(x.Volume for x in solids):
        raise RuntimeError("arm sweep: band union failed")
    _SWEEP_CACHE.clear()
    _SWEEP_CACHE[key] = s
    return s.copy()


# ---------------------------------------------------------------- end stops (frame) and switches
def stop_matrix(p, sx):
    """End-stop frame of side sx (+1: the +swing_max limit, -1: -swing_max_neg): origin on the cradle's side face
    (x = sx*ho at swing 0, at z = ws_switch_z, y = ws_switch_y) where it lands at the limit; u towards the cradle,
    v along the face, w = +y."""
    g = ws_geom(p)
    th = math.radians(p.swing_max if sx > 0 else -swing_neg(p))
    h, zl = sx * g["ho"], p.ws_switch_z
    P = V(h * math.cos(th) - zl * math.sin(th), p.ws_switch_y, h * math.sin(th) + zl * math.cos(th))
    nx, nz = sx * math.cos(th), sx * math.sin(th)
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
    sf = p.switch_fit
    a, h, xb0, xb1, wb = switch_dims(p)
    U = -(xb0 - p.switch_bay - 1.2)
    vh = max(a + sf, wb) + 1.2
    wh = a + 1.5
    head = box(-U, 0, -vh, vh, -back, wh)
    top = wh + 1
    zf = -a - sf
    yl = p.switch_pin_pitch / 2 + p.switch_pin_thickness / 2 + p.switch_leg_clear
    rib = p.switch_rib / 2
    cuts = [box(xb0 - sf, xb1 + sf, -a - sf, a + sf, zf, top),
            Part.makeCylinder(p.switch_plunger_diameter / 2 + 0.3, -xb1 + 2, V(xb1 - 0.5, 0, 0), V(1, 0, 0)),
            box(xb0 - 0.01, xb0 + h / 2, -yl, yl, zf, top)]
    for s in (-1, 1):
        a0, a1 = sorted((s * rib, s * wb))
        cuts.append(box(xb0 - p.switch_bay, xb0 + 0.01, a0, a1, zf - switch_joint_drop(p), top))
    return head.cut(fuse(cuts))


SWITCH_TIE_Y = 22.5   # end-stop heads reach back to here (clear of the side motor pockets)


def switch_heads(p):
    """End-stop heads printed with the frame (fused after the sweep cut, so their faces stay exact): the cradle's
    side face lands flat on the stop face at the swing limit and presses the plunger by endstop_approach. The
    switch slides in from the front, legs towards the face's ends; the wires leave the bays to the front."""
    return fuse([_placed(switch_head_local(p, p.ws_switch_y - SWITCH_TIE_Y), stop_matrix(p, sx)) for sx in (1, -1)])


def switch_model(p, sx):
    return _placed(switch_local(p), stop_matrix(p, sx))


def striker(p):
    return back_plug(p)


