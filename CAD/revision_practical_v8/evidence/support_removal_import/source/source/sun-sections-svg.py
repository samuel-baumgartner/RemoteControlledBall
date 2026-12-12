exec(open(__file__.replace('sun-sections-svg.py','whole-routes.py')).read().split('left=set(cs)')[0])
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700">','<rect width="100%" height="100%" fill="white"/>']
for i,z in enumerate([.5,1.1,4,8,10.6,11.5]):
 x=(i%3)*400;y=(i//3)*350
 out.append(f'<text x="{x+10}" y="{y+20}" font-size="20">Z={z}</text><svg x="{x}" y="{y+30}" width="400" height="300" viewBox="114 -114 22 18"><g transform="scale(1,-1)">')
 out.append(solid(z-.001,z+.001).svg(fill_color='#888888',opacity=1).replace('stroke-width="2.0"','stroke-width="0.02"'))
 for c,ss in cs.items():
  for l,h,q in ss:
   if l<=z<=h:out.append(q.svg(fill_color=['red','blue','green'][c],opacity=1).replace('stroke-width="2.0"','stroke-width="0.02"'))
 out.append('</g></svg>')
out.append('</svg>');(R/'output/sun-sections.svg').write_text(''.join(out))
