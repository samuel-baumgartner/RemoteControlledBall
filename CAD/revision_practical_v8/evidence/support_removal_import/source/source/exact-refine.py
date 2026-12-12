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
 lo=g['z']-g['height'];hi=g['z'];k=int(math.floor((lo+1e-6)/5));bands[(k,g['component'])].append((lo,hi,shape(g['polygon'])))
prev=json.loads((R/'output'/f'{name}-ordered-peel.json').read_text());keep={(v['component'],int(math.floor((v['bounds'][4]+1e-6)/5)),int(math.floor((v['bounds'][0]+1e-6)/5)),int(math.floor((v['bounds'][1]+1e-6)/5))) for v in prev['remaining']}
fr=[]
for (k,c),gg in sorted(bands.items()):
 u=unary_union([v[2] for v in gg]);x0,y0,x1,y1=u.bounds
 for x in np.arange(math.floor(x0/5)*5,x1,5):
  for y in np.arange(math.floor(y0/5)*5,y1,5):
   if (c,k,int(round(x/5)),int(round(y/5))) not in keep:continue
   cell=box(x,y,x+5,y+5);ss=[(l,h,p.intersection(cell)) for l,h,p in gg if p.intersects(cell)];ss=[(l,h,p) for l,h,p in ss if p.area>1e-9]
   if ss:fr.append(dict(id=len(fr),component=c,lo=min(v[0] for v in ss),hi=max(v[1] for v in ss),p=unary_union([v[2] for v in ss]),ss=ss,k=k))
print(name,'fragments',len(fr),flush=True)
D={'left':(-300,0),'right':(300,0),'front':(0,-300),'back':(0,300)};solid={};forbid={};paths={};candidate={};raw=[]
# Use real support slab interior, not expanded neighbouring model layer. Contact at coincident horizontal surfaces is not penetration.
from shapely.strtree import STRtree
print('REFINING native slab geometry',flush=True)
for f in fr:
 candidate[f['id']]=[]
 for dn,(dx,dy) in D.items():
  clear=True
  for lo,hi,p in f['ss']:
   key=round(lo,5),round(hi,5),dn
   if key not in forbid:
    mk=key[:2]
    if mk not in solid:solid[mk]=a.slab(mesh,lo+.00001,hi-.00001)
    forbid[key]=unary_union([a.sweep(q,-dx,-dy) for q in a.polys(solid[mk])])
   if p.intersection(forbid[key]).area>.0001:clear=False;break
  if clear:candidate[f['id']].append(dn)
 if f['id']%100==0:print('refined',f['id'],'/',len(fr),flush=True)
from shapely.strtree import STRtree
index=STRtree([f['p'] for f in fr]);remaining=set(range(len(fr)));order=[];failtools=0
for phase in range(len(fr)+1):
 progress=0
 for i in sorted(remaining, key=lambda i:(-fr[i]['hi'],fr[i]['component'],i)):
  f=fr[i];p=f['p'];accepted=None

  for dn in candidate[i]:
   dx,dy=D[dn];sw=unary_union([a.sweep(q,dx,dy) for q in a.polys(p)])
   if any(sw.intersection(fr[j]['p']).area>.0001 for j in index.query(sw) if j in remaining and j!=i and fr[j]['lo']<f['hi']-1e-6 and fr[j]['hi']>f['lo']+1e-6):continue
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

    for pt in pts:
     # Tip at support edge; the target is deliberately permitted to contact the pick. Other support must remain clear.
     unit=np.array([dx,dy])/300;tip=np.array(pt)+unit*.65;shaft=LineString([tip,tip+unit*60]).buffer(.65,quad_segs=12)
     if shaft.intersection(solid[mk]).area>.0001 or any(shaft.intersection(fr[j]['p']).area>.0001 for j in index.query(shaft) if j in remaining and j!=i and fr[j]['lo']<z+.65 and fr[j]['hi']>z-.65):continue
     accepted=dict(direction=dn,pick_tip=[*tip,z],pick_shaft_end=[*(tip+unit*60),z]);break
    if accepted:break
   if accepted:break
  if accepted:
   order.append(dict(sequence=len(order),fragment=i,component=f['component'],bounds=[*p.bounds,f['lo'],f['hi']],area=p.area,**accepted));remaining.remove(i);progress+=1
 (R/'output'/f'{name}-peel-checkpoint.json').write_text(json.dumps(dict(order=order,remaining_count=len(remaining))))
 if not progress:break
 print(name,'phase',phase,'removed',progress,'left',len(remaining),flush=True)
result=dict(part=name,fragment_envelope_mm=[5,5,5.3],tool='1.3mm diameter cylindrical pick; 60mm exposed shaft; no cutter jaws assumed',intersection_tolerance_mm2=.0001,model='conservative mesh band projections; slab interior 0.00001mm inset only for planar touching contacts',order=order,remaining=[dict(id=i,component=fr[i]['component'],bounds=[*fr[i]['p'].bounds,fr[i]['lo'],fr[i]['hi']],candidate_model_exits=candidate[i]) for i in sorted(remaining)],fragments=len(fr),seconds=time.time()-start,limitation='Grid boundary fracture accessibility is NOT established by a pick contact alone. This is an ordered transport-and-pick-contact candidate, not yet a validated cutting plan.')
(R/'output'/f'{name}-exact-refine.json').write_text(json.dumps(result,indent=2));print('DONE',name,len(order),len(remaining),flush=True)
