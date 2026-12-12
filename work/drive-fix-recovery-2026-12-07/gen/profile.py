import sys, numpy as np, trimesh
for f in sys.argv[1:]:
    m = trimesh.load(f)
    v = m.vertices; r = np.hypot(v[:,1], v[:,2])
    # sample slices
    print("==", f, m.bounds[0][0].round(2), m.bounds[1][0].round(2), "vol", round(m.volume,1))
    xs = np.unique(np.round(v[:,0], 2))
    prev=None
    for x in np.arange(np.floor(m.bounds[0][0]), m.bounds[1][0]+0.5, 0.5):
        try:
            sec = m.section(plane_origin=[x+0.01,0,0], plane_normal=[1,0,0])
        except Exception: sec=None
        if sec is None: continue
        rr = np.hypot(sec.vertices[:,1], sec.vertices[:,2])
        s = f"{rr.min():.2f}-{rr.max():.2f} n{len(sec.entities)}"
        if s != prev: print(f"x {x+0.01:7.2f}: r {s}")
        prev = s
