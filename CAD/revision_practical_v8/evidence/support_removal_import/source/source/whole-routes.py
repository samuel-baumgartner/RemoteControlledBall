import pathlib,sys,os,json,gzip,math,collections,time,importlib.util
R=pathlib.Path(__file__).resolve().parents[1];B=R.parent/'slicer-validation-20261105T214840Z'
import numpy as np,trimesh
from shapely.geometry import shape,Point,LineString
from shapely.ops import unary_union
from shapely import affinity
sp=importlib.util.spec_from_file_location('a',B/'source/analyze-fast.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
name=sys.argv[1];d=json.loads((B/'output'/f'{name}_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_analysis.json').read_text());mesh=trimesh.load_mesh(B/'input/meshes'/f'{name}.stl');mesh.apply_translation([*d['mesh_xy_translation'],0]);gs=json.loads(gzip.decompress((B/'output'/f'{name}_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_support-slabs.json.gz').read_bytes()));cs=collections.defaultdict(list)
for g in gs:cs[g['component']].append((g['z']-g['height'],g['z'],shape(g['polygon'])))
cache={}
def solid(lo,hi):
 k=round(lo,6),round(hi,6)
 if k not in cache:cache[k]=a.slab(mesh,lo,hi)
 return cache[k]
def hit(ss,others,dx,dy,v=None):
 for l,h,p in ss:
  q=affinity.translate(p,dx,dy)
  if not v:
   sw=unary_union([a.sweep(t,dx,dy) for t in a.polys(p)])
   if sw.intersection(solid(l+.00001,h-.00001)).area>.0001:return True
   for ll,hh,pp in others:
    if ll<h-1e-6 and hh>l+1e-6 and sw.intersection(pp).area>.0001:return True
  else:
   lo,hi=(l+.00001,mesh.bounds[1,2]+1) if v=='up' else (mesh.bounds[0,2]-1,h-.00001)
   if q.intersection(solid(lo,hi)).area>.0001:return True
   for ll,hh,pp in others:
    if ll<hi and hh>lo and q.intersection(pp).area>.0001:return True
 return False
left=set(cs);order=[];trials=[]
for phase in range(len(cs)):
 progress=False
 for c in sorted(left):
  ss=cs[c];other=[v for cc in left if cc!=c for v in cs[cc]];route=None
  for v in ['down','up']:
   if not hit(ss,other,0,0,v):route=dict(shift=[0,0],vertical=v);break
  if not route:
   for dn,dx,dy in [('left',-300,0),('right',300,0),('front',0,-300),('back',0,300)]:
    if not hit(ss,other,dx,dy):route=dict(shift=[dx,dy],vertical=None,direction=dn);break
  if not route:
   # Whole hook towers and terminal films: finite lateral displacement, then vertical exit.
   for dist in [1,2,3,5,8,12,16,24]:
    for dx,dy in [(dist,0),(-dist,0),(0,dist),(0,-dist)]:
     if hit(ss,other,dx,dy):continue
     for v in ['up','down']:
      if not hit(ss,other,dx,dy,v):route=dict(shift=[dx,dy],vertical=v);break
     if route:break
    if route:break
  trials.append(dict(component=c,phase=phase,route=route))
  if route:
   order.append(dict(component=c,route=route,z=[min(v[0] for v in ss),max(v[1] for v in ss)],xy=list(unary_union([v[2] for v in ss]).bounds)));left.remove(c);progress=True;print(name,'removed',c,route,flush=True)
 if not progress:break
out=dict(part=name,order=order,remaining=sorted(left),trials=trials,model_tolerance_mm2=.0001,slab_inset_mm=.00001,scope='Whole finite components against native mesh and all remaining supports. Contact detachment and tool access require separate validation.')
(R/'output'/f'{name}-whole-routes.json').write_text(json.dumps(out,indent=2));print('DONE',name,sorted(left),flush=True)
