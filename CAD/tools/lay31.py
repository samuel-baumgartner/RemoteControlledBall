"""2D (y, z) layout check for v3.1: polygons with x ranges, sphere limit, pairwise clearances, picture."""
import math, sys
from shapely.geometry import Polygon, Point, box as sbox
from shapely import affinity
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RIN = 93.5  # pendulum ball space


def rot(g, a):
    return affinity.rotate(g, a, origin=(0, 0))


def rt(rho0, rho1, t0, t1, th):
    """Box in the motor frame (rho radial out along th, tau along the circle) -> world (y, z) polygon."""
    u = (math.cos(math.radians(th)), math.sin(math.radians(th)))
    t = (-u[1], u[0])
    pts = [(r * u[0] + s * t[0], r * u[1] + s * t[1]) for r, s in ((rho0, t0), (rho1, t0), (rho1, t1), (rho0, t1))]
    return Polygon(pts)


def circ(c, r):
    return Point(c).buffer(r, 64)


def build(P):
    th, T, bt = P["th"], P["T"], P["bt"]
    parts = {}
    fixed, moving = [], []
    # side holders (r 32.8, |x| 31.4..74.5) and spine
    parts["holders"] = (circ((0, 0), 32.8), (31.4, 74.5), "f")
    # main motor holder box (local y -76.4..-13.6, z +-24.45), rotated by T
    parts["mainholder"] = (rot(sbox(-76.4, -24.45, -13.6, 24.45), T), (-12.8, 33.3), "f")
    # battery tray (local: y +-hw, z bot..top), rotated by -bt
    zc = P["bz"]
    top = zc + 8.75 + 0.4 + P["roof"]
    nl = P["nlay"]
    bot = zc - 8.75 - 0.4 - (1.2 + nl * 2.35 + 0.4 if nl else 0) - 1.6
    hw = max(15.4, 31.85 / 2 if nl else 0) + 1.6
    parts["tray"] = (rot(sbox(-hw, bot, hw, top), -bt), (-39.5, 39.5), "f")
    parts["battery"] = (rot(sbox(-15, zc - 8.75, 15, zc + 8.75), -bt), (-37.5, 37.5), "f")
    # rack beam (fixed) with teeth, x +-(Lc + smax + ~10)
    ra = P["ra"]; tf = P["tf"]
    rp = ra - 7.5
    bx = P["Lc"] + P["smax"] + 10
    parts["beam"] = (rt(P["rb0"], rp + 1.0, P["bt0"], P["bt1"], th), (-bx, bx), "f")
    # fin from the beam to the holder (r 32.8)
    tm = (P["bt0"] + P["bt1"]) / 2
    a = math.degrees(math.atan2(tm, P["rb0"])) + th
    fin = rot(sbox(5, -1.75, P["rb0"] + 0.5, 1.75), a)
    parts["fin"] = (fin, (-bx, bx), "f")
    # carriage (moving): x half Lc; motor body + plate + shoe + bottom arm + C-back + coin box
    s = P["smax"]
    xm = (21.15 + 0.3 + 2.5)
    tp = tf - 3.0
    car = [rt(ra - 21.15, ra + 21.15, tf, tf + 39.5, th),  # motor body
           rt(ra - 21.15, ra + 21.15, tp, tf, th),  # face plate
           rt(P["rb0"], rp - 1.25 - 0.4, P["bt1"] + 0.4, tp + 0.01, th),  # shoe
           rt(P["rb0"], ra + 12, P["arm0"], P["bt0"] - 0.4, th),  # bottom arm
           rt(ra + 9, ra + 12, P["arm0"], tp + 0.01, th)]  # C back
    parts["carriage"] = (car[0].union(car[1]).union(car[2]).union(car[3]).union(car[4]), (-xm, xm), "m")
    parts["gear"] = (rt(ra - 8.5, ra + 8.5, tf - 16, tf - 8, th), (-8.5, 8.5), "m")
    nc = P["ncoins"]
    if nc:
        hx = nc * 2.35 / 2 + 0.4 + 1.6
        cc = P["coin_c"]
        u = (math.cos(math.radians(th)), math.sin(math.radians(th))); t = (-u[1], u[0])
        c = (cc[0] * u[0] + cc[1] * t[0], cc[0] * u[1] + cc[1] * t[1])
        parts["coinbox"] = (circ(c, 31.45 / 2 + 0.4 + 1.6), (-hx, hx), "m")
        parts["coins"] = (circ(c, 31.45 / 2), (-hx + 2, hx - 2), "m")
        parts["coinlink"] = (rt(P["rb0"], P["rb0"] + 8, P["arm0"] - 6, P["arm0"] + 0.01, th).union(
            Polygon([(c[0], c[1]), ] + list(rt(P["rb0"], P["rb0"] + 8, P["arm0"], P["arm0"] + 0.01, th).exterior.coords)[:3]).convex_hull), (-hx, hx), "m")
    return parts


def check(P, out=None, verbose=True):
    parts = build(P)
    s = P["smax"]
    res = {}
    for k, (g, (x0, x1), kind) in parts.items():
        if kind == "m":
            xmax = max(abs(x0 - s), abs(x1 + s))
        else:
            xmax = max(abs(x0), abs(x1))
        rlim = math.sqrt(max(RIN ** 2 - xmax ** 2, 0))
        rmax = max(math.hypot(*q) for q in g.exterior.coords)
        res[k] = rlim - rmax
        if verbose:
            print(f"  {k:11s} sphere margin {rlim - rmax:6.2f} (x {xmax:.1f})")
    pairs = [("carriage", "beam"), ("carriage", "fin"), ("carriage", "holders"), ("carriage", "tray"), ("carriage", "mainholder"),
             ("coinbox", "tray"), ("coinbox", "beam"), ("coinbox", "fin"), ("coinbox", "holders"), ("coinbox", "mainholder"),
             ("tray", "mainholder"), ("gear", "beam"), ("fin", "tray"), ("coinlink", "beam"), ("coinlink", "fin"),
             ("coinlink", "tray")]
    for a, b in pairs:
        if a in parts and b in parts:
            ga, (a0, a1), ka = parts[a]; gb, (b0, b1), kb = parts[b]
            if ka == "m":
                a0, a1 = a0 - s, a1 + s
            if kb == "m":
                b0, b1 = b0 - s, b1 + s
            if a1 < b0 or b1 < a0:
                continue
            d = ga.distance(gb)
            if ga.intersects(gb):
                d = -math.sqrt(ga.intersection(gb).area)
            if verbose:
                print(f"  {a:10s} - {b:10s}: {d:6.2f}")
    if out:
        fig, ax = plt.subplots(figsize=(9, 9))
        cols = dict(holders="#bbb", mainholder="#999", tray="#7a7", battery="#3a3", beam="#a77", fin="#a77", carriage="#77c",
                    gear="#c7c", coinbox="#cc7", coins="#aa3", coinlink="#77c")
        for k, (g, _, kind) in parts.items():
            xs, ys = g.exterior.xy
            ax.fill(xs, ys, alpha=0.5, color=cols.get(k, "#888"), label=k)
        for r in (RIN, 63):
            ax.add_patch(plt.Circle((0, 0), r, fill=False, ls="--"))
        ax.set_aspect("equal"); ax.set_xlim(-100, 100); ax.set_ylim(-100, 100); ax.grid(alpha=0.3)
        ax.set_xlabel("y"); ax.set_ylabel("z"); ax.legend(loc="upper left", fontsize=7)
        fig.savefig(out, dpi=80)
    return parts


BASE = dict(th=-18, T=16, bt=25, bz=-64.0, roof=1.6, nlay=2, ra=55.0, tf=-22.0, rb0=38.0, bt0=-39.5, bt1=-28.5, arm0=-44.5,
            Lc=24.0, smax=28.0, ncoins=12, coin_c=(30.0, -58.0))

if __name__ == "__main__":
    P = dict(BASE)
    for a in sys.argv[1:]:
        k, v = a.split("=")
        P[k] = tuple(float(q) for q in v.split(",")) if "," in v else float(v)
    check(P, "/tmp/lay31.png")
