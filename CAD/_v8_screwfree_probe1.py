"""First isolated fork/waist prototypes; never modifies a working CAD file."""
import os,json,sys,time
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
import ballgen8_functional
import ballgen8_screwfree as bg
ROOT=Path(__file__).parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
source=App.openDocument(str(ROOT/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'))
p=bg.P(source.Params)
fork=bg.sf_ws_fork(p)
case=bg.arm_outer0(p).cut(bg.arm_cavity0(p)).fuse(bg.arm_snaps0(p))
gear=source.WSGearTeeth.Shape.fuse(bg.ws_hub(p)).cut(bg.ws_bore(p))
main=source.MainGearBody.Shape.cut(bg.main_bore(p));main=bg.rx(main,p.main_tilt)
parts={'ws_fork':fork,'cradle':case,'ws_pinion':gear,'main_fork':bg.sf_main_fork(p),'main_pinion':main,'side_pinion':bg.arm_pinion(p,1)}
report={'parts':{},'ws_insertion':[]}
for n,s in parts.items():
 s.exportBrep(str(OUT/(n+'.brep')))
 report['parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'bounds':str(s.BoundBox)}
print('PARTS',json.dumps(report['parts']),flush=True)
# Emit a reviewable GUI preview before collision batches.
d=App.newDocument('ForkPrototypes')
for n in ['cradle','ws_pinion']:
 o=d.addObject('Part::Feature',n);o.Shape=parts[n];o.ViewObject.ShapeColor=(.85,.65,.15)if n=='cradle'else(.8,.15,.1)
o=d.addObject('Part::Feature','motor');o.Shape=source.WSMotor.Shape;o.ViewObject.ShapeColor=(.5,.5,.5)
Gui.activeDocument().activeView().viewAxonometric();Gui.activeDocument().activeView().fitAll();Gui.updateGui();Gui.activeDocument().activeView().saveImage(str(OUT/'ws_fork_prototype.png'),1400,1000,'White')
sh={'case':case,'fork':fork,'gear':gear,'motor':source.WSMotor.Shape,'sun':source.GArmPlateR.Shape,'main_fork':parts['main_fork'],'main_gear':main}
pairs=[('gear','fork'),('motor','fork'),('sun','fork'),('main_gear','main_fork')]
rr=check_pairs(sh,pairs,workers=3);report['fits']=[{'pair':pair,'overlap':r.volume,'bounds':r.bounds}for pair,r in zip(pairs,rr)]
for dz in [0,2,4,8,16,24,40,60]:
 sh={'case':case,'fork':fork}
 for n,s in [('motor',source.WSMotor.Shape),('gear',gear)]:
  sh[n]=s.copy();sh[n].translate(App.Vector(0,0,-dz))
 pp=[('motor','case'),('gear','case'),('motor','fork'),('gear','fork')]
 rr=check_pairs(sh,pp,workers=3)
 row={'withdraw_minusZ':dz,'contacts':[{'pair':pair,'volume':r.volume,'bounds':r.bounds}for pair,r in zip(pp,rr)if r.volume>.05]}
 report['ws_insertion'].append(row);print('WS_INSERT',json.dumps(row),flush=True)
(OUT/'prototype_report.json').write_text(json.dumps(report,indent=2))
print('FITS',json.dumps(report['fits']),flush=True)
