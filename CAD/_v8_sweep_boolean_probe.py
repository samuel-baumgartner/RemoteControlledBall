from pathlib import Path
import FreeCAD as App
import ballgen8_functional as bg
r=Path(__file__).parent;d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
case=bg.ry(d.BatteryCase.Shape,90);coins=bg.ry(d.GCoins.Shape,90)
for name in ['GArmSweep','PendulumCutters','PendulumFrameCut','PendulumTrimmed','GMainLatchHooks','GCapMounts','PendulumFrame']:
 shape=d.getObject(name).Shape
 print('SWEEP_BOOL',name,'valid',shape.isValid(),'solids',len(shape.Solids),'vol',shape.Volume,'case_hit',shape.common(case).Volume,'coin_hit',shape.common(coins).Volume,'bounds',shape.BoundBox,flush=True)
 if name=='GArmSweep':print('SWEEP_MISSES',case.cut(shape).Volume,coins.cut(shape).Volume,flush=True)
print('GArmSweep Params global',d.GArmSweep.Params.Name,flush=True)
