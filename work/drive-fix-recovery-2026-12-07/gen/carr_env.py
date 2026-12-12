# swept envelope of the carriage (R side, x>0) along the U path: for each world (y,z) cell, max x reached
import sys, numpy as np, trimesh
ARGS = list(sys.argv)
sys.path.insert(0, ARGS[2]); import geom as G
m = trimesh.load(ARGS[1]); m.merge_vertices()
pts, _ = trimesh.sample.sample_surface_even(m, 400000, seed=1); pts = np.vstack([pts, m.vertices])
pts = pts[pts[:,0] > 10]
S_LIM = 74.4
res = {}
for lim, smax in (("s_lim", S_LIM), ("s_max", G.S_MAX)):
    best = np.full((200, 300), -np.inf)  # y -100..100, z -150..150 (1 mm)
    for s in np.arange(0, smax + 1e-6, 0.5):
        cx, cz = G.path_xz(float(s)); q = pts + [cx, 0, cz - G.ZR]
        iy = np.clip(np.floor(q[:,1]).astype(int) + 100, 0, 199); iz = np.clip(np.floor(q[:,2]).astype(int) + 150, 0, 299)
        np.maximum.at(best, (iy, iz), q[:,0])
    res[lim] = best
    # max x near the axis (r < R)
    for R in (3, 6, 9, 12, 20, 30, 45):
        yy, zz = np.meshgrid(np.arange(-100, 100) + 0.5, np.arange(-150, 150) + 0.5, indexing="ij")
        mask = np.hypot(yy, zz) < R
        print(lim, f"r<{R}: max x {best[mask].max():.2f}")
np.save(ARGS[3], np.stack([res["s_lim"], res["s_max"]]))
