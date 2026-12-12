import os,json,sys
from pathlib import Path
import FreeCAD as App
import Part
import ballgen8_functional
import ballgen8_screwfree as bg
ROOT=Path(__file__).parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(ROOT/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'))
s.Params.ws_side_bottom=-49.5;s.Params.ws_hub_length=4.2;p=bg.P(s.Params)
case=bg.arm_outer0(p).cut(bg.arm_cavity0(p))
gear=s.WSGearTeeth.Shape.fuse(bg.ws_hub(p)).cut(bg.ws_bore(p))
keeper=bg.sf_ws_motor_keeper(p);released=bg.sf_ws_motor_keeper(p,.8)
report={'parts':{},'motor_insertion':[],'keeper_paths':[]}
for n,shape in [('case',case),('keeper',keeper),('released_keeper',released),('pinion',gear)]:
 shape.exportBrep(str(OUT/(n+'.brep')));report['parts'][n]={'valid':shape.isValid(),'solids':len(shape.Solids),'volume':shape.Volume,'bounds':str(shape.BoundBox)}
print('PARTS',json.dumps(report['parts']),flush=True)
for d in [0,2,4,8,16,24,40,60]:
 shapes={'case':case}
 for n,shape in [('motor',s.WSMotor.Shape),('gear',gear)]:shapes[n]=shape.copy();shapes[n].translate(App.Vector(0,0,-d))
 pairs=[('motor','case'),('gear','case')];rr=check_pairs(shapes,pairs,workers=2)
 row={'withdraw_minusZ':d,'overlaps':[x.volume for x in rr]};report['motor_insertion'].append(row);print('MOTOR_PATH',row,flush=True)
for release in [0,.8]:
 for d in [0,1,3,8,16]:
  shape=(keeper if release==0 else released).copy();shape.translate(App.Vector(0,0,-d))
  rr=check_pairs({'keeper':shape,'case':case,'motor':s.WSMotor.Shape,'gear':gear,'coins':s.GCoins.Shape},[('keeper','case'),('keeper','motor'),('keeper','gear'),('keeper','coins')],workers=3)
  row={'release_mm':release,'withdraw_minusZ':d,'overlaps':[x.volume for x in rr]};report['keeper_paths'].append(row);print('KEEPER_PATH',row,flush=True)
(OUT/'prototype2_report.json').write_text(json.dumps(report,indent=2))
