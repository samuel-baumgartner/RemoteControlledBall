"""Build and check the Ø220 packaging layout. Dimensions are in mm, masses in g."""
import itertools
import json
import math
import struct
from pathlib import Path
from zipfile import ZipFile

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
SOURCE = next((ROOT / "outputs/solidcraft-220-independent/full-assembly").glob("*R6*.sc"))
PARTS = []
ANGLE_LIMIT = 90
ANGLE_STEP = 0.5
DESIGN_NAME = "O220-Symmetric-Layout-30-Side-Coins.cached.sc"
COINS_PER_SIDE = 15
COIN_RADIUS = 9.575
COIN_THICKNESS = 1.45
COIN_MASS = 3
CAGE_RADIUS = 11.2
CAGE_BORE_RADIUS = 9.75
CAGE_END = 1.2
CAGE_LENGTH = COINS_PER_SIDE * COIN_THICKNESS + 2*CAGE_END + 0.45
CAGE_OPEN_END_Y = CAGE_LENGTH / 2 - CAGE_END
CARRIER_Y = -0.5
COIN_X = 36.8
COIN_Z = -55.9
MOTION_CLEARANCE = 3.0


def pellet_mass(radius, length):
    """Nominal grams for a solid PETG cylinder."""
    return math.pi * radius**2 * length * 0.00127


def part(name, group, center, size, mass=0, axis=None, radius=None, moves=False):
    PARTS.append(dict(name=name, group=group, center=center, size=size, mass=mass,
                      axis=axis, radius=radius, moves=moves))


# Stationary motor bays leave the moving shaft a lane through the front bay.
part("Main motor", "main", [0, 48.5, -18.9], [42, 42, 42], 280)
part("Main shaft", "main", [31.5, 48.5, -18.9], [21, 5, 5], axis=0, radius=2.5)
part("Main rear plug reserve", "main", [-13, 52.75, -41.9], [12, 12, 4])
for sign, side in [(-1, "L"), (1, "R")]:
    part(f"Shoulder {side}", "shoulder", [sign*26.5, 44.75, 27], [42, 42.4, 42.4], 280)
    part(f"Shoulder {side} shaft", "shoulder", [sign*58, 44.75, 27], [21, 5, 5],
         axis=0, radius=2.5)
    part(f"Shoulder {side} plug reserve", "shoulder", [sign*35, 62.75, 2.8], [12, 8, 6])
    for role, y, z, plug_z in [("Pitch", -48.25, -4.5, 12.5), ("Hand", -46, -48.5, -60)]:
        part(f"{role} {side}", role.lower(), [sign*18, y, z], [34, 42.5, 42.5], 220)
        part(f"{role} {side} shaft", role.lower(), [sign*45.5, y, z], [21, 5.1, 5.1],
             axis=0, radius=2.55)
        part(f"{role} {side} plug reserve", role.lower(), [sign*18, y-24, plug_z],
             [12, 5.5, 12])
    part(f"Home switch {side}", "electronics", [sign*13, 17.8, 33.3], [7.1, 6, 6.7], 2)

part("Battery", "battery", [0, -79.5, -15.6], [75, 17.5, 30], 80)
part("XT60 pair", "battery", [0, -77.25, -39.5], [42, 17, 9], 15)
part("Driver board 1", "electronics", [0, -6.5, 57], [69, 10, 54], 32)
part("Driver board 2", "electronics", [0, 6.5, 57], [69, 10, 54], 32)
part("Steck controller", "electronics", [0, 56, -59.6], [63, 14.6, 25.4], 13)
part("Step-down and plug reserve", "electronics", [0, 75, -47], [33, 18, 8], 15)
for sign, side in [(-1, "L"), (1, "R")]:
    part(f"Upper frame rail {side}", "frame", [sign*50, -0.5, 56], [5, 51, 8], 4)
for end, frame_y, seat_y, seat_depth in [("rear", -25.15, -24.15, 2.8), ("front", 24.1, 21.5, 1.6)]:
    part(f"Frame bridge {end}", "frame", [0, frame_y, 56], [100, 1.6, 8], 8)
    part(f"Pivot drop mount {end}", "frame", [0, frame_y, 27], [8, 1.2, 58], 6.8)
    part(f"Pivot bearing seat {end}", "pivot", [0, seat_y, 0], [16, seat_depth, 16],
         3, axis=1, radius=8)
part("Pivot bearing neck front", "pivot", [0, 23.05, 0], [11, 2.7, 11], 0.3, axis=1, radius=5.5)
part("Pivot shaft", "pivot", [0, 0, 0], [5, 51.6, 5], 7, axis=1, radius=2.5)

# The offset motor, its shaft and its connector envelope orbit with the coins.
part("Weight-shift motor", "carrier", [0, CARRIER_Y, -50.95], [44, 42, 44], 280, moves=True)
part("Weight-shift motor shaft", "carrier", [0, CARRIER_Y+31.5, -50.95], [5, 21, 5],
     3, axis=1, radius=2.5, moves=True)
part("Weight-shift plug reserve", "carrier", [0, CARRIER_Y-16, -24.45], [21, 10, 9], moves=True)
part("Carrier saddle", "carrier", [0, 0, -7.8], [52, 18, 4], 8, moves=True)
cage_mass = pellet_mass(CAGE_RADIUS, CAGE_LENGTH - CAGE_END) - pellet_mass(
    CAGE_BORE_RADIUS, 2 * CAGE_OPEN_END_Y)
for sign, side in [(-1, "L"), (1, "R")]:
    part(f"Carrier cheek {side}", "carrier", [sign*24, CARRIER_Y, -33.5], [4, 42, 55], 7.4, moves=True)
    part(f"Coin cage {side}", "carrier", [sign*COIN_X, CARRIER_Y-CAGE_END/2, COIN_Z],
         [2*CAGE_RADIUS, CAGE_LENGTH-CAGE_END, 2*CAGE_RADIUS], cage_mass,
         axis=1, radius=CAGE_RADIUS, moves=True)
    part(f"Coin cap {side}", "carrier", [sign*COIN_X, CARRIER_Y+CAGE_OPEN_END_Y+CAGE_END/2, COIN_Z],
         [2*CAGE_RADIUS, CAGE_END, 2*CAGE_RADIUS], pellet_mass(CAGE_RADIUS, CAGE_END),
         axis=1, radius=CAGE_RADIUS, moves=True)
    part(f"{COINS_PER_SIDE}-coin stack {side}", "coins", [sign*COIN_X, CARRIER_Y, COIN_Z],
         [2*COIN_RADIUS, COINS_PER_SIDE*COIN_THICKNESS, 2*COIN_RADIUS],
         COINS_PER_SIDE*COIN_MASS, axis=1, radius=COIN_RADIUS, moves=True)
part("Carrier hub", "carrier", [0, 0, 0], [16, 10, 16], 4, axis=1, radius=8, moves=True)

# Mass-only provisions stay at the estimated location of their future hardware.
ALLOWANCE = [
    ("Both symmetric shell halves (prior mass estimate)", 422, [0, 0, 0]),
    ("Stationary mounts and fasteners", 105, [0, 0, -2]),
    ("Mirrored elbow output hardware", 200, [0, 0, 0]),
    ("Stationary harness", 25, [0, 0, 0]),
]


def bounds(p):
    c, s = np.array(p["center"]), np.array(p["size"])
    return c-s/2, c+s/2


def shell_meshes():
    with ZipFile(SOURCE) as archive:
        doc = json.loads(archive.read("document.json"))
        for f in doc["features"]:
            for body in f.get("meshes", []):
                if body["name"] not in {"InstalledPiece291", "InstalledPiece292"}:
                    continue
                b = archive.read(body["mesh_blob"])
                magic, n, n_indices = struct.unpack_from("<8sQQ", b)
                assert magic == b"SCMESH01" and len(b) == 24+8*n+4*n_indices
                vertices = np.frombuffer(b, "<f8", n, 24).reshape(-1, 3)
                indices = np.frombuffer(b, "<u4", n_indices, 24+8*n).reshape(-1, 3)
                yield vertices[indices]


def nearest_radius(start, delta, lower=0, upper=1):
    squared = np.square(delta).sum(axis=-1)
    t = -(start*delta).sum(axis=-1) / np.where(squared > 0, squared, 1)
    return np.linalg.norm(start+np.clip(t, lower, upper)[..., None]*delta, axis=-1)


def cross_2d(a, b):
    return a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]


def shell_profile():
    """Minimum radial coordinates of shell triangles clipped to 0.25 mm X slabs."""
    triangles = np.concatenate(list(shell_meshes()))
    x_min, x_max = triangles[:, :, 0].min(1), triangles[:, :, 0].max(1)
    edges = np.roll(triangles, -1, axis=1)-triangles
    slabs = np.arange(-100, 100, 0.25)
    radii = []
    for left in slabs:
        right = left+0.25
        relevant = (x_min <= right) & (x_max >= left)
        tri, edge = triangles[relevant], edges[relevant]
        x, dx = tri[:, :, 0], edge[:, :, 0]
        start, delta = tri[:, :, 1:], edge[:, :, 1:]
        parallel = abs(dx) < 1e-12
        divisor = np.where(parallel, 1, dx)
        t_left, t_right = (left-x)/divisor, (right-x)/divisor
        lo = np.where(parallel, 0, np.maximum(0, np.minimum(t_left, t_right)))
        hi = np.where(parallel, 1, np.minimum(1, np.maximum(t_left, t_right)))
        valid = (lo <= hi) & (~parallel | ((x >= left) & (x <= right)))
        radius = np.where(valid, nearest_radius(start, delta, lo, hi), np.inf).min(initial=np.inf)

        # Minima can also occur on the two new edges cut by the slab.
        for fraction in (t_left, t_right):
            points = start+fraction[:, :, None]*delta
            intersects = ~parallel & (fraction >= 0) & (fraction <= 1)
            for i, j in ((0, 1), (1, 2), (2, 0)):
                p1, p2 = points[:, i], points[:, j]
                candidates = np.where(intersects[:, i] & intersects[:, j],
                                      nearest_radius(p1, p2-p1), np.inf)
                radius = min(radius, candidates.min(initial=np.inf))

        # Projection can enclose the YZ origin, in which case an interior point is closest.
        p0, p1, p2 = start.transpose(1, 0, 2)
        u_edge, v_edge = p1-p0, p2-p0
        area = cross_2d(u_edge, v_edge)
        divisor_area = np.where(abs(area) > 1e-20, area, np.inf)
        u = cross_2d(-p0, v_edge)/divisor_area
        v = cross_2d(u_edge, -p0)/divisor_area
        x_axis = x[:, 0]+u*(x[:, 1]-x[:, 0])+v*(x[:, 2]-x[:, 0])
        hits_axis = (abs(area) > 1e-20) & (u >= 0) & (v >= 0) & (u+v <= 1)
        radii.append(0 if np.any(hits_axis & (x_axis >= left) & (x_axis <= right)) else radius)
    return slabs, np.array(radii)


def shell_with_clearance(slabs, radii):
    """Move the boundary inward by the spatial clearance, including nearby X sections."""
    reach = MOTION_CLEARANCE + 0.12
    dx = np.maximum(0, abs(slabs[:, None]-slabs)-0.25)
    radial_reach = np.sqrt(np.maximum(0, reach**2-dx**2))
    return np.where(dx <= reach, radii[None, :]-radial_reach, np.inf).min(axis=1)


def sweep_bound():
    moving = [p for p in PARTS if p["moves"]]
    radial = max(math.hypot(*np.maximum(np.abs(bounds(p)[0]), np.abs(bounds(p)[1]))[[0, 2]])
                 for p in moving)
    return radial, max(p["size"][1]/2 for p in moving)


def sweep_boxes(p, angles):
    """Axis-aligned bounds covering each 0.5° interval, including its endpoints."""
    c, s = np.cos(angles), np.sin(angles)
    rotation = np.zeros((len(angles), 3, 3))
    rotation[:, 0, 0] = rotation[:, 2, 2] = c
    rotation[:, 0, 2] = s
    rotation[:, 2, 0] = -s
    rotation[:, 1, 1] = 1
    center = rotation @ p["center"]
    half = np.broadcast_to(np.array(p["size"])/2, center.shape)
    if p["axis"] != 1:
        half = np.abs(rotation) @ (np.array(p["size"])/2)
    lo, hi = bounds(p)
    radius = np.linalg.norm(np.maximum(abs(lo), abs(hi))[[0, 2]])
    # Point travel from a bin midpoint is at most radius times the half-angle in radians.
    padding = math.radians(ANGLE_STEP/2)*radius*np.array([1, 0, 1])
    corners_xz = np.array([[-1,-1], [1,-1], [1,1], [-1,1]])*np.array(p["size"])[[0,2]]/2
    corners_xz = corners_xz+np.array(p["center"])[[0,2]]
    polygon = corners_xz @ rotation[:, [0,2], :][:, :, [0,2]].transpose(0,2,1)
    return center-half-padding, center+half+padding, polygon, padding[0]


def shell_sweep_gap(polygon, y_extent, pad, slabs, shell_radius, circle_radius=None):
    """Clip each midpoint rectangle to the shell slabs enlarged by motion padding."""
    left, right = slabs[None, :] - pad, slabs[None, :] + 0.25 + pad
    if circle_radius is not None:
        cx, cz = polygon.mean(axis=1).T[:, :, None]
        dx = np.maximum(0, np.maximum(left-cx, cx-right))
        occupied = dx <= circle_radius
        zmax = abs(cz)+np.sqrt(np.maximum(0, circle_radius**2-dx*dx))
        margin = shell_radius[None, :] - np.hypot(y_extent, zmax+pad) - 0.12
        return np.where(occupied, margin, np.inf).min(axis=1)
    zmax = np.full((len(polygon), len(slabs)), -np.inf)
    for a, b in zip(polygon.transpose(1,0,2), np.roll(polygon, -1, axis=1).transpose(1,0,2)):
        x0, z0 = a.T[:, :, None]
        x1, z1 = b.T[:, :, None]
        zmax = np.maximum(zmax, np.where((x0 >= left) & (x0 <= right), abs(z0), -np.inf))
        for x in (left, right):
            t = (x-x0)/np.where(abs(x1-x0) > 1e-12, x1-x0, np.inf)
            valid = (t >= 0) & (t <= 1) & (abs(x1-x0) > 1e-12)
            zmax = np.maximum(zmax, np.where(valid, abs(z0+t*(z1-z0)), -np.inf))
    occupied = np.isfinite(zmax)
    margin = shell_radius[None, :] - np.hypot(y_extent, np.where(occupied, zmax+pad, 0)) - 0.12
    return np.where(occupied, margin, np.inf).min(axis=1)


def box_gap(lo_a, hi_a, lo_b, hi_b):
    sep = np.maximum(lo_a-hi_b, lo_b-hi_a)
    return np.where((sep > 0).any(axis=-1), np.linalg.norm(np.maximum(sep, 0), axis=-1),
                    sep.max(axis=-1))


def separated_gap(radial, axial):
    return np.where(np.maximum(radial, axial) > 0, np.hypot(np.maximum(0, radial),
                    np.maximum(0, axial)), np.maximum(radial, axial))


def cylinder_to_bounds(center, radius, half_length, lo, hi):
    c = np.asarray(center)
    outside = np.maximum(0, np.maximum(lo-c, c-hi))
    radial = np.linalg.norm(outside[..., [0, 2]], axis=-1) - radius
    return separated_gap(radial, outside[..., 1]-half_length)


def cylinder_axis_y_gap(cylinder, box):
    """Distance bound from a Y-aligned cylinder to a box in the same rigid assembly."""
    return float(cylinder_to_bounds(cylinder["center"], cylinder["radius"],
                                   cylinder["size"][1]/2, *bounds(box)))


def forward_performance(mass_kg, shell_mass_kg, neutral_com_mm):
    """Quasi-steady low-speed model from sim/fix_o220_balance.py, steering centred."""
    radius = 0.110
    gear_ratio = 3.0
    gear_efficiency = 0.8
    rolling_force = 0.25
    rotor_inertia = 5.4e-6
    span = mass_kg * math.hypot(*neutral_com_mm[1:]) / 1000
    effective_mass = mass_kg + 2 * shell_mass_kg / 3 + rotor_inertia * gear_ratio**2 / radius**2
    resistance_torque = rolling_force * radius
    gravity_torque = 9.81 * span

    # The default pitch threshold is 90° in firmware/config.h.
    accel_at_90 = (gravity_torque - resistance_torque) / (effective_mass * radius)
    motor_torque_model = 0.43 * min(11.1 / 2.25, 0.7071 * 1.5) / 1.7
    motor_limit = (gear_efficiency * gear_ratio * motor_torque_model - resistance_torque) / (
        effective_mass * radius)
    traction_limit = 0.5 * 9.81 - rolling_force / mass_kg
    return dict(
        peak_m_s2=max(0.0, min(accel_at_90, motor_limit, traction_limit)),
        pitch_limit_deg=90, rolling_force_n=rolling_force, gear_ratio=gear_ratio,
        gear_efficiency=gear_efficiency, com_from_roll_axis_mm=span / mass_kg * 1000,
        restoring_torque_nm=gravity_torque, modeled_motor_limit_m_s2=motor_limit,
    )


def check():
    radial, half_y = sweep_bound()
    slabs, shell_radius = shell_profile()

    protected_shell = shell_with_clearance(slabs, shell_radius)
    shell_clearance_witnesses = []

    def shell_gap(x_lo, x_hi, rho, profile):
        relevant = (slabs <= x_hi) & (slabs+0.25 >= x_lo)
        return float(profile[relevant].min()) - rho - 0.12

    fixed = [p for p in PARTS if not p["moves"]]
    moving = [p for p in PARTS if p["moves"]]
    sample_degrees = np.arange(-ANGLE_LIMIT+ANGLE_STEP/2, ANGLE_LIMIT, ANGLE_STEP)
    swept = [(p, *sweep_boxes(p, np.radians(sample_degrees))) for p in moving]
    static, shell, sweep = [], [], []
    moving_shell = []
    for p, lo, hi, polygon, pad in swept:
        circle_radius = p["radius"] if p["axis"] == 1 else None
        clearance = shell_sweep_gap(polygon, max(abs(lo[0,1]), abs(hi[0,1])), pad,
                                    slabs, shell_radius, circle_radius)
        protected = shell_sweep_gap(polygon, max(abs(lo[0,1]), abs(hi[0,1])), pad,
                                    slabs, protected_shell, circle_radius)
        shell_clearance_witnesses.append((float(protected.min()), p["name"]))
        i = clearance.argmin()
        moving_shell.append((float(clearance[i]), p["name"], float(sample_degrees[i])))
    for p in fixed:
        lo, hi = bounds(p)
        extent = np.maximum(abs(lo), abs(hi))
        rho = math.hypot(extent[1], extent[2])
        if p["axis"] == 0:
            rho = math.hypot(*p["center"][1:])+p["radius"]
        shell.append((shell_gap(lo[0], hi[0], rho, shell_radius), p["name"]))
        shell_clearance_witnesses.append((shell_gap(lo[0], hi[0], rho, protected_shell), p["name"]))
        for q, lo_move, hi_move, _, pad in swept:
            if p["axis"] == 1 and p["center"][0] == p["center"][2] == 0:
                if p["name"] == "Pivot shaft" and q["name"] == "Carrier hub":
                    continue
                distance = np.full(len(sample_degrees), cylinder_axis_y_gap(p, q))
            elif q["axis"] == 1:
                center = (lo_move + hi_move)/2
                distance = cylinder_to_bounds(center, q["radius"]+pad, q["size"][1]/2, lo, hi)
            else:
                distance = box_gap(lo, hi, lo_move, hi_move)
            i = distance.argmin()
            sweep.append((float(distance[i]), p["name"], q["name"], float(sample_degrees[i])))

    joins = {
        frozenset((f"Pivot bearing seat {end}", f"Pivot drop mount {end}"))
        for end in ("front", "rear")
    } | {frozenset(("Pivot shaft", name))
         for name in ("Pivot drop mount front", "Pivot drop mount rear",
                      "Pivot bearing seat front", "Pivot bearing seat rear", "Pivot bearing neck front")}
    joins.update(frozenset(("Pivot bearing neck front", name))
                 for name in ("Pivot bearing seat front", "Pivot drop mount front"))
    for a, b in itertools.combinations(fixed, 2):
        names = (a["name"], b["name"])
        if frozenset(names) in joins or a["group"] == b["group"] == "frame":
            continue
        lo_a, hi_a = bounds(a)
        lo_b, hi_b = bounds(b)
        if a["axis"] == 1:
            distance = cylinder_axis_y_gap(a, b)
        elif b["axis"] == 1:
            distance = cylinder_axis_y_gap(b, a)
        else:
            distance = float(box_gap(lo_a, hi_a, lo_b, hi_b))
        if abs(distance) < 1e-9 and (names[1] in {names[0]+" shaft", names[0]+" plug reserve"}
                                    or names in {("Main motor", "Main shaft"),
                                                 ("Main motor", "Main rear plug reserve")}):
            continue
        static.append((distance, " / ".join(names)))

    masses = [(p["name"], p["mass"], p["center"]) for p in PARTS if not p["moves"]] + ALLOWANCE
    moment = sum((mass*np.array(c) for _, mass, c in masses), start=np.zeros(3))/1000
    moving_mass = sum(p["mass"] for p in moving)
    moving_com_moment = sum((p["mass"]*np.array(p["center"]) for p in moving), start=np.zeros(3))/1000
    assert abs(moving_com_moment[0]) < 1e-9 and abs(moment[0]) < 1e-9
    moving_moment = -moving_com_moment[2]
    total = sum(mass for _, mass, _ in masses)+moving_mass
    com = (moment+moving_com_moment)/(total/1000)
    d, a, f = -moment[2], moving_moment, moment[1]+moving_com_moment[1]
    k = d*d+a*a+f*f
    cosine = -2*d*a/(k+math.sqrt(k*k-4*d*d*a*a))
    travel = min(ANGLE_LIMIT, math.degrees(math.acos(cosine)))
    cosine = math.cos(math.radians(travel))
    half_lean = math.degrees(math.atan2(a*math.sqrt(1-cosine*cosine),
                                      math.hypot(f, d+a*cosine)))
    sweep_shell = min(moving_shell)[0]
    board_names = {"Driver board 1", "Driver board 2"}
    board_gap = min(row for row in sweep if row[1] in board_names)
    battery = next(p for p in fixed if p["name"] == "Battery")
    removal_lo, removal_hi = bounds(battery)
    removal_lo[1] = -150
    battery_path = min((float(box_gap(removal_lo, removal_hi, *bounds(p))), p["name"])
                       for p in PARTS if p is not battery)
    coin_cage_gap = min(
        (cylinder_axis_y_gap(cage, other), cage["name"], other["name"])
        for cage in moving if cage["name"].startswith(("Coin cage", "Coin cap"))
        for other in moving if other["name"] in {"Weight-shift motor", "Weight-shift plug reserve"}
    )
    coin_cheek_gap = min(
        cylinder_axis_y_gap(stack, cheek)
        for stack in moving if stack["group"] == "coins"
        for cheek in moving if cheek["name"].startswith("Carrier cheek")
    )
    coin_bore_radial_gap = CAGE_BORE_RADIUS - COIN_RADIUS
    coin_bore_axial_gap = 2*CAGE_OPEN_END_Y - COINS_PER_SIDE*COIN_THICKNESS
    performance = forward_performance(total / 1000, ALLOWANCE[0][1] / 1000, com)
    result = dict(source=str(SOURCE.relative_to(ROOT)), parts=PARTS, swept_radius=radial,
                  swept_half_y=half_y, sweep_to_rolling_shell=sweep_shell,
                  moving_to_rolling_shell=sorted(moving_shell),
                  angle_limit=ANGLE_LIMIT, angle_interval_deg=ANGLE_STEP,
                  sweep_to_boards=board_gap,
                  sweep_to_fixed=sorted(sweep), fixed_to_rolling_shell=sorted(shell),
                  static_pairs_checked=len(static), static_minima=sorted(static)[:15],
                  mass_allowances=ALLOWANCE, fixed_moment_kg_mm=moment.tolist(),
                  moving_y_moment_kg_mm=moving_com_moment[1],
                  moving_mass_g=moving_mass, moving_moment_kg_mm=moving_moment,
                  mass_g=total, neutral_com_mm=com.tolist(), max_side_lean_deg=half_lean,
                  endpoint_side_lean_deg=math.degrees(math.atan2(a, math.hypot(f, d))),
                  max_lean_at_carrier_deg=travel,
                  neutral_fore_aft_angle_deg=math.degrees(math.atan2(f, d+a)),
                  steering_gravity_torque_nm=9.81*moving_moment/1000,
                  battery_rearward_pull_after_shell_removal=battery_path,
                  verified_spatial_shell_clearance_mm=MOTION_CLEARANCE,
                  shell_clearance_worst_witness=min(shell_clearance_witnesses),
                  coins_per_side=COINS_PER_SIDE, coin_mass_g=COIN_MASS,
                  coin_cage_to_motor_and_plug=coin_cage_gap, coin_to_cheek_mm=coin_cheek_gap,
                  coin_bore_radial_gap_mm=coin_bore_radial_gap,
                  coin_bore_axial_gap_mm=coin_bore_axial_gap,
                  forward_performance=performance)
    for k in ("swept_radius", "swept_half_y", "sweep_to_rolling_shell", "sweep_to_boards", "fixed_moment_kg_mm",
              "mass_g", "neutral_com_mm", "max_side_lean_deg", "steering_gravity_torque_nm"):
        print(k, result[k])
    for k in ("sweep_to_fixed", "moving_to_rolling_shell", "fixed_to_rolling_shell", "static_minima"):
        print(k, result[k][:6])
    print("battery path", battery_path)
    print("coin cage to motor and plug", coin_cage_gap)
    print("forward performance", performance)
    assert sweep_shell > 0 and min(sweep)[0] > 0 and min(shell)[0] > 0 and min(static)[0] > 0
    assert battery_path[0] > 0
    assert min(coin_cage_gap[0], coin_cheek_gap, coin_bore_radial_gap, coin_bore_axial_gap) > 0
    print("shell clearance witness", min(shell_clearance_witnesses))
    assert min(min(sweep)[0], coin_cage_gap[0]) >= MOTION_CLEARANCE
    assert min(shell_clearance_witnesses)[0] >= 0
    return result


if __name__ == "__main__":
    result = check()
    (OUT / "layout.json").write_text(json.dumps(result, indent=2)+"\n")
