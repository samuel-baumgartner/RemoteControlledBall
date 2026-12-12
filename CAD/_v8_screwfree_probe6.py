import os,json,sys
from pathlib import Path
import FreeCAD as App,Part
import ballgen8_functional
import ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(R/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));p=bg.P(s.Params)
fork=bg.sf_main_fork(p);gear=bg.rx(s.MainGear.Base.Shape.cut(bg.main_bore(p)),p.main_tilt)
r={'root_volume':fork.common(s.PendulumFrame.Shape).Volume,'parts':{},'insertion':[]}
for n,sh in [('fork',fork),('pinion',gear)]:
 sh.exportBrep(str(O/(n+'.brep')));r['parts'][n]={'valid':sh.isValid(),'solids':len(sh.Solids),'volume':sh.Volume}
rot=App.Rotation(App.Vector(1,0,0),p.main_tilt)
for dd in [0,1,3,6,12,24,40,65]:
 shapes={'fork':fork};delta=rot.multVec(App.Vector(0,-dd,0))
 for n,ss in [('gear',gear),('motor',s.MainMotor.Shape)]:shapes[n]=ss.copy();shapes[n].translate(delta)
 rr=check_pairs(shapes,[('fork','gear'),('fork','motor')],workers=2);r['insertion'].append({'distance':dd,'overlaps':[x.volume for x in rr]})
# Export gear with actual gear-face down, growing towards the motor (-X).
pr=gear.copy();pr.rotate(App.Vector(),App.Vector(1,0,0),-p.main_tilt);pr.rotate(App.Vector(),App.Vector(0,1,0),90);bb=pr.BoundBox;pr.translate(App.Vector(-bb.XMin,-bb.YMin,-bb.ZMin));(O/'print_checks').mkdir(exist_ok=True);pr.exportStl(str(O/'print_checks/main_pinion.stl'))
(O/'prototype6_report.json').write_text(json.dumps(r,indent=2));print('REPORT',json.dumps(r),flush=True)
