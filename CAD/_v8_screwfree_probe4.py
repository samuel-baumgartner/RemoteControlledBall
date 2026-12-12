import os,json,sys
from pathlib import Path
import FreeCAD as App
import Part
import ballgen8_functional
import ballgen8_screwfree as bg
ROOT=Path(__file__).parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(ROOT/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));p=bg.P(s.Params)
# Original cap subtracts new hole and tabs separately, old M2 holes must not survive.
capbase=s.CapR.Base.Shape if hasattr(s.CapR,'Base') else s.CapR.Shape
parts={'posts':bg.cap_mounts(p),'tabs':bg.cap_tabs(p,1).cut(bg.cap_clearance(p,1)),
 'cap_key0':bg.sf_cap_key(p,1,0),'released_cap_key0':bg.sf_cap_key(p,1,0,.2),
 'side_fork':bg.sf_side_fork(p,1),'side_pinion':bg.arm_pinion(p,1),'frame':s.PendulumFrame.Shape}
report={'parts':{},'paths':[],'print_checks':[]}
for n,sh in parts.items():
 if n=='frame':continue
 sh.exportBrep(str(OUT/(n+'.brep')));report['parts'][n]={'valid':sh.isValid(),'solids':len(sh.Solids),'volume':sh.Volume,'bounds':str(sh.BoundBox)}
 report['parts'][n]['existingframe_rootvolume']=sh.common(parts['frame']).Volume
 if n in ['cap_key0','side_pinion']:
  pr=sh.copy();pr.rotate(App.Vector(),App.Vector(0,1,0),-90);bb=pr.BoundBox;pr.translate(App.Vector(-bb.XMin,-bb.YMin,-bb.ZMin));(OUT/'print_checks').mkdir(exist_ok=True);pr.exportStl(str(OUT/'print_checks'/(n+'.stl')))
  report['print_checks'].append({'part':n,'file':'print_checks/'+n+'.stl','orientation':'inboard axial face down','supportnotes':'None; flat open key / anchored waist return ramp.'})
for d in [0,1,3,6,12,24,40,65]:
 sh=parts['side_pinion'].copy();sh.translate(App.Vector(0,0,d));motor=s.SideMotorR.Shape.copy();motor.translate(App.Vector(0,0,d))
 rr=check_pairs({'fork':parts['side_fork'],'pinion':sh,'motor':motor},[('fork','pinion'),('fork','motor')],workers=2)
 report['paths'].append({'type':'side_pinion_motor_insertion','d':d,'overlaps':[x.volume for x in rr]})
for release in [0,.2]:
 for d in [0,1,2,4,8]:
  sh=parts['released_cap_key0'if release else 'cap_key0'].copy();sh.translate(App.Vector(0,-d,0))
  rr=check_pairs({'key':sh,'posts':parts['posts'],'tabs':parts['tabs']},[('key','posts'),('key','tabs')],workers=2)
  report['paths'].append({'type':'cap_key_radial','release':release,'d':d,'overlaps':[x.volume for x in rr]})
(OUT/'prototype4_report.json').write_text(json.dumps(report,indent=2));(OUT/'print_checks.json').write_text(json.dumps(report['print_checks'],indent=2));print('REPORT',json.dumps(report),flush=True)
