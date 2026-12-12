"""Final fork inward-arc trim: actual fixed-sun assembly and thrust capture."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params)
case=bg.arm_outer0(p).cut(bg.arm_cavity0(p));sun=bg.fixed_gear(p);fork=bg.sf_ws_fork(p)
gear=d.WSGearTeeth.Shape.fuse(bg.ws_hub(p)).cut(bg.ws_bore(p))
r={'source_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'parts':{},'samples':[]}
for name,sh in [('case',case),('fork',fork),('sun',sun),('pinion',gear)]:r['parts'][name]={'valid':sh.isValid(),'solids':len(sh.Solids),'volume':sh.Volume};sh.exportBrep(str(O/(name+'.brep')))
def test(label,sh,pairs,positive=False):
 rows=check_pairs(sh,pairs,workers=2);item={'label':label,'positive':positive,'volumes':[x.volume for x in rows]};r['samples'].append(item);print('TEST',item,flush=True)
for delta in(0,.2,.5,1,2,3,5,8,12,20,40,60):
 sh=sun.copy();sh.translate(App.Vector(0,delta,0));test('sun_entry_'+str(delta),{'sun':sh,'case':case},[('sun','case')])
for delta in(-.8,.8):
 sh=gear.copy();sh.translate(App.Vector(0,delta,0));test('ws_fork_capture_'+str(delta),{'pinion':sh,'fork':fork},[('pinion','fork')],True)
for delta in(0,2,4,8,16,24,40,60):
 sh={'case':case,'sun':sun}
 for name,shape in [('motor',d.WSMotor.Shape),('pinion',gear)]:sh[name]=shape.copy();sh[name].translate(App.Vector(0,0,-delta))
 test('motor_entry_'+str(delta),sh,[(n,b)for n in('motor','pinion')for b in('case','sun')])
r['ready']=r['parts']['case']['valid']and r['parts']['case']['solids']==1 and all(all(v>.001 for v in x['volumes'])if x['positive']else max(x['volumes'])<.001 for x in r['samples'])
(O/'sun_entry_probe.json').write_text(json.dumps(r,indent=2));print('SUN_ENTRY_READY',r['ready'],flush=True)
