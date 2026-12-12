import os,json,sys,hashlib
from pathlib import Path
import FreeCAD as App
import ballgen8_functional
import ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(R/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));s.Params.ws_side_bottom=-49.5;s.Params.ws_hub_length=4.2;p=bg.P(s.Params)
main=s.MainGear.Base.Shape.cut(bg.main_bore(p));ws=s.WSGearTeeth.Shape.fuse(bg.ws_hub(p)).cut(bg.ws_bore(p));side=bg.arm_pinion(p,1)
forks={'main':bg.sf_main_fork(p),'ws':bg.sf_ws_fork(p),'side':bg.sf_side_fork(p,1)};g=bg.arm_gear_geom(p);w=bg.ws_geom(p)
shapes={n+'_fork':sh for n,sh in forks.items()};pairs=[];keys=[]
for kind,original in [('main',main),('ws',ws),('side',side)]:
 for phase in [0,1,7.5,15,30,60]:
  for shift in [-.8,0,.8]:
   sh=original.copy()
   if kind=='main':
    sh.rotate(App.Vector(0,-p.main_motor_radius,0),App.Vector(1,0,0),phase);sh.translate(App.Vector(shift,0,0));sh=bg.rx(sh,p.main_tilt)
   elif kind=='side':sh.rotate(App.Vector(0,g['y'],g['z']),App.Vector(1,0,0),phase);sh.translate(App.Vector(shift,0,0))
   else:sh.rotate(App.Vector(0,0,-w['d']),App.Vector(0,1,0),phase);sh.translate(App.Vector(0,shift,0))
   key=f'{kind}:{phase}:{shift}';shapes[key]=sh;pairs.append((key,kind+'_fork'));keys.append((kind,phase,shift))
rr=check_pairs(shapes,pairs,workers=3);rows=[]
for key,r,pair in zip(keys,rr,pairs):
 kind,phase,shift=key;passed=r.volume<.001 if shift==0 else r.volume>.001
 rows.append({'kind':kind,'phase':phase,'axial_shift':shift,'common':r.volume,'passed':passed,'valid':shapes[pair[0]].isValid(),'solids':len(shapes[pair[0]].Solids)})
report={'generator_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'samples':rows,'ready':all(r['passed']and r['valid']and r['solids']==1 for r in rows)}
(O/'waist_capture.json').write_text(json.dumps(report,indent=2));print('WAIST_READY',report['ready'],'failures',[r for r in rows if not r['passed']],flush=True)
