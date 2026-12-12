import os
from pathlib import Path
import FreeCAD as App
import Part
d=App.newDocument('MotionScope')
p=d.addObject('App::VarSet','Params')
p.addProperty('App::PropertyAngle','swing');p.swing=0
m=d.addObject('App::VarSet','Motion')
m.addProperty('App::PropertyAngle','swing');m.swing=0
o=d.addObject('Part::Feature','Probe')
o.addProperty('App::PropertyLinkGlobal','Params');o.Params=p
o.Shape=Part.makeBox(1,2,3)
o.setExpression('Placement','placement(vector(0;0;0);rotation(vector(1;0;0); <<Motion>>.swing))')
m.swing=30;d.recompute()
print('BEFORE',o.ExpressionEngine,o.Placement.Rotation.Angle,flush=True)
assert abs(o.Placement.Rotation.Angle-3.141592653589793/6)<1e-8
path=Path(os.environ['REMOTE_OUTPUT_DIR'])/'scope_reopened.FCStd'
d.saveAs(str(path));App.closeDocument(d.Name)
d=App.openDocument(str(path));d.Motion.swing=40;d.recompute()
print('AFTER',d.Probe.ExpressionEngine,d.Probe.Placement.Rotation.Angle,flush=True)
assert abs(d.Probe.Placement.Rotation.Angle-3.141592653589793*40/180)<1e-8
print('Motion doclabel expression roundtrip passed',flush=True)
