"""Toothed replacements for the disc envelopes (same centre, width and tip radius). Writes a SolidCraft batch."""
import json, math, sys
import numpy as np
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

def involute_gear(z, m, alpha=20.0, backlash=0.05):
    # same construction as u-track-v2/geom.py, tooth 0 centred on the -v axis
    rp = z*m/2; rb = rp*math.cos(math.radians(alpha)); ra = rp+m; rf = rp-1.25*m
    inv = lambda a: math.tan(a)-a
    half = math.pi/(2*z) - backlash/(2*rp) + inv(math.radians(alpha))
    psi = lambda r: half if r <= rb else half - inv(math.acos(rb/r))
    radii = np.linspace(max(rf, rb), ra, 12)
    pts = []
    for k in range(z):
        c = 2*math.pi*k/z
        seq = [(rf, c-math.pi/z+1e-4), (rf, c-half)] + [(r, c-psi(r)) for r in radii] + \
              [(r, c+psi(r)) for r in radii[::-1]] + [(rf, c+half)]
        pts += [(r*math.sin(a), -r*math.cos(a)) for r, a in seq]
    return Polygon(pts).buffer(0)

def gt2_pulley(z):
    pd = z*2.0/math.pi; ro = pd/2-0.254
    g = Point(0, 0).buffer(ro, quad_segs=64)
    grooves = [Point(ro*math.sin(2*math.pi*(k+.5)/z), -ro*math.cos(2*math.pi*(k+.5)/z)).buffer(0.55, quad_segs=12)
               for k in range(z)]
    return g.difference(unary_union(grooves)), pd, ro

def place(poly, centre, rot_deg):
    return affinity.translate(affinity.rotate(poly, rot_deg, origin=(0, 0)), *centre)

def towards(a, b):
    return math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))

def dxf(poly):
    L = ["0", "SECTION", "2", "ENTITIES"]
    for ring in [poly.exterior] + list(poly.interiors):
        pts = list(ring.coords)[:-1]
        L += ["0", "LWPOLYLINE", "8", "0", "90", str(len(pts)), "70", "1"]
        for u, v in pts:
            L += ["10", f"{u:.4f}", "20", f"{v:.4f}"]
    return "\n".join(L + ["0", "ENDSEC", "0", "EOF"]) + "\n"



def involute_gear_x(z, m, x=0.0, alpha=20.0, backlash=0.05):
    """Profile-shifted involute gear (shift x*m): tip, root and tooth thickness move; pitch/base circles stay."""
    rp = z*m/2; rb = rp*math.cos(math.radians(alpha)); ra = rp+m*(1+x); rf = rp-m*(1.25-x)
    inv = lambda a: math.tan(a)-a
    half = math.pi/(2*z) + 2*x*math.tan(math.radians(alpha))/z - backlash/(2*rp) + inv(math.radians(alpha))
    psi = lambda r: half if r <= rb else half - inv(math.acos(rb/r))
    assert 2*psi(ra)*ra > 0.25*m, ("pointed tooth", z, x, 2*psi(ra)*ra)
    radii = np.linspace(max(rf, rb), ra, 12)
    pts = []
    for k in range(z):
        c = 2*math.pi*k/z
        seq = [(rf, c-math.pi/z+1e-4), (rf, c-min(half, math.pi/z-2e-4))] + [(r, c-psi(r)) for r in radii] + \
              [(r, c+psi(r)) for r in radii[::-1]] + [(rf, c+min(half, math.pi/z-2e-4))]
        pts += [(r*math.sin(a), -r*math.cos(a)) for r, a in seq]
    return Polygon(pts).buffer(0)
