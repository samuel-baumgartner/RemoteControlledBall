import FreeCAD as App
from pathlib import Path
import json,os
import ballgen8 as bg
p=dummy=None
root=Path(__file__).parent
d=App.openDocument(str(root/'Ball_v8.FCStd'))
p=bg.P(d.getObject('Params'))
refs={n:d.getObject(n).Shape for n in ['MainHolderBox','Spine','SpineFlareR','SpineFlareL']}
refs.update({n:f(p) for n,f in [('cnc_stand',bg.cnc_stand),('steck_stand',bg.steck_stand),('stepdown_stand',bg.stepdown_stand),('esp_mount',bg.esp_mount)]})
result=[]
for index,solid in enumerate(d.getObject('PendulumFrame').Shape.Solids):
 if solid.Volume>100:continue
 b=solid.BoundBox
 item={'index':index,'volume':solid.Volume,'bounds':[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax],'sources':[]}
 for obj in d.Objects:
  if not hasattr(obj,'Kind') or not hasattr(obj,'Shape'):continue
  if not obj.Shape.BoundBox.intersect(b):continue
  v=solid.common(obj.Shape).Volume
  if v>0.001:item['sources'].append({'name':obj.Name,'kind':obj.Kind,'volume':v})
 for name,shape in refs.items():
  if shape.BoundBox.intersect(b):
   v=solid.common(shape).Volume
   if v>0.001:item['sources'].append({'name':name,'volume':v})
 big=max(d.getObject('PendulumFrame').Shape.Solids,key=lambda x:x.Volume)
 item['gap_to_main']=big.distToShape(solid)[0]
 item['nearest_main_pairs']=[[list(a),list(b)] for a,b in big.distToShape(solid)[1]]
 item['board_gap']=solid.distToShape(d.getObject('GBoard_stepdown').Shape)[0]
 item['board_overlap']=solid.common(d.getObject('GBoard_stepdown').Shape).Volume
 result.append(item)
print('ISLANDS',json.dumps(result),flush=True)
Path(os.environ['REMOTE_OUTPUT_DIR'],'v8_island_sources.json').write_text(json.dumps(result,indent=2))
