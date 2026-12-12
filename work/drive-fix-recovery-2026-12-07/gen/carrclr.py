import sys,trimesh,numpy as np
U="../mirror/outputs/u-track-v2"; sys.path[:0]=[U,"../mirror/outputs/arm-swing-study"]
_a=sys.argv; sys.argv=[sys.argv[0]]; import geom as G; sys.argv=_a
D="/tmp/solidcraft-mcp-720260-2c53f495/"
car=trimesh.load(D+"carriage.stl"); car.merge_vertices()
pc,_=trimesh.sample.sample_surface(car,300000,seed=1); pc=np.vstack([pc,car.vertices])
from scipy.spatial import cKDTree
for b in sys.argv[1:]:
    m=trimesh.load(D+"stl/"+b+".stl")
    p,_=trimesh.sample.sample_surface(m,120000,seed=2); p=np.vstack([p,m.vertices])
    if b.startswith(("Pitch_gear","InstalledPiece160","InstalledPiece143","Hand_pulley_66","Shoulder_gear")):
        rev=True; p=np.unique(np.round(np.c_[p[:,0],np.hypot(p[:,1],p[:,2])],2),axis=0)
    else: rev=False
    p=np.unique(np.round(p,2),axis=0); T=cKDTree(p); out=[]
    bl,bh=m.bounds[0]-25,m.bounds[1]+25
    for s in np.arange(-G.S_MAX,G.S_MAX+1e-6,0.5):
        cx,cz=G.path_xz(float(s)); q=pc+[cx,0,cz-G.ZR]
        q=q[(q[:,0]>bl[0])&(q[:,0]<bh[0])]
        if rev: q=np.c_[q[:,0],np.hypot(q[:,1],q[:,2])]
        else: q=q[np.all((q>bl)&(q<bh),axis=1)]
        if len(q)==0: out.append((99,s)); continue
        d,_=T.query(q,distance_upper_bound=20); out.append((d.min(),s))
    out=np.array(out); lim=out[np.abs(out[:,1])<=72.8+1e-6]
    print(f"{b:24s} min {out[:,0].min():.2f} at s {out[out[:,0].argmin(),1]:+.1f} | within new s_lim 72.8: {lim[:,0].min():.2f}",flush=True)
