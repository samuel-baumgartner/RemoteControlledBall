import os,json,sys,hashlib
from pathlib import Path
import FreeCAD as App
import ballgen8_functional
import ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
s=App.openDocument(str(R/'backups/screwfree_v8_20261031/Ball_v8_promoted_23a30f.FCStd'));p=bg.P(s.Params)
hardware=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','PoleBearingR','PoleBearingL','GSwitchA','GSwitchB','GXT60','GCoins','ShellRightJ','ShellLeftJ']
sh={n:s.getObject(n).Shape.copy()for n in hardware};rows={};new=[]
for name,part in zip(('R','L','Main'),bg.sf_winder_parts(p)):
 key='body'+name;sh[key]=part;new.append(key)
 for i in (0,1):
  key='keeper'+name+str(i);sh[key]=bg.sf_winder_keeper(p,name,i);new.append(key)
for key in new:rows[key]={'valid':sh[key].isValid(),'solids':len(sh[key].Solids),'volume':sh[key].Volume}
pairs=[(a,b)for a in new for b in hardware]+[(a,b)for j,a in enumerate(new)for b in new[j+1:]]
rr=check_pairs(sh,pairs,workers=3);hits=[{'pair':pair,'volume':r.volume}for pair,r in zip(pairs,rr)if r.volume>.001]
paths=[]
for name in ('R','L','Main'):
 for i in (0,1):
  for dd in (0,1,2,4,8):
   ss=bg.sf_winder_keeper(p,name,i,.3);ss.translate(App.Vector(0,(-1 if i==0 else 1)*dd,0));rr=check_pairs({'key':ss,'body':sh['body'+name]},[('key','body')],workers=1);paths.append({'name':name,'index':i,'d':dd,'common':rr[0].volume,'solids':len(ss.Solids)})
r={'parts':rows,'hits':hits,'paths':paths,'generator_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest()};r['ready']=not hits and all(x['common']<.001 and x['solids']==1 for x in paths);(O/'winder_keeper_probe.json').write_text(json.dumps(r,indent=2));print('WINDER_READY',r['ready'],'HITS',hits,'PATHFAIL',[x for x in paths if x['common']>.001],flush=True)
