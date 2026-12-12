from pathlib import Path
import json,numpy as np
from scipy.spatial.transform import Rotation
P=Path(__file__).resolve().parent
r=json.loads((P/'scratch/fixed-points-refined.json').read_text());q=json.loads((P/'scratch/pose-constructive.json').read_text());pts=np.array(r['points']);start=0
for n,v in zip(q['names'],q['q']):
 loc=(pts-np.array(v[:3]))@Rotation.from_rotvec(v[3:]).as_matrix()
 inside=np.maximum(np.min(np.array([20,21.15,21.15])-np.abs(loc),axis=1),0)
 start=0;bad=[]
 for k,c in r['summary'].items():
  val=inside[start:start+c];start+=c
  if val.size and val.max()>0:bad.append((k,round(float(val.max()),3),int((val>0).sum())))
 print(n,sorted(bad,key=lambda x:-x[1])[:10])
