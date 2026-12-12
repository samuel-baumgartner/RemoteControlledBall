from apply_motors import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
s=A.openDocument(str(ROOT.parent/'cnc-shield-spacing/Ball_v8_spatial_elbows_connected.FCStd'));d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'))
shapes={};pairs=[]
for a in [-60,0,60]:
 for name,doc in [('source',s),('result',d)]:
  doc.Motion.swing=a;doc.recompute()
  for obj in ['BatteryCase','PendulumFrame']:
   shapes[f'{name}-{obj}-{a}']=world(doc.getObject(obj))
  pairs.append((f'{name}-BatteryCase-{a}',f'{name}-PendulumFrame-{a}'))
r=check_pairs(shapes,pairs,workers=6,pair_timeout=120)
(ROOT/'motion-baseline-comparison.json').write_text(json.dumps({'pairs':[dict(pair=p,mm3=x.volume) for p,x in zip(pairs,r)],'no_new_sampled_case_frame_interference':all(r[i+1].volume<=r[i].volume+1e-5 for i in range(0,len(r),2)),'continuous_verified':False},indent=2))
