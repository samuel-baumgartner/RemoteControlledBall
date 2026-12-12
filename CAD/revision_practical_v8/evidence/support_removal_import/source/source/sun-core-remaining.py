exec(open(__file__.replace('sun-core-remaining.py','whole-routes.py')).read().split('left=set(cs)')[0])
from shapely.geometry import box
from shapely.geometry import box
remaining=json.loads((R/'output/GArmPlateR-layer-peel.json').read_text())['remaining'];old=cs;cs={};labels={}
for c,ss in old.items():
 rr=[]
 for v in remaining:
  if v['component']!=c:continue
  x0,y0,x1,y1,lo,hi=v['bounds']
  for l,h,p in ss:
   if abs(l-lo)<1e-5 and abs(h-hi)<1e-5:
    q=p.intersection(box(x0,y0,x1,y1))
    if q.area>1e-9:rr.append((l,h,q))
 if rr:cs[c]=rr;labels[c]=dict(component=c)
left=set(cs);order=[]
for phase in range(len(cs)):
 progress=False
 for c in sorted(left):
  ss=cs[c];others=[v for cc in left if cc!=c for v in cs[cc]];route=None
  for dx,dy in [(0,0)]+[(d*x,d*y) for d in [.05,.1,.15,.2,.25,.3,.4,.5,.6,.8,1,2,3,4,5,8,12] for x,y in [(1,0),(-1,0),(0,1),(0,-1)]]:
   if hit(ss,others,dx,dy):continue
   for v in ['down','up']:
    if not hit(ss,others,dx,dy,v):route=dict(shift=[dx,dy],vertical=v);break
   if route:break
  if route:left.remove(c);progress=True;order.append(dict(id=c,**labels[c],route=route));print(c,route,flush=True)
 if not progress:break
(R/'output/GArmPlateR-remaining-core.json').write_text(json.dumps(dict(order=order,remaining=sorted(left),labels=labels,scope='Candidate column breakup after9 upper interface groups removed; cutting access not certified'),indent=2));print('DONE',sorted(left),flush=True)
