"""Actual current V8 tact-switch insertion with at most0.4mm button travel."""
import os,sys,json
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/diagnostic_014512/Ball_v8_failed_recompute.FCStd'));p=bg.P(d.Params)
frame=Part.Shape();frame.read(str(R/'screwfree_v8/diagnostic_014512/fresh_corrected_frame.brep'));sh={'frame':frame};pairs=[]
for side,name in[(1,'GSwitchA'),(-1,'GSwitchB')]:
 a,h,xb0,xb1,wb=bg.switch_dims(p);matrix=bg.stop_matrix(p,side)
 plunger=bg._placed(Part.makeCylinder(p.switch_plunger_diameter/2,p.switch_plunger_height,App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),matrix)
 compressed=plunger.copy();compressed.translate(App.Placement(matrix).Rotation.multVec(App.Vector(-.4,0,0)))
 pressed=d.getObject(name).Shape.cut(plunger).fuse(compressed)
 for distance in(0,.2,.5,1,2,3,4,8,16):
  key=name+'@'+str(distance);shape=pressed.copy();shape.translate(App.Vector(0,distance,0));sh[key]=shape;pairs.append((key,'frame'))
rows=check_pairs(sh,pairs,workers=3);r={'max_button_travel_mm':.4,'results':[{'pair':pair,'volume':row.volume,'bounds':row.bounds}for pair,row in zip(pairs,rows)]}
for item in r['results']:print(item,flush=True)
(O/'switch_entry_probe.json').write_text(json.dumps(r,indent=2))
