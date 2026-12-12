from geometry import *
import math
D=open_source();F=fixed(D);r=json.loads((P/'scratch/fixed-points.json').read_text());points=[];summary={}
start=0
for n,count in r['summary'].items():
 pts=r['points'][start:start+count];start+=count
 if n in {'GArmGearL','GArmGearR','MainGear','GArmPlateR','GBoard_stepdown','GCncShield1'}:
  vv,tri=F[n].tessellate(.8)
  for a,b,c in tri:
   a,b,c=vv[a],vv[b],vv[c];steps=max(1,math.ceil(max((a-b).Length,(a-c).Length,(b-c).Length)/3))
   for i in range(steps+1):
    for j in range(steps+1-i):
     v=a+(b-a)*(i/steps)+(c-a)*(j/steps)
     if v.Length<96:pts.append(list(v))
 pts=list({tuple(round(c,1) for c in v):v for v in pts}.values());summary[n]=len(pts);points.extend(pts)
 print(n,len(pts),flush=True)
# Include shell's actual inward tabs/teeth; a sphere alone cannot represent them.
for n in ['ShellLeftJ','ShellRightJ']:
 pts=[];vv,tri=F[n].tessellate(.8)
 for a,b,c in tri:
  a,b,c=vv[a],vv[b],vv[c]
  if min(a.Length,b.Length,c.Length)>94.8:continue
  steps=max(1,math.ceil(max((a-b).Length,(a-c).Length,(b-c).Length)/3))
  for i in range(steps+1):
   for j in range(steps+1-i):
    v=a+(b-a)*(i/steps)+(c-a)*(j/steps)
    if v.Length<94.8:pts.append(list(v))
 pts=list({tuple(round(c,1) for c in v):v for v in pts}.values());summary[n]=len(pts);points.extend(pts)
 print(n,len(pts),flush=True)
(P/'scratch/fixed-points-refined.json').write_text(json.dumps({'points':points,'summary':summary}))
