"""Search for a fixed chassis loop, then validate every segment against exact CAD."""
from collections import defaultdict, deque
from math import ceil, floor, hypot

from exact_left import FRAME, BELT, Part, V, bounds


def inside_lattice(frame, xzero):
    """A tessellation proposes lattice points. Exact CAD is used after the search."""
    ox, oy, oz = xzero-23.5, -20.13, -8.21
    nx, ny, nz = 53, 72, 79
    points, triangles = frame.tessellate(.10)
    hits = defaultdict(list)
    for t in triangles:
        a,b,c = (points[i] for i in t)
        by,bz,cy,cz = b.y-a.y,b.z-a.z,c.y-a.y,c.z-a.z
        denom = by*cz - bz*cy
        if abs(denom) < 1e-9:
            continue
        ymin,ymax = min(a.y,b.y,c.y), max(a.y,b.y,c.y)
        zmin,zmax = min(a.z,b.z,c.z), max(a.z,b.z,c.z)
        for j in range(max(0,ceil(ymin-oy)),min(ny,floor(ymax-oy)+1)):
            dy = oy+j-a.y
            for k in range(max(0,ceil(zmin-oz)),min(nz,floor(zmax-oz)+1)):
                dz = oz+k-a.z
                s,t = (dy*cz-dz*cy)/denom, (by*dz-bz*dy)/denom
                if min(s,t,1-s-t)>=-1e-9:
                    hits[j,k].append(a.x+s*(b.x-a.x)+t*(c.x-a.x))
    inside = set()
    for (j,k), row in hits.items():
        ordered = sorted(set(round(x,7) for x in row))
        if len(ordered)%2:
            continue
        for lo,hi in zip(ordered[::2],ordered[1::2],strict=True):
            inside.update((i,j,k) for i in range(
                max(0,ceil(lo+.28-ox)),min(nx,floor(hi-.28-ox)+1)))
    return inside, (ox,oy,oz)


def path_from(mesh, start, goal, crossing, radial):
    adjacent = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
    seen = {start:None}
    queue = deque([start])
    while queue and goal not in seen:
        node = queue.popleft()
        for sub in adjacent:
            nxt = tuple(a+b for a,b in zip(node,sub,strict=True))
            if nxt not in mesh or nxt in seen:
                continue
            if set((node[0],nxt[0])) == set(crossing) and radial(nxt[1],nxt[2]) < 7.2:
                continue
            seen[nxt] = node
            queue.append(nxt)
    if goal not in seen:
        return []
    result = [goal]
    while seen[result[-1]] is not None:
        result.append(seen[result[-1]])
    return result


def collapse(path):
    compact = [path[0]]
    for a,b,c in zip(path,path[1:],path[2:]):
        if any(x-2*y+z for x,y,z in zip(a,b,c,strict=True)):
            compact.append(b)
    return compact+[path[-1]]


def search(frame, belt, xzero, u, w, private):
    mesh, (ox,oy,oz) = inside_lattice(frame,xzero)
    crossing = (23,24)

    def xyz(q):
        return V(ox+q[0],oy+q[1],oz+q[2])

    def radial(j,k):
        p = V(0,oy+j,oz+k)
        line = max(0.,min(72.,p.dot(u)))*u
        return (p-line).Length

    portals = [(i,j,k) for i,j,k in mesh if i==crossing[0]
               and (i+1,j,k) in mesh and radial(j,k)<6.0]
    portals.sort(key=lambda q: min((xyz(q)-V(xzero,y,z)).Length
                                   for y,z in ((12.7,27.8),(20.49,42.12))))
    for start in portals[:20]:
        goal=(start[0]+1,*start[1:])
        route=path_from(mesh,start,goal,crossing,radial)
        if not route:
            continue
        pts=[xyz(q) for q in collapse(route)]
        wire=Part.makePolygon(pts+[pts[0]])
        certified = []
        for edge in wire.Edges:
            common = frame.common(edge)
            difference = edge.Length-common.Length
            if abs(difference)>2e-6:
                break
            certified.append(difference)
        if len(certified)!=len(wire.Edges):
            continue
        distances = [edge.distToShape(belt)[0] for edge in wire.Edges]
        if min(distances) <= .002:
            continue
        actual = []
        for a,b in zip(pts,pts[1:]+[pts[0]]):
            if (a.x-xzero)*(b.x-xzero)<0:
                t=(xzero-a.x)/(b.x-a.x)
                p=a+t*(b-a)
                r=hypot(p.dot(w),p.dot(u)-max(0.,min(72.,p.dot(u))))
                actual.append({"point_mm":tuple(p),"radius_mm":r,
                               "inside_spanning_disk":r<6.74,"direction":1 if b.x>a.x else -1})
        linking=abs(sum(q["direction"] for q in actual if q["inside_spanning_disk"]))
        if linking != 1:
            continue
        wire.exportBrep(str(private/"HandLFrameLinkingCurve.brep"))
        return {"method":"Exact frame intersection of every straight edge of a closed polygon",
                "absolute_linking_number":linking,"wire_length_mm":wire.Length,"nodes_mm":[tuple(p) for p in pts],
                "max_uncertified_edge_length_mm":max(map(abs,certified)),
                "all_X_plane_crossings":actual,"minimum_exact_belt_distance_mm":min(distances)}
    return {"method":"Bounded lattice search for a closed curve crossing the disk once",
            "portals_checked":min(20,len(portals)),"exact_linking_witness_found":False}
