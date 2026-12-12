from pathlib import Path
import FreeCAD as App
import ballgen8_functional as bg
r=Path(__file__).parent
d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
a=d.GBoard_steck.Shape
for n,sh in [('boardmounts',bg.board_mounts(p)),('esp',bg.esp_mount(p)),('steck',bg.steck_stand(p)),('sidewalls',bg.side_holders(p))] if hasattr(bg,'side_holders') else [('esp',bg.esp_mount(p)),('steck',bg.steck_stand(p))]:
 c=sh.common(a)
 print('ESP_CONTACT',n,c.Volume,c.BoundBox,flush=True)
for o in d.Objects:
 if hasattr(o,'Shape') and o.Name not in ['GBoard_steck'] and o.Shape.common(a).Volume>.1 and o.Name.startswith(('G','Pendulum')):
  print('OBJECT_CONTACT',o.Name,o.Shape.common(a).Volume,flush=True)
for angle,sx,name in [(-90,-1,'GSwitchB'),(90,1,'GSwitchA')]:
 cradle=bg.ry(d.BatteryCase.Shape,angle)
 sw=d.getObject(name).Shape
 aa,h,xb0,xb1,wb=bg.switch_dims(p)
 pl=bg._placed(bg.Part.makeCylinder(p.switch_plunger_diameter/2,p.switch_plunger_height,bg.V(xb1-.01,0,0),bg.V(1,0,0)),bg.stop_matrix(p,sx))
 hit=cradle.common(sw)
 residual=hit.cut(pl)
 print('ENDSTOP',angle,'approach',p.endstop_approach,'all_overlap',hit.Volume,'outside_plunger',residual.Volume,flush=True)
