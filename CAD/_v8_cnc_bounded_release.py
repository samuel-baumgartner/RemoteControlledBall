"""Verify only the needed CNC release travel, with the stepdown board fitted."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as App
import ballgen8_functional,ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
src=R/'screwfree_v8/stepdown_revised_candidate/Ball_v8.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params);frame=d.PendulumFrame.Shape.copy();r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'release_states':[]}
for a in(0,.2625,.525,.7875,1.05):
 sh=frame.cut(bg.sf_cnc_latch_slot(p)).fuse(bg.sf_cnc_latch(p,a));r['release_states'].append({'release_mm':a,'valid':sh.isValid(),'solids':len(sh.Solids),'volume_delta_mm3':sh.Volume-frame.Volume})
physical=set()
for n in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in n.targets):physical.update(ast.literal_eval(n.value))
ss={n:d.getObject(n).Shape.copy()for n in physical};ss['released_frame']=sh;pairs=[]
for distance in(0,.2,.5,1,2,4,8,16,32,64,80,100):
 key=str(distance);s=ss['GBoard_cnc'].copy();s.translate(App.Vector(-distance,0,0));ss[key]=s
 for other in physical-{'ShellRightJ','ShellLeftJ','GBoard_cnc','PendulumFrame'}:pairs.append((key,other))
 pairs.append((key,'released_frame'))
rr=check_pairs(ss,pairs,workers=3);r['pair_volumes']=[{'a':a,'b':b,'volume_mm3':x.volume,'bounds':x.bounds}for(a,b),x in zip(pairs,rr)];r['pairs']=len(pairs);r['hits']=[x for x in r['pair_volumes']if x['volume_mm3']>.001];r['ready']=not r['hits']and all(x['valid']and x['solids']==1 and abs(x['volume_delta_mm3'])<.02 for x in r['release_states']);(O/'cnc_bounded_release.json').write_text(json.dumps(r,indent=2));print('CNC_BOUNDED',r['ready'],'hits',r['hits'],'states',r['release_states'],flush=True)
if not r['ready']:raise RuntimeError('CNC bounded release failed')
