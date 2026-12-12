from pathlib import Path
import FreeCAD as App
import ballgen8_functional as bg
r=Path(__file__).parent
d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
for name in ['PendulumFrame','GCapMounts','GArmSaddle','GMainLatchHooks','PendulumTrimmed']:
 s=d.getObject(name).Shape
 print('SOLIDS',name,[(v.Volume,str(v.BoundBox)) for v in s.Solids],flush=True)
sh=d.MainMotor.Shape.copy()
for distance in [4,12,24,40]:
 s=sh.copy();s.translate(App.Rotation(App.Vector(1,0,0),float(p.main_tilt)).multVec(App.Vector(0,-distance,0)))
 hit=s.common(d.PendulumFrame.Shape)
 hooks=bg.rx(bg.main_latch_hooks(p),p.main_tilt)
 print('MAIN_PATH',distance,'hit',hit.Volume,'bounds',hit.BoundBox,'outside_hooks',hit.cut(hooks).Volume,flush=True)
for side in ['R','L']:
 o=d.getObject('GArmPinionScrew'+side);raw=d.getObject('SideMotor'+side+'ShaftD')
 shaft=raw.Shape.copy();shaft.Placement=d.getObject('SideMotor'+side).getGlobalPlacement().multiply(raw.Shape.Placement)
 print('ACTUAL_RETENTION',side,o.Shape.distToShape(shaft)[0],o.Shape.common(shaft).Volume,flush=True)
