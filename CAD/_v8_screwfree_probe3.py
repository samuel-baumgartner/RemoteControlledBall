import os,json,sys
from pathlib import Path
import FreeCAD as App
import Part
import ballgen8_functional
import ballgen8_screwfree as bg
ROOT=Path(__file__).parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(ROOT/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));p=bg.P(s.Params)
parts={'extension':bg.side_ext(p,1),'arm_clip':bg.arm_retainer(p,1),'released_arm_clip':bg.arm_retainer(p,1,.3),'sun':bg.fixed_gear(p),'stub':bg.stub(p),'sun_clip':bg.sf_ws_retainer(p),'released_sun_clip':bg.sf_ws_retainer(p,.3)}
report={'parts':{},'fits':{},'paths':[],'print_checks':[]}
for n,sh in parts.items():
 sh.exportBrep(str(OUT/(n+'.brep')));report['parts'][n]={'valid':sh.isValid(),'solids':len(sh.Solids),'volume':sh.Volume,'bounds':str(sh.BoundBox)}
 if 'released' not in n and n!='stub':
  pr=sh.copy();pr.rotate(App.Vector(),App.Vector(0,1,0)if n in ['extension','arm_clip'] else App.Vector(1,0,0),-90 if n in ['extension','arm_clip'] else 90)
  bb=pr.BoundBox;pr.translate(App.Vector(-bb.XMin,-bb.YMin,-bb.ZMin));(OUT/'print_checks').mkdir(exist_ok=True);pr.exportStl(str(OUT/'print_checks'/(n+'.stl')))
  report['print_checks'].append({'part':n,'file':'print_checks/'+n+'.stl','orientation':'axial base face on bed','supportnotes':'None; open through bore or anchored45degree ramp.'})
pairs=[('extension','arm_clip'),('sun','stub'),('sun','sun_clip'),('stub','sun_clip')]
for pair,r in zip(pairs,check_pairs(parts,pairs,workers=3)):report['fits']['/'.join(pair)]={'volume':r.volume,'distance':parts[pair[0]].distToShape(parts[pair[1]])[0]}
# Bearings and arm slide onto headless extension with clip absent.
for d in [0,2,5,10,20,35]:
 sh=s.GArmR.Shape.copy();sh.translate(App.Vector(d,0,0));bb=s.PoleBearingR.Shape.copy();bb.translate(App.Vector(d+19.5,0,0))
 rr=check_pairs({'ext':parts['extension'],'arm':sh,'bearing':bb},[('ext','arm'),('ext','bearing')],workers=2)
 report['paths'].append({'type':'arm_bearing_axial','d':d,'overlaps':[x.volume for x in rr]})
# Positive capture: installed clips obstruct attempted axial withdrawal; release opens neck clearance.
for name,axis in [('arm','x'),('sun','y')]:
 for release in [0,.3]:
  clip=parts[('released_'if release else '')+name+'_clip']
  for d in [0,1,2,4,8]:
   sh=clip.copy();sh.translate(App.Vector(0,0,d))
   rr=check_pairs({'clip':sh,'tail':parts['extension'if name=='arm' else 'stub']},[('clip','tail')],workers=1)
   report['paths'].append({'type':name+'_clip_radial','release':release,'d':d,'overlaps':[x.volume for x in rr]})
# Sun enters from+Y with no clip: small head passes through central opening.
for d in [0,1,2,4,8,16]:
 sh=parts['sun'].copy();sh.translate(App.Vector(0,d,0));rr=check_pairs({'sun':sh,'stub':parts['stub']},[('sun','stub')],workers=1)
 report['paths'].append({'type':'sun_axial','d':d,'overlaps':[x.volume for x in rr]})
(OUT/'prototype3_report.json').write_text(json.dumps(report,indent=2));(OUT/'print_checks.json').write_text(json.dumps(report['print_checks'],indent=2));print('REPORT',json.dumps(report),flush=True)
