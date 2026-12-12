"""Lightweight independent exact binary-STL topology; no CAD or large imports."""
import struct,collections,json,math,hashlib,time
from pathlib import Path
R=Path(__file__).resolve().parent;P=R/'revision_practical_v8';sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest();changed={'PendulumFrame','BatteryCase','CapR','CapL','GArmPlateR'};manifest=json.loads((P/'candidate/print_checks/manifest.json').read_text());entries={x['part']:x for x in manifest['parts']};t=time.monotonic();parts=[]
for name in sorted(changed):
 f=P/'candidate/print_checks'/entries[name]['file'];buf=f.read_bytes();n=struct.unpack_from('<I',buf,80)[0];assert len(buf)==84+50*n;edges=collections.defaultdict(list);vertices=set();parents=list(range(n));volumes=[];areas=[];finite=True;zmin=math.inf
 def root(k):
  while parents[k]!=k:parents[k]=parents[parents[k]];k=parents[k]
  return k
 for i in range(n):
  q=struct.unpack_from('<12fH',buf,84+50*i);vs=[tuple(q[j:j+3])for j in(3,6,9)];finite=finite and all(math.isfinite(x)for v in vs for x in v);vertices.update(vs);zmin=min(zmin,*[v[2]for v in vs]);a,b,c=vs;u=[b[j]-a[j]for j in range(3)];v=[c[j]-a[j]for j in range(3)];cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];areas.append(math.sqrt(sum(x*x for x in cross))/2);volumes.append((a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6)
  for a,b in zip(vs,vs[1:]+vs[:1]):
   key=tuple(sorted((a,b)));edges[key].append((i,1 if(a,b)==key else-1))
 for values in edges.values():
  for i,_ in values[1:]:parents[root(i)]=root(values[0][0])
 op=sum(len(v)==1 for v in edges.values());non=sum(len(v)>2 for v in edges.values());consistent=all(len(v)==2 and v[0][1]+v[1][1]==0 for v in edges.values());components=len({root(i)for i in range(n)});volume=math.fsum(volumes);row={'file':str(f.resolve()),'sha256':sha(f),'vertices':len(vertices),'faces':n,'components':components,'open_edges':op,'nonmanifold_edges':non,'watertight':not op and not non,'winding_consistent':consistent,'volume_mm3':volume,'z_min_mm':zmin,'finite_vertices':finite,'minimum_triangle_area_mm2':min(areas),'degenerate_triangles':sum(a==0 for a in areas)};row['passed']=components==1 and not op and not non and consistent and volume>0 and abs(zmin)<.03 and finite and not row['degenerate_triangles'];assert row['sha256']==entries[name]['sha256'];parts.append(row);print(name,row['passed'],'open',op,'nonmanifold',non,'components',components,flush=True)
oldpath=R/'revision_integral_v8/print_audit/topology.json';old=json.loads(oldpath.read_text());inherited=[]
for z in old['parts']:
 name=Path(z['file']).stem
 if name not in entries or name in changed:continue
 assert z['passed']and z['sha256']==entries[name]['sha256']==sha(P/'candidate/print_checks'/entries[name]['file']);z['inherited_exact_mesh_proof_sha256']=sha(oldpath);inherited.append(z)
assert len(inherited)==20 and len(parts)==5
r={'parts':inherited+parts,'passed':all(z['passed']for z in parts),'checker_sha256':sha(__file__),'inherited_exact_mesh_count':20,'scope':'Exact binary-STL edge incidence, directed winding, edge-connected faces, finite coordinates, signed volume and bed position. Native CAD/mesh source unchanged except separately bounded seam triangle; excludes triangle self-intersection and print strength.','runtime_seconds':time.monotonic()-t};out=P/'print_audit';out.mkdir(exist_ok=True);(out/'topology.json').write_text(json.dumps(r,indent=2)+'\n');print('TOPOLOGY',r['passed'],'seconds',r['runtime_seconds'])
