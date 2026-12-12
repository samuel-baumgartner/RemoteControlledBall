"""Swing study for a weight arm turning about the y axis through the ball centre.

For every grid point inside the ball: the largest swing (degrees, both directions) before the point's arc hits a
fixed obstacle. Obstacles are analytic stand-ins for the parts that stay on the frame or the shell.
"""
import math, sys
import numpy as np

SHELL = 92.65


def obstacles(x, y, z, holder="round", esp=True, ring=(52.0, 64.5, 63.0), main=True):
    rx = np.hypot(y, z)
    ax = np.abs(x)
    hit = np.hypot(x, rx) > SHELL
    if holder == "round":
        hit |= (ax >= 30.3) & (ax <= 75.2) & (rx < 33.45)
        hit |= (ax >= 67.3) & (ax <= 78.7) & (rx < 35.7)
    else:
        h = 24.6
        hit |= (ax >= 30.3) & (ax <= 75.2) & (np.abs(y) < h) & (np.abs(z) < h)
        hit |= (ax >= 34.0) & (ax <= 44.7) & (np.abs(y) < 8.7) & (z > 0) & (z < 30)
        hit |= (ax >= 67.3) & (ax <= 78.7) & (np.abs(y) < h + 2.7) & (np.abs(z) < h + 2.7)
    hit |= (ax >= 78.0) & (ax <= 86.7) & (rx < 12.7)
    hit |= (ax >= 85.8) & (rx < 15.7)
    hit |= (x >= ring[0]) & (x <= ring[1]) & (rx > ring[2])
    hit |= (x >= -13.0) & (x <= 4.0) & (rx > 88.4)
    if main:
        t = math.radians(-12.0)
        ym, zm = y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)
        hit |= (x >= -13.7) & (x <= 33.7) & (ym >= -76.7) & (ym <= -13.3) & (zm >= -41.7) & (zm <= 22.7)
        hit |= (x >= 32.3) & (x <= 64.5) & (np.hypot(ym + 45.0, zm) < 23.2)
    if esp:
        hit |= (x >= -50.7) & (x <= -19.3) & (y >= -71.7) & (y <= -47.3) & (z >= -20.7) & (z <= 38.7)
    return hit


def swing_limits(pts, step=1.0, amax=90.0, **kw):
    """pts: (n,3). Returns (n,2) max swing towards +x (bottom moving to +x) and towards -x."""
    x0, y, z0 = pts[:, 0], pts[:, 1], pts[:, 2]
    out = np.zeros((len(pts), 2))
    for k, sg in enumerate((1, -1)):
        lim = np.full(len(pts), amax)
        alive = ~obstacles(x0, y, z0, **kw)
        lim[~alive] = -1
        for a in np.arange(step, amax + step / 2, step):
            t = math.radians(a * sg)
            x = x0 * math.cos(t) - z0 * math.sin(t)
            z = x0 * math.sin(t) + z0 * math.cos(t)
            h = alive & obstacles(x, y, z, **kw)
            lim[h] = a - step
            alive &= ~h
        out[:, k] = lim
    return out


if __name__ == "__main__":
    g = 2.0
    ax = np.arange(-92, 92.1, g)
    X, Y, Z = np.meshgrid(ax, ax, ax[ax <= 10], indexing="ij")
    m = np.sqrt(X**2 + Y**2 + Z**2) < SHELL
    pts = np.stack([X[m], Y[m], Z[m]], 1)
    variants = {"round": dict(), "square": dict(holder="square"),
                "square_ringout": dict(holder="square", ring=(65.5, 76.5, 57.0)),
                "square_ringout_nomain": dict(holder="square", ring=(65.5, 76.5, 57.0), main=False, esp=False)}
    for name, kw in variants.items():
        lim = swing_limits(pts, **kw).min(1)
        np.save(f"/tmp/swing_{name}.npy", np.c_[pts, lim])
        print(name, "done")
