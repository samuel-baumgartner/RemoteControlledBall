from pathlib import Path
import os,json,gzip,importlib.util,collections
import numpy as np,trimesh
from shapely.geometry import shape,box,Point,LineString
from shapely.ops import unary_union
from shapely import affinity
R=Path(os.environ['RUN']);B=R.parent/'slicer-validation-20261105T214840Z'
sp=importlib.util.spec_from_file_location('a',B/'source/analyze-fast.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
res={}
for name,steps in [('GArmPlateR',[0,.2,.4,.6,.8]),('BatteryCase',[0,.8,1.6,2.4,3.2])]:
 gs=json.loads(gzip.decompress((B/'output'/f'{name}_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_support-slabs.json.gz').read_bytes()));gs=[dict(g,p=shape(g['polygon'])) for g in gs]
 states=[]
 for release in steps:
  leaf=trimesh.load_mesh(R/'output'/f'{name}-{release:g}-leaves.stl');bb=leaf.bounds;rows=[]
  for g in gs:
   lo=g['z']-g['height'];hi=g['z']
   if hi<bb[0,2] or lo>bb[1,2] or not g['p'].intersects(box(*bb[:, :2].ravel())):continue
   native=a.slab(leaf,lo+1e-5,hi-1e-5);hit=native.intersection(g['p']);
   if hit.area>1e-4:rows.append(dict(component=g['component'],z=[lo,hi],area_mm2=hit.area,xy_bounds=list(hit.bounds)))
  states.append(dict(release_mm=release,intersections=rows,conservative_common_mm3=sum(x['area_mm2']*(x['z'][1]-x['z'][0]) for x in rows)))
 res[name]=dict(states=states,tolerance=dict(export_deflection_mm=.025,support_buffer_mm=.006,slab_inset_mm=.00001),scope='Positive area of leaf/slab projections localizes an obstruction; exact native confirmation follows. No sampled-state absence certifies an actuation sweep.')
 (R/'output/support-flexures.json').write_text(json.dumps(res,indent=2));print(name,[(x['release_mm'],x['conservative_common_mm3'],len(x['intersections'])) for x in states],flush=True)
