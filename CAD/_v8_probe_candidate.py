import json,os
from pathlib import Path
import FreeCAD as App
import ballgen8_functional
root=Path(__file__).parent
d=App.openDocument(str(root/'functional_v8'/'checkpoint.FCStd'))
a=d.getObject('GBoard_steck').Shape
import ballgen8_functional as bg
p=bg.P(d.getObject('Params'))
print('BOARD_DATA',bg.board(p,'steck'),'regenerated',bg.board_box(p,'steck').BoundBox,'actual',a.BoundBox,'placement',d.getObject('GBoard_steck').Placement,'kind',d.getObject('GBoard_steck').Kind,'proxy',d.getObject('GBoard_steck').Proxy,flush=True)
for name in ['PendulumFrame','PendulumTrimmed','PendulumFrameCut','GMainLatchHooks','GCapMounts','GBoardMountReliefs','PendulumCutters']:
 o=d.getObject(name)
 sh=o.Shape
 print('PART',name,'boardcommon',sh.common(a).Volume,'bounds',sh.BoundBox,flush=True)
 if name=='GMainLatchHooks':
  import ballgen8_functional as bg
  p=bg.P(d.getObject('Params'))
  for n,s in [('main',bg.rx(bg.main_latch_hooks(p),p.main_tilt)),('bay_snap',bg.bay_snap(p)),('xt',bg.xt60_cradle(p)[2]),('stub',bg.stub(p)),('switch',bg.switch_heads(p))]:
   print('HOOK_COMPONENT',n,s.common(a).Volume,flush=True)
print('CUTTERS',[x.Name for x in d.getObject('PendulumCutters').Shapes],flush=True)
print('CARRIERS',{n:[o.Name for o in d.getObject(n).Group] for n in ['Pendulum','ShellAssembly']},flush=True)
