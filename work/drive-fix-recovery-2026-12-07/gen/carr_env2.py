# carriage swept envelope over the full mechanical travel (s in -S_MAX..S_MAX):
# per world (y,z) 1 mm cell: max x (R side) and -min x (L side)
import sys, numpy as np, trimesh
ARGS = list(sys.argv)
sys.path.insert(0, ARGS[2]); import geom as G
m = trimesh.load(ARGS[1]); m.merge_vertices()
pts, _ = trimesh.sample.sample_surface_even(m, 600000, seed=1); pts = np.vstack([pts, m.vertices])
pts = np.vstack([pts, pts * [-1, 1, 1]])   # carriage is mirror-symmetric in x (L rollers/coins not exported)
R = np.full((220, 320), -np.inf); L = np.full((220, 320), -np.inf)   # y -110..110, z -160..160
for s in np.arange(-G.S_MAX, G.S_MAX + 1e-6, 0.25):
    cx, cz = G.path_xz(float(s)); q = pts + [cx, 0, cz - G.ZR]
    iy = np.clip(np.floor(q[:,1]).astype(int) + 110, 0, 219); iz = np.clip(np.floor(q[:,2]).astype(int) + 160, 0, 319)
    np.maximum.at(R, (iy, iz), q[:,0]); np.maximum.at(L, (iy, iz), -q[:,0])
np.save(ARGS[3], np.stack([R, L]))
print("R max", R.max(), "L max", L.max())
