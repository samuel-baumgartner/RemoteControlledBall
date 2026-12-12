exec(open(__file__.replace('check-overlap.py','whole-routes.py')).read().split('left=set(cs)')[0])
out=[]
for c,ss in cs.items():
 rows=[]
 for l,h,p in ss:
  ar=p.intersection(solid(l+1e-5,h-1e-5)).area
  if ar>.0001:rows.append(dict(lo=l,hi=h,bounds=p.bounds,overlap=ar))
 out.append(dict(component=c,rows=rows))
(R/'output'/f'{name}-initial-overlap.json').write_text(json.dumps(out,indent=2))
print([(v['component'],len(v['rows']),v['rows'][:2]) for v in out])
