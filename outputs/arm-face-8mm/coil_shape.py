"""Enclosed U that stores one metre of stepper lead.

Four 1.3 mm wires travel as a 2.6 mm bundle. The bundle wraps the core
inside the thick leg. The thin leg is the inlet. Bores run along X,
which is up when the frame is printed, and the outer end closes at 45
degrees so that cap does not bridge.
"""
import math
import Part
import FreeCAD as App

V = App.Vector

PITCH = 2.6
CORE_R = 2.4
CAVITY_R = 11.0
WALL = 1.6
OUTER_R = CAVITY_R + WALL
WIND = 24.0


def bundle_length(axial=WIND, cavity=CAVITY_R):
    radii = []
    radius = CORE_R + PITCH / 2.0
    while radius + PITCH / 2.0 <= cavity - 0.2:
        radii.append(radius)
        radius += PITCH
    turns = axial / PITCH
    return turns * 2.0 * math.pi * sum(radii), len(radii), radii


def tube(r_out, r_in, x0, x1, y, z, floor):
    outer = Part.makeCylinder(r_out, x1 - x0, V(x0, y, z), V(1, 0, 0))
    inner = Part.makeCylinder(r_in, x1 - x0 - floor + 0.4, V(x0 + floor, y, z), V(1, 0, 0))
    return outer.cut(inner)


def u_housing(x0, y, z_thick, thin, entry):
    """thin is (x0, x1, y, z, r_in, r_out). entry is 'down' or 'back'."""
    tx0, tx1, ty, tz, tr_in, tr_out = thin
    cone = CAVITY_R - CORE_R
    bend1 = x0 + 7.0
    wind0 = bend1 + 1.2
    wind1 = wind0 + WIND
    x1 = wind1 + 1.2 + cone
    thick = tube(OUTER_R, CAVITY_R, x0, x1, y, z_thick, 1.4)
    thin_body = tube(tr_out, tr_in, tx0, tx1, ty, tz, 1.2)
    core = Part.makeCylinder(CORE_R, wind1 - x0 - 1.0, V(x0 + 1.2, y, z_thick), V(1, 0, 0))
    flange_r = CAVITY_R - 0.5
    flange_a = Part.makeCylinder(flange_r, 1.2, V(bend1, y, z_thick), V(1, 0, 0))
    flange_b = Part.makeCylinder(flange_r, 1.2, V(wind1, y, z_thick), V(1, 0, 0))
    cap = Part.makeCone(CAVITY_R + 0.1, CORE_R, cone, V(wind1 + 1.2, y, z_thick), V(1, 0, 0))
    thin_h = max(1.2, tr_in - 0.5)
    thin_cap = Part.makeCone(tr_in + 0.05, 0.5, thin_h, V(tx1 - thin_h, ty, tz), V(1, 0, 0))
    link_x = min(max(tx0 + 4.0, x0 + 3.0), x1 - 3.0)
    span = V(0, ty - y, tz - z_thick)
    link = Part.makeCylinder(tr_out, span.Length, V(link_x, y, z_thick), span)
    shape = thick.fuse(thin_body).fuse(core).fuse(flange_a).fuse(flange_b).fuse(cap).fuse(thin_cap).fuse(link)
    # Open a path from the thin bore into the thick cavity, and keep the core.
    passage = Part.makeCylinder(max(1.6, tr_in - 0.4), span.Length + 6, V(link_x, y, z_thick) - span * (3.0 / span.Length), span)
    guard = Part.makeCylinder(CORE_R + 0.6, 18, V(link_x - 9, y, z_thick), V(1, 0, 0))
    passage = passage.cut(guard)
    exit_hole = Part.makeCylinder(2.2, OUTER_R + 4, V((wind0 + wind1) / 2, y, z_thick + CORE_R + 0.5), V(0, 0, 1))
    if entry == "down":
        inlet = Part.makeCylinder(tr_in - 0.2, tr_out + 5, V(tx0 + 4.0, ty, tz + tr_in * 0.4), V(0, 0, -1))
    else:
        inlet = Part.makeCylinder(tr_in - 0.2, tr_out + 6, V(tx0 + 4.0, ty + tr_in * 0.4, tz), V(0, -1, 0))
    shape = shape.cut(passage).cut(exit_hole).cut(inlet)
    length, layers, radii = bundle_length(WIND)
    info = {"length": length, "layers": layers, "radii": radii, "x0": x0, "x1": x1, "wind0": wind0, "wind1": wind1}
    return shape, info


def side_coil(sign=1):
    # Above the elbow motor, below the driver boards, inboard of the cap.
    shape, info = u_housing(
        12.0, 12.0, 46.5,
        (30.0, 46.0, 12.0, 28.8, 2.5, 3.4),
        "down",
    )
    if sign < 0:
        shape = shape.mirror(V(0, 0, 0), V(1, 0, 0))
    return shape, info


def _xz(points, y0, y1):
    verts = [V(x, y0, z) for x, z in points]
    verts.append(verts[0])
    return Part.Face(Part.makePolygon(verts)).extrude(V(0, y1 - y0, 0))


def _vault(cx, cz, radius, y0, y1):
    """House profile. The roof rises at 45 degrees toward +X, the print direction."""
    wall = radius * 0.4142136
    peak = radius * 1.4142136
    return [
        (cx - radius, cz - radius),
        (cx + wall, cz - radius),
        (cx + peak, cz),
        (cx + wall, cz + radius),
        (cx - radius, cz + radius),
    ]


def main_coil():
    """Thick leg along Y, in the pocket between the side housings and the driver."""
    y0, y1 = 9.0, 63.0
    cx, cz = -2.0, 35.4
    cavity, wall = 8.0, 1.5
    outer = _xz(_vault(cx, cz, cavity + wall, y0, y1), y0, y1)
    inner = _xz(_vault(cx, cz, cavity, y0 + 1.6, y1 - 1.6), y0 + 1.6, y1 - 1.6)
    body = outer.cut(inner)
    core = Part.makeCylinder(CORE_R, y1 - y0 - 6.0, V(cx, y0 + 3.0, cz), V(0, 1, 0))
    flange_r = cavity - 0.45
    flange_a = Part.makeCylinder(flange_r, 1.3, V(cx, y0 + 3.2, cz), V(0, 1, 0))
    flange_b = Part.makeCylinder(flange_r, 1.3, V(cx, y1 - 6.0, cz), V(0, 1, 0))
    # Short thin leg at the motor end, dropped below the thick leg.
    thin_cavity, thin_wall = 2.6, 1.4
    thin = _xz(_vault(cx, cz - 9.0, thin_cavity + thin_wall, 4.0, 16.0), 4.0, 16.0)
    thin_hole = _xz(_vault(cx, cz - 9.0, thin_cavity, 3.6, 15.0), 3.6, 15.0)
    thin = thin.cut(thin_hole)
    link = Part.makeBox(6.4, 7.0, 14.0, V(cx - 3.2, 8.0, cz - 12.0))
    shape = body.fuse(core).fuse(flange_a).fuse(flange_b).fuse(thin).fuse(link)
    passage = Part.makeCylinder(2.1, 14.0, V(cx, 11.0, cz - 12.0), V(0, 0, 1))
    guard = Part.makeCylinder(CORE_R + 0.5, 10.0, V(cx, 8.0, cz), V(0, 1, 0))
    inlet = Part.makeCylinder(2.2, 8.0, V(cx, 8.0, cz - 9.0), V(0, -1, 0))
    exit_hole = Part.makeCylinder(2.2, cavity + wall + 2, V(cx, (y0 + y1) / 2, cz + CORE_R), V(1, 0, 0))
    shape = shape.cut(passage.cut(guard)).cut(inlet).cut(exit_hole)
    length, layers, radii = bundle_length(y1 - y0 - 10.0, cavity)
    info = {"length": length, "layers": layers, "radii": radii, "x0": y0, "x1": y1, "wind0": y0 + 5, "wind1": y1 - 6}
    return shape, info
