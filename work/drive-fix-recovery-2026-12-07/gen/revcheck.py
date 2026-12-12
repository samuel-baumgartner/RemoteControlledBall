import json,trimesh,numpy as np,sys
from shapely.geometry import Point
D="/tmp/solidcraft-mcp-720260-2c53f495/stl/"
def env(name, xs):
    m=trimesh.load(D+name+".stl"); out={}
    for x in xs:
        if x<m.bounds[0][0]+1e-6 or x>m.bounds[1][0]-1e-6: continue
        s=m.section(plane_origin=[x,0,0],plane_normal=[1,0,0])
        if s is None: continue
        try:
            p2,T=s.to_2D(to_2D=np.array([[0,1,0,0],[0,0,1,0],[1,0,0,-x],[0,0,0,1.]]))  # yz
        except Exception: continue
        ivs=[]
        for poly in p2.polygons_full:
            o=Point(0,0)
            rmin=0.0 if poly.contains(o) else poly.distance(o)
            rmax=max(np.hypot(*np.array(poly.exterior.coords).T))
            # inner rings: an annulus' hole
            ivs.append((rmin,rmax))
        if ivs: out[round(x,3)]=ivs
    return out
G={}
for s in "RL":
    sg=1 if s=="R" else -1
    core,hand,sh = ("InstalledPiece160","InstalledPiece012","InstalledPiece001") if s=="R" else ("InstalledPiece143","InstalledPiece200","InstalledPiece125")
    groups={"core":[core,f"Pitch_gear_103T_{s}"],
            "hand":[hand,f"Hand_pulley_66T_belt_{s}",f"M2x10_clamp_screw_66T_{s}"],
            "shoulder":[sh,f"Shoulder_gear_103T_{s}",f"M3x3_set_screw_sleeve_{s}"]+(["ShoulderLCouplingKey","ShoulderLCouplingScrew"] if s=="L" else []),
            "frame":[f"Side_bearing_plate_{s}",f"Drive_bulkhead_{s}",f"Bearing_6802ZZ_side_{s}"]}
    xs=sg*np.arange(54.0,84.0,0.05)
    E={b:env(b,xs) for g in groups.values() for b in g}
    gof={b:g for g,bs in groups.items() for b in bs}
    names=list(E)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            if gof[a]==gof[b]: continue
            if {a,b}=={f"Bearing_6802ZZ_side_{s}",f"Shoulder_gear_103T_{s}"}: continue  # bearing bore on sleeve by design
            worst=None
            for x in E[a]:
                if x not in E[b]: continue
                for (a0,a1) in E[a][x]:
                    for (b0,b1) in E[b][x]:
                        gap=max(b0-a1,a0-b1)   # negative = radial ranges overlap
                        if worst is None or gap<worst[0]: worst=(gap,x,(round(a0,2),round(a1,2)),(round(b0,2),round(b1,2)))
            if worst and worst[0]<1.0: print(s,f"{a:28s} {b:28s} min radial gap {worst[0]:+.2f} at x {worst[1]} {worst[2]} {worst[3]}")
