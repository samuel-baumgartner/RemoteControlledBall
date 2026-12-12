import numpy as np, struct, sys, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
def load(fn):
    data = open(fn, "rb").read()
    if data[:5] == b"solid" and b"facet" in data[:300]:
        v = [list(map(float, l.split()[1:])) for l in data.decode().splitlines() if l.strip().startswith("vertex")]
        return np.array(v).reshape(-1, 3, 3)
    n = struct.unpack("<I", data[80:84])[0]
    a = np.frombuffer(data[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)
def render(T, el, az, W=700, H=560, lim=None, C=None):
    e, a = np.radians(el), np.radians(az)
    fwd = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    P = T.reshape(-1, 3)
    if lim is not None:
        mn, mx = map(np.array, lim); keep = np.all((T.min(1) < mx) & (T.max(1) > mn), axis=1); T = T[keep]; C = C[keep]; P = T.reshape(-1, 3)
    sx, sy, sz = P @ right, P @ up, P @ fwd
    s = min(W / (np.ptp(sx) + 1e-9), H / (np.ptp(sy) + 1e-9)) * 0.95
    X = ((sx - sx.min()) * s + (W - np.ptp(sx) * s) / 2).reshape(-1, 3); Y = (H - ((sy - sy.min()) * s + (H - np.ptp(sy) * s) / 2)).reshape(-1, 3); Z = sz.reshape(-1, 3)
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
    L = -fwd + 0.6 * up + 0.3 * right; L /= np.linalg.norm(L)
    sh = 0.25 + 0.75 * np.abs(nrm @ L)
    zb = np.full((H, W), np.inf); img = np.ones((H, W, 3))
    for i in range(len(T)):
        x, y, z = X[i], Y[i], Z[i]
        x0, x1 = int(max(0, np.floor(x.min()))), int(min(W - 1, np.ceil(x.max()))); y0, y1 = int(max(0, np.floor(y.min()))), int(min(H - 1, np.ceil(y.max())))
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-12: continue
        w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        w2 = 1 - w0 - w1; m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= zz < sub
        sub[m] = zz[m]; img[y0:y1 + 1, x0:x1 + 1][m] = C[i] * sh[i]
    # edge darkening from depth discontinuities
    zf = np.where(np.isinf(zb), zb[~np.isinf(zb)].max() + 50, zb)
    ed = (np.abs(np.diff(zf, axis=0, prepend=zf[:1])) + np.abs(np.diff(zf, axis=1, prepend=zf[:, :1]))) > 0.6
    img[ed] *= 0.3
    return img
parts = eval(sys.argv[1]); T = np.concatenate([load(f) for f, c in parts]); import matplotlib.colors as mc
C = np.concatenate([np.tile(mc.to_rgb(c), (len(load(f)), 1)) for f, c in parts]); views = eval(sys.argv[2])
fig, axs = plt.subplots(1, len(views), figsize=(7 * len(views), 5.6))
axs = np.atleast_1d(axs)
for ax, (el, az, lim, ttl) in zip(axs, views):
    ax.imshow(render(T, el, az, lim=lim, C=C)); ax.set_title(ttl); ax.axis("off")
fig.tight_layout(); fig.savefig(sys.argv[3], dpi=100)
