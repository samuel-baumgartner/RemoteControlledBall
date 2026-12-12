from pathlib import Path
import FreeCAD as App
import ballgen8_functional as bg
r=Path(__file__).parent;d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
for v in [43.1,45.1,47.1]:
 d.Params.steck_d=v
 stand=bg.fuse([bg.steck_stand(p),bg.esp_mount(p)])
 trimmed=stand.cut(d.PendulumCutters.Shape).removeSplitter()
 print('ESP_SHIFT',v,'stand',len(stand.Solids),'trimmed',[(s.Volume,str(s.BoundBox)) for s in trimmed.Solids],'board_bound',bg.esp_board(p).BoundBox,flush=True)
