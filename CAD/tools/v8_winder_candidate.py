"""Root-owned open-winder prototype; copy approved geometry into the generator.

World-Z pegs leave the whole winding annulus open above. The frame prints X-up:
horizontal peg undersides may need externally removable supports. There are no
closed roofs/channels here. Coordinates are validated by the accompanying probe.
"""
import math
import FreeCAD as App
import Part

V = App.Vector


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0, y0, z0))


def union(parts):
    result = parts[0].copy()
    for shape in parts[1:]:
        result = result.fuse(shape)
    if not result.isValid():
        raise ValueError("Invalid winder union")
    return result


def stadium(x, y0, y1, radius, z0, z1):
    return union([box(x-radius, x+radius, y0, y1, z0, z1),
                  *[Part.makeCylinder(radius, z1-z0, V(x, y, z0)) for y in (y0, y1)]])


def winder_parts(p, side_x=52., main_x=55., main_floor=51.):
    r, peg_r, height = 3., 2.5, 8.
    y0, y1, floor = 4.75, 26.75, 44.5
    z0 = math.sqrt(p.side_holder_radius**2-(y1+r)**2)-.5
    rows = []
    for sign in (1, -1):
        x = sign*side_x
        core = stadium(x, y0, y1, r, z0, floor)
        pegs = [Part.makeCylinder(peg_r, height+.1, V(x, y, floor-.1)) for y in (y0, y1)]
        rows.append(("sideR" if sign > 0 else "sideL", union([core, *pegs]), (x, y0, y1, floor)))
    # A third short cleat grows directly from the right holder crown. This
    # avoids an unsupported outboard platform beside the PCB.
    y0, y1, floor = -16., -4., main_floor
    base = math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+r)**2)-.5
    anchor = stadium(main_x, y0, y1, r, base, floor)
    pegs = [Part.makeCylinder(peg_r, height+.1, V(main_x, y, floor-.1)) for y in (y0, y1)]
    rows.append(("main", union([anchor, *pegs]), (main_x, y0, y1, floor)))
    return rows


def cable_envelopes(spec, wire_diameter=2.):
    x, y0, y1, floor = spec
    radius = 2.5
    # Conservative full annular corridor, not merely a clear centerline.
    outer = radius + wire_diameter + .6
    inner = radius + .25
    def annulus(z1):
        return stadium(x, y0, y1, outer, floor+.2, z1).cut(
            stadium(x, y0, y1, inner, floor+.1, z1+.1))
    return annulus(floor+wire_diameter+.5), annulus(115.)
