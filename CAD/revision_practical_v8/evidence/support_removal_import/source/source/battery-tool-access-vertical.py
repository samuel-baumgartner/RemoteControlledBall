exec(open(__file__.replace('battery-tool-access-vertical.py','whole-routes.py')).read().split('left=set(cs)')[0])
route=json.loads((R/'output/BatteryCase-whole-routes.json').read_text());left=set(cs);out=[]
for step in route['order']:
 c=step['component'];others=[v for cc in left if cc!=c for v in cs[cc]];found=None;ss=cs[c];lo=min(v[0] for v in ss);hi=max(v[1] for v in ss)
 # Try all cardinal approaches at actual complete support polygons, with full finite shaft collision checks.
 for l,h,p in sorted(ss,key=lambda v:abs((v[0]+v[1])/2-(lo+hi)/2)):
  z=(l+h)/2;ob=solid(z-.65,z+.65)
  for unit in [np.array([0,-1]),np.array([0,1]),np.array([-1,0]),np.array([1,0])]:
   pts=[]
   for q in a.polys(p):pts+=list(q.exterior.coords)[::max(1,len(q.exterior.coords)//24)]
   pts=sorted(pts,key=lambda v:-np.dot(v,unit))[:12]
   for pt in pts:
    tip=np.array(pt)+unit*.65;end=tip+unit*60
    if mesh.bounds[0,0]<=end[0]<=mesh.bounds[1,0] and mesh.bounds[0,1]<=end[1]<=mesh.bounds[1,1]:continue
    tool=LineString([tip,end]).buffer(.65,quad_segs=12)
    if tool.intersection(ob).area>.0001:continue
    if any(tool.intersection(pp).area>.0001 for ll,hh,pp in others if ll<z+.65 and hh>z-.65):continue
    found=dict(tip=[*tip,z],end=[*end,z]);break
   if found:break
  if found:break
 if not found:
  for l,h,p in ss[::-1]:
   ob=solid(h+.00001,mesh.bounds[1,2]+1)
   for q in a.polys(p):
    for pt in list(q.exterior.coords)[::max(1,len(q.exterior.coords)//24)]:
     for dx,dy in [(0,0),(-.65,0),(.65,0),(0,-.65),(0,.65)]:
      center=Point(pt[0]+dx,pt[1]+dy);disk=center.buffer(.65,quad_segs=12)
      if disk.intersection(ob).area>.0001:continue
      if any(disk.intersection(pp).area>.0001 for ll,hh,pp in others if ll<mesh.bounds[1,2]+1 and hh>h+.00001):continue
      found=dict(tip=[center.x,center.y,h+.65],end=[center.x,center.y,mesh.bounds[1,2]+1],approach='from above; lower hemispherical tip tangent to support top');break
     if found:break
    if found:break
   if found:break
 out.append(dict(component=c,tool=found));print(c,found,flush=True);left.remove(c)
(R/'output/BatteryCase-whole-tool-access-vertical.json').write_text(json.dumps(out,indent=2))
