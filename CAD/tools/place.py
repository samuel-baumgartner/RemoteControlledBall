import itertools, math, sys
import numpy as np
from swingmap import swing_limits, SHELL

holder = sys.argv[1] if len(sys.argv) > 1 else "round"
dims = (75 + 4, 30 + 4, 17.5 + 4)


def box_pts(sx, sy, sz, c, g=2.5):
    xs = np.linspace(-sx / 2, sx / 2, max(2, int(sx / g) + 1))
    ys = np.linspace(-sy / 2, sy / 2, max(2, int(sy / g) + 1))
    zs = np.linspace(-sz / 2, sz / 2, max(2, int(sz / g) + 1))
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    return np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1) + c


res = []
for perm in set(itertools.permutations(dims)):
    sx, sy, sz = perm
    for yc in np.arange(-44, 66, 4.0):
        for zc in np.arange(-90, -5, 2.0):
            pts = box_pts(sx, sy, sz, (0, yc, zc))
            if np.linalg.norm(np.abs(pts).max(0) * [1, 0, 0] + [0, max(abs(yc - sy / 2), abs(yc + sy / 2)), abs(zc) + sz / 2]) > SHELL:
                continue
            th = swing_limits(pts, step=2.0, holder=holder).min()
            if th < 20: continue
            res.append((th, -zc, perm, yc, zc))
res.sort(key=lambda r: (-r[0], -r[1]))
best = {}
for th, dep, perm, yc, zc in res:
    k = (perm, int(th // 10))
    if k not in best or dep > best[k][1]: best[k] = (th, dep, perm, yc, zc)
for k, (th, dep, perm, yc, zc) in sorted(best.items(), key=lambda kv: (-kv[1][0], -kv[1][1])):
    print(f"box x,y,z {perm}: swing {th:4.0f} deg, centre y {yc:5.0f} depth {dep:5.1f}")
