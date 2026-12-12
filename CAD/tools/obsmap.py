"""Voxel obstacle map of the parts that stay fixed while the weight-shift arm swings about the y-axis, and the
symmetric swing limit of every free point.  Meshes come from CAD/_obs/*.stl (pendulum coordinates)."""
import glob, os, sys
import numpy as np
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = 1.0
LIM = 96.0
N = int(2 * LIM / H) + 1
AX = -LIM + H * np.arange(N)
R_BALL = 93.5
CLEAR = 1.0


def read_stl(fn):
    b = open(fn, "rb").read()
    if b[:5] == b"solid" and b"facet" in b[:400]:
        v = [list(map(float, l.split()[1:4])) for l in b.decode().splitlines() if l.strip().startswith("vertex")]
        return np.array(v).reshape(-1, 3, 3)
    n = np.frombuffer(b, np.uint32, 1, 80)[0]
    rec = np.frombuffer(b, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
    return rec["v"].astype(float)


def voxelize(tri):
    """Ray parity along z through every column centre."""
    occ = np.zeros((N, N, N), bool)
    hits = {}
    for t in tri:
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = t
        det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(det) < 1e-12:
            continue
        i0, i1 = np.searchsorted(AX, min(x0, x1, x2)), np.searchsorted(AX, max(x0, x1, x2), "right")
        j0, j1 = np.searchsorted(AX, min(y0, y1, y2)), np.searchsorted(AX, max(y0, y1, y2), "right")
        if i0 >= i1 or j0 >= j1:
            continue
        X, Y = np.meshgrid(AX[i0:i1] + 1e-7, AX[j0:j1] + 2.3e-7, indexing="ij")
        a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / det
        bb = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / det
        c = 1 - a - bb
        m = (a >= 0) & (bb >= 0) & (c >= 0)
        if not m.any():
            continue
        z = a * z0 + bb * z1 + c * z2
        for (i, j), zz in zip(np.argwhere(m), z[m]):
            hits.setdefault((i + i0, j + j0), []).append(zz)
    for (i, j), zs in hits.items():
        zs = np.sort(zs)
        for k in range(0, len(zs) - 1, 2):
            occ[i, j, (AX >= zs[k]) & (AX <= zs[k + 1])] = True
    return occ


def build(names=None, sub="_obs"):
    files = sorted(glob.glob(os.path.join(ROOT, sub, "*.stl")))
    occ = np.zeros((N, N, N), bool)
    parts = {}
    for f in files:
        n = os.path.basename(f)[:-4]
        if names and n not in names:
            continue
        o = voxelize(read_stl(f))
        parts[n] = o.sum()
        occ |= o
    X, Y, Z = np.meshgrid(AX, AX, AX, indexing="ij")
    occ |= X ** 2 + Y ** 2 + Z ** 2 > R_BALL ** 2
    r = int(round(CLEAR / H))
    st = ndimage.generate_binary_structure(3, 1)
    occ = ndimage.binary_dilation(occ, st, iterations=r)
    return occ, parts


def lookup(occ, P):
    idx = np.rint((P + LIM) / H).astype(int)
    ok = np.all((idx >= 0) & (idx < N), axis=1)
    out = np.ones(len(P), bool)
    out[ok] = occ[idx[ok, 0], idx[ok, 1], idx[ok, 2]]
    return out


def swing(occ, step=1.0, tmax=100.0, zmax=40.0):
    """Max symmetric swing (deg) of each free point with z < zmax (rotation about y)."""
    X, Y, Z = np.meshgrid(AX, AX, AX, indexing="ij")
    sel = (~occ) & (Z < zmax)
    P = np.stack([X[sel], Y[sel], Z[sel]], 1)
    lim = np.full(len(P), tmax)
    for sgn in (1, -1):
        alive = np.ones(len(P), bool)
        for t in np.arange(step, tmax + 1e-9, step):
            a = np.radians(sgn * t)
            ii = np.nonzero(alive)[0]
            if not len(ii):
                break
            q = P[ii]
            Q = np.stack([q[:, 0] * np.cos(a) - q[:, 2] * np.sin(a), q[:, 1], q[:, 0] * np.sin(a) + q[:, 2] * np.cos(a)], 1)
            hit = lookup(occ, Q)
            dead = ii[hit]
            lim[dead] = np.minimum(lim[dead], t - step)
            alive[dead] = False
    M = np.full(occ.shape, -1.0)
    M[sel] = lim
    return M


if __name__ == "__main__":
    sub = sys.argv[1] if len(sys.argv) > 1 else "_obs"
    occ, parts = build(sub=sub)
    print(parts)
    M = swing(occ)
    np.savez_compressed(os.path.join(ROOT, sub, "map.npz"), occ=occ, M=M)
    for th in (80, 85, 90):
        print(th, "deg: free voxels", int((M >= th).sum()))
