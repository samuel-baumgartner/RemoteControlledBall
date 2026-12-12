import pathlib,json,re,math,collections,gzip,time
import numpy as np,trimesh,shapely
from shapely.geometry import Polygon,LineString,MultiLineString,GeometryCollection,mapping
from shapely.ops import unary_union,polygonize
from shapely.strtree import STRtree
from shapely import affinity
R=pathlib.Path(__file__).resolve().parents[1]
def save(n,d):(R/'output'/n).write_text(json.dumps(d,indent=2))
def polys(p):
 if p.geom_type=='Polygon':return [p]
 return [g for g in getattr(p,'geoms',[]) if g.geom_type=='Polygon']
def clip(t,z,above):
 out=[]
 for a,b in zip(t,t[1:]+t[:1]):
  fa=(a[2]-z)*(1 if above else -1);fb=(b[2]-z)*(1 if above else -1)
  if fa>=0:out.append(a)
  if (fa>=0)!=(fb>=0):out.append((np.array(a)+(np.array(b)-a)*fa/(fa-fb)).tolist())
 return out
# Conservative XY projection of all mesh solid in a vertical slab: filled middle section plus projected clipped boundary triangles.
def slab(mesh,lo,hi):
 tri=mesh.triangles; active=tri[(tri[:,:,2].min(1)<=hi)&(tri[:,:,2].max(1)>=lo)];q=[]
 for t in active:
  t=clip(t.tolist(),lo,True);t=clip(t,hi,False) if t else []
  if len(t)>2:
   p=Polygon(np.array(t)[:,:2]);
   if p.area>1e-10:q.append(p)
 lines=trimesh.intersections.mesh_plane(mesh,[0,0,1],[0,0,(lo+hi)/2])
 if len(lines):
  # Nested boundaries: use parity to avoid filling holes.
  rings=list(polygonize([LineString(np.round(l[:,:2],8)) for l in lines]));filled=GeometryCollection()
  for p in sorted(rings,key=lambda p:-p.area):filled=filled.symmetric_difference(Polygon(p.exterior))
  q.append(filled)
 return unary_union(q)
def sweep(p,dx,dy):
 q=[p,affinity.translate(p,dx,dy)]
 for ring in [p.exterior]+list(p.interiors):
  pts=list(ring.coords)
  for a,b in zip(pts,pts[1:]):
   v=Polygon([a,b,(b[0]+dx,b[1]+dy),(a[0]+dx,a[1]+dy)])
   if v.area>1e-10:q.append(v)
 return unary_union(q)
def analyze(path):
 start=time.time();name=path.stem.split('_')[0];mesh=trimesh.load_mesh(R.parent/'slicer-validation-20261105T214840Z/input/meshes'/f'{name}.stl');shift=np.array([125,105])-mesh.bounds[:,:2].mean(0);mesh.apply_translation([*shift,0]);groups=collections.defaultdict(list);ints=collections.defaultdict(list)
 pos={'X':0.,'Y':0.,'Z':0.,'E':0.};relative=True;kind='';h=.2;w=.4;count=collections.Counter();stats=[];cfg={};extrusion=collections.Counter();arcs=0
 for line in path.open():
  if line.startswith(';TYPE:'):kind=line.strip()[6:]
  if line.startswith(';HEIGHT:'):h=float(line.split(':')[1])
  if line.startswith(';WIDTH:'):w=float(line.split(':')[1])
  if line.startswith('; ') and ' = ' in line:
   k,v=line[2:].rstrip('\n').split(' = ',1);cfg[k]=v
   if any(x in k for x in ['filament used','estimated printing time','total filament']):stats.append(line.strip()[2:])
  s=line.split(';')[0].strip();cmd=s.split(' ')[0]
  if cmd=='M83':relative=True
  if cmd=='M82':relative=False
  vals={k:float(v) for k,v in re.findall(r'([XYZEIJ])(-?(?:\d*\.)?\d+)',s)}
  if cmd=='G92':pos.update({k:v for k,v in vals.items() if k in pos});continue
  if cmd not in ['G0','G1','G2','G3']:continue
  end={k:vals.get(k,pos[k]) for k in pos};e=vals.get('E',0) if relative else end['E']-pos['E'];a=np.array([pos['X'],pos['Y']]);b=np.array([end['X'],end['Y']]);points=[a,b]
  if cmd in ['G2','G3'] and ('I' in vals or 'J' in vals):
   c=a+np.array([vals.get('I',0),vals.get('J',0)]);rad=np.linalg.norm(a-c);aa=math.atan2(*(a-c)[::-1]);bb=math.atan2(*(b-c)[::-1]);ang=(bb-aa)%(2*math.pi) if cmd=='G3' else -((aa-bb)%(2*math.pi));n=max(2,int(math.ceil(abs(ang)/max(.001,2*math.acos(max(-1,1-.005/max(rad,.005)))))));points=[c+rad*np.array([math.cos(t),math.sin(t)]) for t in np.linspace(aa,aa+ang,n+1)];points[-1]=b;arcs+=1
  length=sum(np.linalg.norm(y-x) for x,y in zip(points,points[1:]))
  if e>0 and length>1e-6:
   count[kind]+=1;extrusion[kind]+=e
   if kind in ['Support material','Support material interface']:
    key=(round(end['Z'],4),round(h,4));p=LineString(points).buffer(w/2+.006,quad_segs=8);groups[key].append(p)
    if kind.endswith('interface'):ints[key].append(p)
  pos.update({k:end[k] for k in ['X','Y','Z']});pos['E']=pos['E']+e if relative else end['E']
 nodes=[];layers=[]
 for key,pp in sorted(groups.items()):
  p=unary_union(pp);ip=unary_union(ints[key]);ids=[]
  for poly in polys(p):
   ids.append(len(nodes));nodes.append(dict(z=key[0],h=key[1],p=poly,interface=poly.intersection(ip).area))
  layers.append((key,ids));print(name,key,len(ids),flush=True)
 parent=list(range(len(nodes)))
 def root(a):
  while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
  return a
 def join(a,b):
  a,b=root(a),root(b)
  if a!=b:parent[b]=a
 for li,(key,ids) in enumerate(layers):
  for prev,pids in layers[:li][::-1]:
   if prev[0]<key[0]-key[1]-.025:break
   if prev[0]>key[0]-.001:continue
   tree=STRtree([nodes[j]['p'] for j in pids])
   for i in ids:
    for j in tree.query(nodes[i]['p'],predicate='intersects'):join(i,pids[j])
 components=collections.defaultdict(list)
 for i in range(len(nodes)):components[root(i)].append(i)
 reviews=[];geoms=[]
 for ci,ids in enumerate(components.values()):
  u=unary_union([nodes[i]['p'] for i in ids]);reviews.append(dict(component=ci,nodes=len(ids),bounds=list(u.bounds),z=[min(nodes[i]['z']-nodes[i]['h'] for i in ids),max(nodes[i]['z'] for i in ids)]));geoms.extend(dict(component=ci,z=nodes[i]['z'],height=nodes[i]['h'],interface_area=nodes[i]['interface'],polygon=mapping(nodes[i]['p'])) for i in ids)
 save(path.stem+'_connectivity.json',dict(part=name,components=reviews,layers=len(layers),support_segments=count['Support material'],interface_segments=count['Support material interface'],config=cfg))
 with gzip.open(R/'output'/(path.stem+'_support-slabs.json.gz'),'wt') as f:json.dump(geoms,f)
 print('COMPLETE',name,len(reviews),flush=True)
if __name__=='__main__':
 import sys
 for p in sorted((R/'output').glob(sys.argv[1] if len(sys.argv)>1 else '*baseline*.gcode')):
  analyze(p)
