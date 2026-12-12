"""Exact stock stepdown and battery paths, actual rooted material release."""
import os,sys,json,hashlib,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
import v8_existing_mount_release_candidate as inherited
V=A.Vector;src=R/'revision_layout_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);physical=set()
for node in ast.parse((R/'_v7_layout.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
sh={n:world(n)for n in physical};frame=sh['PendulumFrame'];report={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'states':{},'batches':{}}
def write():(O/'layout_remaining_mounts.json').write_text(json.dumps(report,indent=2))
def fail(t,e,tb):report['exception']=str(e);write();sys.__excepthook__(t,e,tb)
sys.excepthook=fail

def battery(delta):
 if delta==0:return frame.copy()
 B=b.bay_geom(p);root=B['zo0']+p.battery_tongue_length;ym=(B['y0']+B['y1'])/2;tw=p.battery_tongue_width/2
 region=b.box(p.battery_x+B['xb']-p.battery_snap-.2,p.battery_x+B['xo']+.1,ym-tw-.001,ym+tw+.001,B['zo0']-.1,root)
 M=A.Matrix();k=-delta/p.battery_tongue_length;M.A13=k;M.A14=-k*root
 return inherited.release(frame.copy(),region,M)
released={}
for name,make in [('Battery',battery),('Stepdown',lambda a:inherited.stepdown(b,p,frame.copy(),a)if a else frame.copy())]:
 rows=[]
 for a in(0.,.3,.6,.9,1.2):
  s=make(a);row={'release_mm':a,'valid':s.isValid(),'solids':len(s.Solids),'volume_delta':s.Volume-frame.Volume};rows.append(row);report['states'][name]=rows;write();assert row['valid']and row['solids']==1 and abs(row['volume_delta'])<.02
 released[name]=s
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GArmSpacerR','GArmSpacerL'}
for name,stock,axis,off in [('Stepdown','GBoard_stepdown',V(-1,0,0),{'GBoard_cnc'}),('Battery','Battery',V(0,0,-1),set())]:
 ss=dict(sh);ss['released_frame']=released[name];pairs=[]
 for dist in(0.,.2,.5,1.,2.,4.,8.,16.,32.,48.,64.,80.,100.):
  n=f'{name}{dist}';ss[n]=sh[stock].copy();ss[n].translate(axis*dist)
  for other in physical-external-off-{stock,'PendulumFrame'}:pairs.append((n,other))
  pairs.append((n,'released_frame'))
 rr=check_pairs(ss,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];report['batches'][name]={'complete':len(rows)==len(pairs),'rows':rows,'hits':[r for r in rows if r['volume']>.001]};write()
report['ready']=all(not v['hits']and v['complete']for v in report['batches'].values());write();print('REMAINING MOUNTS',report['ready'],flush=True)
