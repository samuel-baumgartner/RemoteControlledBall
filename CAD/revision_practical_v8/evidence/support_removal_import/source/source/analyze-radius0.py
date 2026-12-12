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
 occ={};forbidden={};reviews=[];geoms=[]
 for ci,ids in enumerate(components.values()):
  print('COMPONENT',name,ci,'nodes',len(ids),flush=True)
  # Complete deposited component swept in 4 horizontal directions, conservative mesh slab collision.
  failures={};clear=[];margins={};initial=0;nodeclear={i:[] for i in ids}
  for i in ids:
   n=nodes[i];key=(n['z'],n['h'])
   if key not in occ:occ[key]=slab(mesh,n['z']-n['h']-.005,n['z']+.005)
   initial+=n['p'].intersection(occ[key]).area
  for direction,(dx,dy) in dict(left=(-300,0),right=(300,0),front=(0,-300),back=(0,300)).items():
   worst=0;blocked=[];clearance=1e9
   for i in ids:
    n=nodes[i];fk=(n['z'],n['h'],direction)
    if fk not in forbidden:forbidden[fk]=unary_union([sweep(q.simplify(0),-dx,-dy) for q in polys(occ[(n['z'],n['h'])])])
    solid=forbidden[fk];area=n['p'].intersection(solid).area;clearance=min(clearance,n['p'].distance(solid));worst=max(worst,area)
    if area>.0001:blocked.append(i)
    else:nodeclear[i].append(direction)
   if not blocked:clear.append(direction);margins[direction]=clearance
   else:failures[direction]=dict(blocked_slabs=len(blocked),max_collision_area_mm2=worst)
  # Whole-piece vertical sweeps use projected solid from initial slab through exterior.
  for direction in ([] if clear else ['up','down']):
   worst=0
   for i in ids:
    n=nodes[i];lo,hi=(n['z']-n['h']-.005,mesh.bounds[1,2]+.01) if direction=='up' else (mesh.bounds[0,2]-.01,n['z']+.005)
    area=n['p'].intersection(slab(mesh,lo,hi)).area;worst=max(worst,area)
    if worst>.002:break
   if worst<=.002:clear.append(direction)
   else:failures[direction]=dict(max_collision_area_mm2=worst)
  zz=[nodes[i]['z'] for i in ids];u=unary_union([nodes[i]['p'] for i in ids]);iface=sum(nodes[i]['interface'] for i in ids);vol=sum(nodes[i]['p'].area*nodes[i]['h'] for i in ids)
  reviews.append(dict(component=ci,slab_nodes=len(ids),z_range=[min(nodes[i]['z']-nodes[i]['h'] for i in ids),max(zz)],xy_bounds=list(u.bounds),interface_area_sum_mm2=iface,conservative_volume_mm3=vol,clear_whole_component_sweeps=clear,clear_sweep_xy_clearance_mm=margins,blocked_directions=failures,slab_piece_removal_candidates=[dict(z=nodes[i]['z'],height=nodes[i]['h'],xy_bounds=list(nodes[i]['p'].bounds),clear_directions=nodeclear[i]) for i in ids] if not clear else [],initial_slab_projection_overlap_mm2=initial,disposition='axial_translation_clear_conservative_slab_model' if clear else 'needs_segmentation_or_nonaxial_removal_not_proven'))
  geoms.extend(dict(component=ci,z=nodes[i]['z'],height=nodes[i]['h'],interface_area=nodes[i]['interface'],polygon=mapping(nodes[i]['p'])) for i in ids)
 # Relate exact prior native Frame targets to nearby actual deposited interfaces, accounting for XY centering.
 features=[]
 if name=='PendulumFrame':
  for f in json.loads((R.parent/'slicer-validation-20261105T214840Z/evidence/summary.json').read_text())['native_feature_review']:
   x,y,z=f['world_mm'];target=np.array([-z+69.36717224121094+shift[0],y+67.90538787841797+shift[1],x+76.69999694824219]);near=[]
   from shapely.geometry import Point
   for ci,ids in enumerate(components.values()):
    d=min((math.hypot(nodes[i]['p'].distance(Point(target[:2])),nodes[i]['z']+.2-target[2]) for i in ids if nodes[i]['interface']>0),default=1e9)
    if d<3:near.append(dict(component=ci,distance_to_interface_mm=d))
   features.append(dict(key=f['key'],features=f['construction_features'],gcode_target_mm=target.tolist(),nearby_actual_support_components=near))
 data=dict(part=name,file=path.name,arc_chord_error_mm=.005,buffer_margin_mm=.006,mesh_xy_translation=shift.tolist(),support_segments=count['Support material'],interface_segments=count['Support material interface'],extrusion_mm=dict(extrusion),layers=len(layers),nodes=len(nodes),components=reviews,features=features,stats=stats,config=cfg,seconds=time.time()-start,limitations=['Conservative slab projection can reject feasible diagonal or rotating removal. Blocked axial sweeps do not prove trapped supports.','Connectivity assumes touching deposited slabs bond; corner contacts are conservative. Breakaway and fragmentation forces are unmeasured.','Horizontal continuous sweeps evaluated equivalently by intersecting support with reverse-swept mesh slab; .0001mm2 tolerance. Vertical directions tested only if horizontal sweep fails. No general articulation search.'])
 save(path.stem+'_refined-analysis.json',data)
 with gzip.open(R/'output'/(path.stem+'_refined-support-slabs.json.gz'),'wt') as f:json.dump(geoms,f)
 print('COMPLETE',name,len(reviews),sum(bool(x['clear_whole_component_sweeps']) for x in reviews),flush=True)
if __name__=='__main__':
 import sys
 for p in sorted((R/'output').glob(sys.argv[1] if len(sys.argv)>1 else '*baseline*.gcode')):
  if not (R/'output'/(p.stem+'_refined-analysis.json')).exists():analyze(p)
