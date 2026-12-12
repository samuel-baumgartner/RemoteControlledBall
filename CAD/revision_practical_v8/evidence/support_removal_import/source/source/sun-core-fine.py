exec(open(__file__.replace('sun-core-fine.py','whole-routes.py')).read().split('left=set(cs)')[0])
from shapely.geometry import box
old=cs;cs={};labels={};ci=0
for c,ss in old.items():
 ss=[v for v in ss if v[1]<=(9.9 if c==0 else 10.2)+.0001]
 if not ss:continue
 u=unary_union([v[2] for v in ss]);x0,y0,x1,y1=u.bounds
 cs[ci]=ss;labels[ci]=dict(component=c,xy_bounds=list(u.bounds));ci+=1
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
(R/'output/GArmPlateR-core-fine-shifts.json').write_text(json.dumps(dict(order=order,remaining=sorted(left),labels=labels,scope='Candidate column breakup after9 upper interface groups removed; cutting access not certified'),indent=2));print('DONE',sorted(left),flush=True)
