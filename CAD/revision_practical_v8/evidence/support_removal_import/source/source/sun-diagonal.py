import pathlib,sys,os,json,gzip,math,collections,time,importlib.util
R=pathlib.Path(__file__).resolve().parents[1];B=R.parent/'slicer-validation-20261105T214840Z'
import numpy as np,trimesh,shapely
from shapely.geometry import shape,box,Point,LineString,mapping
from shapely.ops import unary_union
spec=importlib.util.spec_from_file_location('a',B/'source/analyze-fast.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
name=sys.argv[1];start=time.time();suffix='refined-' if name=='PendulumFrame' else ''
d=json.loads((B/'output'/f'{name}_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_{suffix}analysis.json').read_text());mesh=trimesh.load_mesh(B/'input/meshes'/f'{name}.stl');mesh.apply_translation([*d['mesh_xy_translation'],0])
gs=json.loads(gzip.decompress((B/'output'/f'{name}_baseline_DIAGNOSTIC_NOT_FOR_PRINTER_{suffix}support-slabs.json.gz').read_bytes()))
# 5x5mm XY, <=5mm Z envelope. Every actual finite deposited polygon is retained, no volume sampling.
bands=collections.defaultdict(list)
for g in gs:
 lo=g['z']-g['height'];hi=g['z'];k=int(round(hi*10000));bands[(k,g['component'])].append((lo,hi,shape(g['polygon'])))
fr=[]
for (k,c),gg in sorted(bands.items()):
 u=unary_union([v[2] for v in gg]);x0,y0,x1,y1=u.bounds
 for x in np.arange(math.floor(x0/5)*5,x1,5):
  for y in np.arange(math.floor(y0/5)*5,y1,5):
   cell=box(x,y,x+5,y+5);ss=[(l,h,p.intersection(cell)) for l,h,p in gg if p.intersects(cell)];ss=[(l,h,p) for l,h,p in ss if p.area>1e-9]
   if ss:fr.append(dict(id=len(fr),component=c,lo=min(v[0] for v in ss),hi=max(v[1] for v in ss),p=unary_union([v[2] for v in ss]),ss=ss,k=k))
prev=json.loads((R/'output'/f'{name}-layer-peel.json').read_text());keep={(v['component'],tuple(round(x,5) for x in v['bounds'])) for v in prev['remaining']}
fr=[f for f in fr if (f['component'],tuple(round(x,5) for x in [*f['p'].bounds,f['lo'],f['hi']])) in keep]
for i,f in enumerate(fr):f['id']=i
print(name,'fragments',len(fr),flush=True)
D={str(deg):(300*math.cos(math.radians(deg)),300*math.sin(math.radians(deg))) for deg in range(0,360,45)};solid={};forbid={};paths={};candidate={};raw=[]
# Use real support slab interior, not expanded neighbouring model layer. Contact at coincident horizontal surfaces is not penetration.
for k in sorted(set(f['k'] for f in fr)):
 ff=[f for f in fr if f['k']==k];lo=min(f['lo'] for f in ff);hi=max(f['hi'] for f in ff)
 # band projection is deliberately conservative; later per-slab refinement resolves false inter-height occlusion.
 solid[k]=a.slab(mesh,lo+.00001,hi-.00001)
 for dn,(dx,dy) in D.items():forbid[k,dn]=unary_union([a.sweep(q,-dx,-dy) for q in a.polys(solid[k])])
 for f in ff:
  candidate[f['id']]=[dn for dn in D if f['p'].intersection(forbid[k,dn]).area<=.0001]
 print(name,'band',k,'axis candidates',sum(bool(candidate[f['id']]) for f in ff),flush=True)
for f in fr:
 for vd in ['up','down']:
  lo,hi=(f['lo']+.00001,mesh.bounds[1,2]+1) if vd=='up' else (mesh.bounds[0,2]-1,f['hi']-.00001)
  vk=('vc',round(lo,6),round(hi,6))
  if vk not in solid:solid[vk]=a.slab(mesh,lo,hi)
  if f['p'].intersection(solid[vk]).area<=.0001:candidate[f['id']].append(vd)
remaining=set(range(len(fr)));order=[];failtools=0
for phase in range(len(fr)+1):
 progress=0
 for i in sorted(remaining, key=lambda i:(-fr[i]['hi'],fr[i]['component'],i)):
  f=fr[i];p=f['p'];accepted=None
  others=[g for g in fr if g['id'] in remaining and g['id']!=i and g['lo']<f['hi']-1e-6 and g['hi']>f['lo']+1e-6];obs=unary_union([g['p'] for g in others])
  for dn in candidate[i]:
   if dn in ['up','down']:
    l,h=(f['lo']+.00001,mesh.bounds[1,2]+1) if dn=='up' else (mesh.bounds[0,2]-1,f['hi']-.00001)
    if any(p.intersection(g['p']).area>.0001 for g in fr if g['id'] in remaining and g['id']!=i and g['lo']<h-1e-6 and g['hi']>l+1e-6):continue
    pp=[]
    for q in a.polys(p):pp += [q.representative_point(),q.centroid]+[Point(v) for v in list(q.exterior.coords)[::max(1,len(q.exterior.coords)//12)]]
    z=f['hi'] if dn=='up' else f['lo'];end=mesh.bounds[1,2]+1 if dn=='up' else mesh.bounds[0,2]-1
    if abs(end-z)>60:continue
    mk=('verticaltool',round(z,5),dn)
    if mk not in solid:solid[mk]=a.slab(mesh,z+.00001,end) if dn=='up' else a.slab(mesh,end,z-.00001)
    so=unary_union([g['p'] for g in fr if g['id'] in remaining and g['id']!=i and g['lo']<max(z,end) and g['hi']>min(z,end)])
    for pt in pp:
     disk=pt.buffer(.65,quad_segs=12)
     clear=True
     # Hemisphere nose:7 finite conservative axial slices, cylinder behind. Native and support both tested.
     sign=1 if dn=='up' else -1
     for aa,bb in [(j*.65/7,(j+1)*.65/7) for j in range(7)]+[(.65,abs(end-z))]:
      rad=math.sqrt(max(0,.65**2-(.65-bb)**2)) if bb<=.65 else .65
      slabdisk=pt.buffer(rad,quad_segs=12);ll,hh=sorted((z+sign*aa,z+sign*bb));kk=('nose',round(ll,6),round(hh,6))
      if kk not in solid:solid[kk]=a.slab(mesh,ll+1e-6,hh-1e-6)
      if slabdisk.intersection(solid[kk]).area>.0001 or any(slabdisk.intersection(g['p']).area>.0001 for g in fr if g['id'] in remaining and g['id']!=i and g['lo']<hh-1e-6 and g['hi']>ll+1e-6):clear=False;break
     if clear:
      accepted=dict(direction=dn,pick_tip=[pt.x,pt.y,z],pick_shaft_end=[pt.x,pt.y,end]);break
    if accepted:break
    continue
   dx,dy=D[dn];sw=unary_union([a.sweep(q,dx,dy) for q in a.polys(p)])
   if sw.intersection(obs).area>.0001:continue
   # A 1.3mm cylindrical pick, exposed 60mm shaft, approaches the outward edge.
   # Check entire finite shaft, against native and ALL still-present support, not just this band.
   x0,y0,x1,y1=p.bounds
   if dx:line=LineString([(x0-1 if dx<0 else x1+1,y0-2),(x0-1 if dx<0 else x1+1,y1+2)]);axis=0
   else:line=LineString([(x0-2,y0-1 if dy<0 else y1+1),(x1+2,y0-1 if dy<0 else y1+1)]);axis=1
   # extremal edge vertices and mid-edge points, finite shaft checked at each; not treated as a full strategy alone.
   pts=[]
   for q in a.polys(p):
    cc=list(q.exterior.coords)
    pts += cc+[((v[0]+w[0])/2,(v[1]+w[1])/2) for v,w in zip(cc,cc[1:])]
   pts=sorted(pts,key=lambda t: t[axis]*(1 if (dx<0 or dy<0) else -1))[:30]
   zs=sorted(set([round((f['lo']+f['hi'])/2,5),round(f['lo']+.66,5),round(f['hi']-.66,5)]))
   for z in zs:
    if not f['lo']<=z<=f['hi']:continue
    mk=('tool',round(z,5));
    if mk not in solid:solid[mk]=a.slab(mesh,z-.65,z+.65)
    so=unary_union([g['p'] for g in fr if g['id'] in remaining and g['id']!=i and g['lo']<z+.65 and g['hi']>z-.65])
    for pt in pts:
     # Tip at support edge; the target is deliberately permitted to contact the pick. Other support must remain clear.
     unit=np.array([dx,dy])/300;tip=np.array(pt)+unit*.65;shaft=LineString([tip,tip+unit*60]).buffer(.65,quad_segs=12)
     if shaft.intersection(solid[mk]).area>.0001 or shaft.intersection(so).area>.0001:continue
     accepted=dict(direction=dn,pick_tip=[*tip,z],pick_shaft_end=[*(tip+unit*60),z]);break
    if accepted:break
   if accepted:break
  if accepted:
   order.append(dict(sequence=len(order),fragment=i,component=f['component'],bounds=[*p.bounds,f['lo'],f['hi']],area=p.area,**accepted));remaining.remove(i);progress+=1
 if not progress:break
 print(name,'phase',phase,'removed',progress,'left',len(remaining),flush=True)
result=dict(part=name,fragment_envelope_mm=[5,5,5.3],tool='1.3mm diameter cylindrical pick; 60mm exposed shaft; no cutter jaws assumed',intersection_tolerance_mm2=.0001,model='conservative mesh band projections; slab interior 0.00001mm inset only for planar touching contacts',order=order,remaining=[dict(id=i,component=fr[i]['component'],bounds=[*fr[i]['p'].bounds,fr[i]['lo'],fr[i]['hi']],candidate_model_exits=candidate[i]) for i in sorted(remaining)],fragments=len(fr),seconds=time.time()-start,limitation='Grid boundary fracture accessibility is NOT established by a pick contact alone. This is an ordered transport-and-pick-contact candidate, not yet a validated cutting plan.')
(R/'output'/f'{name}-diagonal-peel.json').write_text(json.dumps(result,indent=2));print('DONE',name,len(order),len(remaining),flush=True)
