from pathlib import Path
import re,json
from shapely.geometry import LineString,box
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1];out=[]
for p in sorted((R/'output').glob('*segmented*DIAGNOSTIC.gcode')):
 pos=dict(X=0.,Y=0.,Z=0.);kind='';w=.4;pp=[]
 for line in p.open():
  if line.startswith(';TYPE:'):kind=line.strip()[6:]
  if line.startswith(';WIDTH:'):w=float(line.split(':')[1])
  if not line.startswith(('G1 ','G2 ','G3 ')):continue
  d={k:float(v) for k,v in re.findall(r'([XYZE])(-?[0-9.]+)',line)};end={k:d.get(k,pos[k]) for k in pos}
  if kind in ['Support material','Support material interface'] and d.get('E',0)>0 and 82.6<=end['Z']<=83.2 and 95.3<=min(pos['Y'],end['Y'])<=97.1 and 95.3<=max(pos['Y'],end['Y'])<=97.1:pp.append(LineString([(pos['X'],pos['Y']),(end['X'],end['Y'])]).buffer(w/2+.006,quad_segs=8))
  pos=end
 u=unary_union(pp).intersection(box(140,95.6,165,96.857));left=u.intersection(box(140,95.6,155,96.857));right=u.intersection(box(155,95.6,165,96.857));gap=None if left.is_empty or right.is_empty else max(0,right.bounds[0]-left.bounds[2]);out.append(dict(file=p.name,finite_slab_union_z=[82.6,83.2],y_strip=[95.6,96.857],channel_center_x=155,left_deposited_xmax=None if left.is_empty else left.bounds[2],right_deposited_xmin=None if right.is_empty else right.bounds[0],actual_clear_gap_mm=gap,nominal_blocker_width_mm=(2.2 if "wide" in p.name else 1.4)))
(R/'output/wall-channel-measurement.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
