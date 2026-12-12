from pathlib import Path
import re,json,collections
R=Path(__file__).resolve().parents[1];out=[]
for p in sorted((R/'output').glob('PendulumFrame_segmented*DIAGNOSTIC.gcode')):
 pos={'X':0,'Y':0,'Z':0};kind='';rows=[];n=0
 for line in p.open():
  if line.startswith(';TYPE:'):kind=line.strip()[6:]
  if not line.startswith(('G1 ','G2 ','G3 ')):continue
  d={k:float(v) for k,v in re.findall(r'([XYZE])(-?[0-9.]+)',line)};end={k:d.get(k,pos[k]) for k in pos}
  if kind in ['Support material','Support material interface'] and d.get('E',0)>0:
   # Definite centerline crossing of the nominal X155mm blocker channel, in the thin-wall feature.
   if min(pos['X'],end['X'])<154.3 and max(pos['X'],end['X'])>155.7 and min(pos['Y'],end['Y'])>=95.5 and max(pos['Y'],end['Y'])<=97 and 82.6<=end['Z']<=138.6:
    n+=1
    if len(rows)<8:rows.append(dict(start=pos.copy(),end=end.copy(),line=line.strip()))
  pos=end
 out.append(dict(file=p.name,definite_thin_wall_channel_crossings=n,examples=rows))
(R/'output/channel-check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
