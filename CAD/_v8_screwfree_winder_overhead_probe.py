import os,json,sys
from pathlib import Path
import FreeCAD as App
import ballgen8_functional,ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params)
frame=d.PendulumFrame.Shape.cut(d.GCableRibs.Shape)
for sh in bg.sf_winder_parts(p):frame=frame.fuse(sh)
shapes={'frame':frame};hardware=['SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','GSwitchA','GSwitchB','GXT60','GCoins','MainGear','ShellRightJ','ShellLeftJ'];shapes.update({n:d.getObject(n).Shape for n in hardware})
r={'parts':{},'samples':[]}
def run(label,ss,pp,positive=False):
 rr=check_pairs(ss,pp,workers=3);row={'name':label,'pairs':pp,'volumes':[x.volume for x in rr],'positive':positive};r['samples'].append(row);print(label,row['volumes'],flush=True)
keys=[]
for name in('R','L','Main'):
 for i in(0,1):
  key=name+str(i);shapes[key]=bg.sf_winder_keeper(p,name,i);keys.append(key);r['parts'][key]={'valid':shapes[key].isValid(),'solids':len(shapes[key].Solids)}
run('nominal',shapes,[(k,n)for k in keys for n in hardware+['frame']])
for name,wire,entry in bg.sf_wire_envelopes(p):
 run('entry_'+name,{'entry':entry,**{n:shapes[n]for n in hardware if not n.startswith('Shell')},'frame':frame},[('entry',n)for n in hardware if not n.startswith('Shell')]+[('entry','frame')])
 run('installed_wire_'+name,{'wire':wire,**shapes},[('wire',n)for n in hardware+keys+['frame']])
for name in('R','L','Main'):
 for i in(0,1):
  x,y0,y1,floor=bg.sf_winder_specs(p)[name];y=(y0,y1)[i]
  for phase in(0,45,90,135,180):
   key=bg.sf_winder_keeper(p,name,i);key.rotate(App.Vector(x,y,0),App.Vector(0,0,1),phase);key.translate(App.Vector(0,0,.8));run('capture_'+name+str(i)+'_'+str(phase),{'key':key,'frame':frame},[('key','frame')],True)
  for lift in(0,.3,.5,1,2,4,6,10):
   key=bg.sf_winder_service(p,name,i,lift);run('service_'+name+str(i)+'_'+str(lift),{'key':key,**{n:shapes[n]for n in hardware if not n.startswith('Shell')},'frame':frame},[('key',n)for n in hardware if not n.startswith('Shell')]+[('key','frame')])
r['ready']=all(all(v>.001 for v in x['volumes'])if x['positive']else max(x['volumes'])<.001 for x in r['samples'])and all(x['valid']and x['solids']==1 for x in r['parts'].values());(O/'winder_overhead_probe.json').write_text(json.dumps(r,indent=2));print('OVERHEAD_READY',r['ready'],flush=True)
