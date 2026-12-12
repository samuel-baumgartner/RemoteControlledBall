import os,sys,json,ast,math
from pathlib import Path
import FreeCAD as A,Part
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
import ballgen8_screwfree as old,ballgen8_simple as bg
from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v8.FCStd'));p=bg.P(d.Params)
contract={}
for node in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):contract[t.id]=set(ast.literal_eval(node.value))
physical=contract['PRINTED']|contract['HARDWARE'];removed={n for n in physical if n.startswith(('GWinderKeeper','GCapKey'))}
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
ss={n:world(d.getObject(n))for n in physical if n not in removed};out={'topology':{},'checks':{},'release':[]}
def check(name,shapes,pairs):
 rr=check_pairs(shapes,pairs,workers=4);rows=[{'a':a,'b':b,'volume':r.volume,'bounds':r.bounds}for(a,b),r in zip(pairs,rr)]
 out['checks'][name]=rows;(O/'high_service_probe.json').write_text(json.dumps(out,indent=2));return rows
q=ss['PendulumFrame'].cut(bg.simple_balance_track_clearance(p)).fuse(bg.simple_balance_rail(p));ss['frame_probe']=q
out['topology']['frame']={'valid':q.isValid(),'solids':len(q.Solids),'volume':q.Volume,'pieces':[{'volume':v.Volume,'bounds':str(v.BoundBox)}for v in q.Solids]}
for name,fun in [('pod',bg.simple_balance_pod),('cover',bg.simple_balance_cover),('coins',bg.simple_balance_coins),('rail',bg.simple_balance_rail),('wskey',bg.sf_ws_retainer)]:
 s=fun(p);ss[name]=s;out['topology'][name]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume}
 fixed={n:v for n,v in ss.items()if n not in('PendulumFrame','pod','cover','coins','rail','wskey')and not n.startswith(('GCap','GWinder'))}
 if name=='rail':fixed.pop('frame_probe')
 if name=='wskey':fixed.pop('GWSRetainerClip',None)
 check(name,{name:s,**fixed},[(name,n)for n in fixed])
check('pod_cover',{'pod':ss['pod'],'cover':ss['cover']},[('pod','cover')])
for r in (0.,.5,1.,1.5,1.9):
 s=bg.simple_balance_pod(p,r);out['release'].append({'release':r,'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume})
out['cover_release']=[{'r':r,'valid':bg.simple_balance_cover(p,r).isValid(),'solids':len(bg.simple_balance_cover(p,r).Solids),'volume':bg.simple_balance_cover(p,r).Volume}for r in(0.,.2,.4,.6,.8)]
# CNC removed for top installation; rail remains, all other original parts present.
fixed={n:v for n,v in ss.items()if n not in ('PendulumFrame','GBoard_cnc','GSwitchKeeperB','ShellRightJ','ShellLeftJ','pod','cover','coins','rail')};shapes=dict(fixed);pairs=[]
for dz in (0.,1.,3.,6.,10.,20.,35.,55.,80.):
 s=bg.simple_balance_pod(p,1.9);s.translate(V(0,0,dz));key='entry'+str(dz);shapes[key]=s;pairs +=[(key,n)for n in fixed]
check('entry',shapes,pairs)
# Side motors and lids lift+Z with pod absent but actual rail present.
fixed={n:v for n,v in ss.items()if n in ('rail',)};shapes=dict(fixed);pairs=[]
for name in ('SideMotorR','SideMotorL','GArmLidR','GArmLidL'):
 for dz in (0.,5.,10.,20.,40.,70.,100.):
  s=ss[name].copy();s.translate(V(0,0,dz));key=name+str(dz);shapes[key]=s;pairs.append((key,'rail'))
check('side_entry_rail',shapes,pairs)
(O/'high_service_probe.json').write_text(json.dumps(out,indent=2));print('HIGH_SERVICE_DONE',out['topology'],flush=True)
