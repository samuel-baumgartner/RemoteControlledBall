import os,json,gzip,importlib.util,collections
from pathlib import Path
import trimesh
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely import affinity
R=Path(os.environ['RUN']);B=R.parent/'slicer-validation-20261105T214840Z';sp=importlib.util.spec_from_file_location('a',B/'source/analyze-fast.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
gs=json.loads(gzip.decompress((B/'output/GArmPlateR_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_support-slabs.json.gz').read_bytes()));cs=collections.defaultdict(list)
for g in gs:cs[g['component']].append((g['z']-g['height'],g['z'],shape(g['polygon'])))
results=[]
for release in [.4,.8]:
 mesh=trimesh.load_mesh(R/'output'/f'GArmPlateR-{release:g}-part.stl');cache={}
 def solid(lo,hi):
  k=(round(lo,5),round(hi,5))
  if k not in cache:cache[k]=a.slab(mesh,lo,hi)
  return cache[k]
 def check(ss,c,dx,dy,vertical):
  modelhits=[];supporthits=[]
  for lo,hi,p in ss:
   q=affinity.translate(p,dx,dy);sw=unary_union([a.sweep(t,dx,dy)for t in a.polys(p)]);area=sw.intersection(solid(lo+.00001,hi-.00001)).area
   if area>.0001:modelhits.append([lo,hi,area])
   for cc,other in cs.items():
    if cc==c:continue
    for ll,hh,pp in other:
     if ll<hi-1e-6 and hh>lo+1e-6 and sw.intersection(pp).area>.0001:supporthits.append(cc);break
   ll,hh=(lo+.00001,mesh.bounds[1,2]+1)if vertical=='up'else(-1,hi-.00001);area=q.intersection(solid(ll,hh)).area
   if area>.0001:modelhits.append([ll,hh,area])
   for cc,other in cs.items():
    if cc==c:continue
    if any(l<hh and h>ll and q.intersection(pp).area>.0001 for l,h,pp in other):supporthits.append(cc)
  return dict(native_hit_slabs=len(modelhits),native_examples=modelhits[:2],remaining_support_hits=sorted(set(supporthits)),clear=not(modelhits or supporthits))
 for c,ss in cs.items():
  # Actual whole center/side columns. At most 10 local routes per component/state.
  shifts=[(0,0)]+([(-.8,0),(-2,0)]if c==1 else[(.8,0),(2,0)]if c==2 else[(0,-.8),(0,.8),(0,-2),(0,2)])
  for dx,dy in shifts:
   for vertical in ['up','down']:results.append(dict(release_mm=release,component=c,shift=[dx,dy],exit=vertical,**check(ss,c,dx,dy,vertical)))
 (R/'output/sun-local-exits.json').write_text(json.dumps(dict(routes=results,scope='Bounded whole actual columns only; remaining support included. No arbitrary fractures or direction grid. State0.8 may already be physically obstructed; route results alone cannot authorize actuation.'),indent=2));print('release',release,'clear',sum(x['clear']for x in results if x['release_mm']==release),flush=True)
