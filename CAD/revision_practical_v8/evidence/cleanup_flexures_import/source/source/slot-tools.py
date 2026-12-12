import os,json,gzip,importlib.util
from pathlib import Path
import trimesh
from shapely.geometry import shape,Point,LineString
from shapely.ops import unary_union
R=Path(os.environ['RUN']);B=R.parent/'slicer-validation-20261105T214840Z';sp=importlib.util.spec_from_file_location('a',B/'source/analyze-fast.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
gs=json.loads(gzip.decompress((B/'output/GArmPlateR_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_support-slabs.json.gz').read_bytes()));rows=[]
for release in [0,.4]:
 mesh=trimesh.load_mesh(R/'output'/f'GArmPlateR-{release:g}-part.stl')
 for c,x in [(1,117.8845),(2,132.0845)]:
  for z in [5,10,11]:
   model=a.slab(mesh,z-.65,z+.65)
   for side,y,far in [('front',102.46,45),('back',107.54,165)]:
    shaft=LineString([(x,far),(x,y)]).buffer(.65,quad_segs=16);native=shaft.intersection(model).area;support=[]
    for g in gs:
     if g['z']>z-.65 and g['z']-g['height']<z+.65:
      ar=shaft.intersection(shape(g['polygon'])).area
      if ar>.0001:support.append(dict(component=g['component'],z=g['z'],area=ar))
    rows.append(dict(release=release,target_component=c,contact_z=z,approach=side,diameter_mm=1.3,shaft_length_mm=abs(far-y),native_swept_projection_area_mm2=native,support_hits=support,clear=native<.0001 and not support))
(R/'output/slot-tools.json').write_text(json.dumps(dict(routes=rows,scope='24 finite feature-local 1.3mm pick approaches to actual side-column peel edges, nominal/0.4mm release; native slab conservative. Failure does not exclude all angled tools or finer fractures.'),indent=2));print('DONE clear',sum(x['clear']for x in rows),flush=True)
