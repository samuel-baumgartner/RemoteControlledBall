from geometry import *
import itertools,time,math
D=open_source();F=fixed(D);points=[];summary={}
for n,s in F.items():
 if n.startswith('Shell'):continue
 b=s.BoundBox
 print('START',n,'faces',len(s.Faces),flush=True)
 if min(abs(b.XMin),abs(b.XMax))>98:continue
 p=[];nf=len(s.Faces)
 # Full volumetric samples, no surface-only containment shortcut.
 for x,y,z in itertools.product(range(math.ceil(max(-94,b.XMin)),math.floor(min(94,b.XMax))+1,4),range(math.ceil(max(-94,b.YMin)),math.floor(min(94,b.YMax))+1,4),range(math.ceil(max(-94,b.ZMin)),math.floor(min(94,b.ZMax))+1,4)):
  if nf<500 and s.isInside(V(x,y,z),1e-6,True):p.append([x,y,z])
 p.extend([list(v.Point) for v in s.Vertexes if v.Point.Length<96])
 # Dedup rounded tessellation vertices; actual validation will use exact BREPs.
 vv,_=s.tessellate(0.8)
 p.extend([list(v) for v in vv if v.Length<96])
 p=list({tuple(round(c,1) for c in v):v for v in p}.values())
 summary[n]=len(p);points.extend(p)
 print(n,len(p),flush=True)
(P/'scratch/fixed-points.json').write_text(json.dumps({'points':points,'summary':summary}))
for n,s in motors(D).items():
 s.exportBrep(str(P/'scratch'/f'{n}.brep'))
print('TOTAL',len(points),flush=True)
