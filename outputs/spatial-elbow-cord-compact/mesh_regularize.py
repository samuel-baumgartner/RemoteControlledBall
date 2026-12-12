"""Tessellation-only regularization of ideal tangent contacts; CAD is read-only.
Flip the diagonals of the two touching sheets, then separate any coincident
closed vertex fans by0.0005mm. All final meshes are independently checked.
"""
import collections,itertools
import FreeCAD as A,Mesh
V=A.Vector

def regularize(mesh,epsilon=.0005):
 pp,ff=mesh.Topology;points=[];mapping={};old={}
 for i,p in enumerate(pp):
  key=tuple(round(v,6)for v in p)
  if key not in mapping:mapping[key]=len(points);points.append(V(*p))
  old[i]=mapping[key]
 faces=[[old[i]for i in f]for f in ff];repairs=[]
 def topology():
  edges=collections.defaultdict(list);vf=collections.defaultdict(set)
  for fi,f in enumerate(faces):
   for v in f:vf[v].add(fi)
   for a,b in zip(f,f[1:]+f[:1]):edges[tuple(sorted([a,b]))].append(fi)
  return edges,vf
 def normal(fi):
  a,b,c=[points[i]for i in faces[fi]];n=(b-a).cross(c-a);n.normalize();return n
 for iteration in range(12):
  edges,vf=topology();bad=[(e,ids)for e,ids in edges.items()if len(ids)!=2]
  if not bad:break
  edge,ids=bad[0];assert len(ids)==4,('unsupported mesh defect',len(ids))
  planar=max(itertools.combinations(ids,2),key=lambda ab:normal(ab[0]).dot(normal(ab[1])))
  n=normal(planar[0]);assert n.dot(normal(planar[1]))>1-1e-10
  aa=points[edge[0]];assert all(abs((points[v]-aa).dot(n))<1e-5 for fi in planar for v in faces[fi])
  curved=list(set(ids)-set(planar));assert all(normal(fi).dot(n)<-.9 for fi in curved)
  bound=max(abs((points[v]-aa).dot(n))for fi in ids for v in faces[fi])+epsilon
  assert bound<.035,('regularization exceeds mesh deflection',bound)
  a,b=edge
  for pair in [planar,curved]:
   forward=next(fi for fi in pair if (a,b)in list(zip(faces[fi],faces[fi][1:]+faces[fi][:1])))
   backward=next(fi for fi in pair if fi!=forward)
   c=next(v for v in faces[forward]if v not in edge);d=next(v for v in faces[backward]if v not in edge)
   faces[forward]=[c,a,d];faces[backward]=[c,d,b]
  repairs.append({'method':'tangent-sheet diagonal flips','original_edge_mm':[list(points[a]),list(points[b])],'local_chord_and_separation_bound_mm':bound})
 else:raise RuntimeError('Too many tangent contacts')
 edges,vf=topology();assert all(len(f)==2 for f in edges.values())
 # With manifold edges, each disconnected vertex fan is now a closed cycle.
 splits=[];links=collections.defaultdict(list)
 for ee,fi in edges.items():
  for v in ee:links[v].append(fi)
 for vertex,incident in vf.items():
  adjacent={fi:set()for fi in incident}
  for fi in links[vertex]:
   adjacent[fi[0]].add(fi[1]);adjacent[fi[1]].add(fi[0])
  left=set(incident);components=[]
  while left:
   start=left.pop();group={start};todo=[start]
   while todo:
    for q in adjacent[todo.pop()]:
     if q in left:left.remove(q);group.add(q);todo.append(q)
   components.append(group)
  if len(components)>1:
   for group in components[1:]:
    direction=V()
    for fi in group:direction-=normal(fi)
    assert direction.Length>1e-8;direction.normalize();splits.append((vertex,group,direction))
 for vertex,group,direction in splits:
  target=len(points);points.append(points[vertex]+epsilon*direction)
  for fi in group:faces[fi]=[target if v==vertex else v for v in faces[fi]]
  repairs.append({'method':'closed vertex fan separation','displacement_mm':epsilon})
 if repairs:mesh=Mesh.Mesh([[points[i]for i in f]for f in faces])
 return mesh,repairs

def repair_micro_intersections(mesh,limit=.008):
 """Bounded local facet-vertex relaxation, preserving watertight topology."""
 p0,f0=mesh.Topology;reference=[V(*p)for p in p0];ledger=[]
 for iteration in range(12):
  pairs=mesh.getSelfIntersections()
  if not pairs:return mesh,ledger
  points,faces=mesh.Topology;points=[V(*p)for p in points]
  # Mesh may renumber nodes after a reconstruction. Bound each trial's motion
  # and the cumulative worst-case ledger instead of relying on node numbers.
  a,b=pairs[0][:2];accepted=False;attempts=0
  def nface(fi,pp):
   x,y,z=[pp[i]for i in faces[fi]];return (y-x).cross(z-x)
  for fi in [a,b]:
   n=nface(fi,points);n.normalize();other=nface(b if fi==a else a,points);other.normalize()
   vids=set(faces[fi]);affected=[i for i,f in enumerate(faces)if vids.intersection(f)]
   for direction in [-n,n,-other,other]:
    for delta in [.0001,.00025,.0005,.001,.002,.004]:
     if sum(x['max_vertex_shift_mm']for x in ledger)+delta>limit:continue
     attempts+=1;pp=list(points)
     for v in vids:pp[v]=points[v]+delta*direction
     if any(nface(j,points).dot(nface(j,pp))<=.1*nface(j,points).Length*nface(j,pp).Length for j in affected):continue
     candidate=Mesh.Mesh([[pp[i]for i in f]for f in faces])
     if not candidate.isSolid() or candidate.hasNonManifolds():continue
     result=candidate.getSelfIntersections()
     if len(result)<len(pairs):
      ledger.append({'method':'local self-intersection vertex relaxation','input_intersection_pairs':len(pairs),'output_intersection_pairs':len(result),'facet':fi,'max_vertex_shift_mm':delta,'attempts':attempts,'facet_count_before':len(faces),'facet_count_after':len(candidate.Facets)})
      mesh=candidate;accepted=True;break
    if accepted:break
   if accepted:break
  assert accepted,('Unable to resolve microintersection within bound',len(pairs))
 raise RuntimeError('Microintersection iteration limit')
