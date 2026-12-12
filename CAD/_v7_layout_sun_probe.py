"""Prototype the rooted long-arm sun key against all exact current stock."""
import os,sys,json,math,hashlib,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_layout_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
physical=set()
for node in ast.parse((R/'_v7_layout.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
sh={n:world(n)for n in physical-{'GWSRetainerClip'}};old=sh['PendulumFrame'];sh['PendulumFrame']=old.cut(b._layout_split_stub(p)).fuse(b.stub(p));old_sun=sh['GArmPlateR'].copy();sh['GArmPlateR']=b.fixed_gear(p);sh['new_sun_added_material']=sh['GArmPlateR'].cut(old_sun);sh['GWSRetainerClip']=b.layout_ws_retainer(p)
r={'ready':False,'source_sha256':b._GENERATOR_REVISION,'states':{},'batches':{}}
def write():(O/'layout_sun_probe.json').write_text(json.dumps(r,indent=2))
def batch(label,pairs,positive=False):
 vs=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,vs)];r['batches'][label]={'complete':len(vs)==len(pairs),'rows':rows,'hits':[q for q in rows if(q['volume']<=.001 if positive else q['volume']>.001)]};write()
for rel in(0.,.1,.2,.3,.4):
 q=b.layout_ws_retainer(p,rel);r['states'][str(rel)]={'valid':q.isValid(),'solids':len(q.Solids),'volume_delta_mm3':q.Volume-sh['GWSRetainerClip'].Volume};write();assert q.isValid()and len(q.Solids)==1 and abs(q.Volume-sh['GWSRetainerClip'].Volume)<.02
sh['released_key']=b.layout_ws_retainer(p,.3)
external={'ShellRightJ','ShellLeftJ','GArmR','GArmL','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}
pairs=[]
for n in('GArmPlateR','GWSRetainerClip'):
 for other in physical-{n}:pairs.append((n,other))
batch('new_parts_static',pairs)
pairs=[]
for dist in(0.,.1,.2,.3,.5,1.,2.,4.,8.,16.,32.,60.):
 key='sun_entry'+str(dist);sh[key]=sh['GArmPlateR'].copy();sh[key].translate(V(0,dist,0))
 for other in physical-external-{'GArmPlateR','GWSRetainerClip','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,other))
batch('actual_sun_entry',pairs)
pairs=[]
for dist in(0.,.1,.2,.3,.5,1.,2.,4.,8.,16.,32.,60.):
 key='key_entry'+str(dist);sh[key]=sh['released_key'].copy();sh[key].translate(V(0,0,dist))
 for other in physical-{'GWSRetainerClip','ShellRightJ','ShellLeftJ'}:pairs.append((key,other))
batch('actual_key_entry',pairs)
pairs=[]
for sign in(-1,1):
 for dist in(.5,1.):
  key='sun_capture'+str(sign)+str(dist);sh[key]=sh['GArmPlateR'].copy();sh[key].translate(V(0,sign*dist,0));pairs.append((key,'GWSRetainerClip'if sign>0 else'PendulumFrame'))
for dist in(1.,1.2,1.4):
 key='key_capture'+str(dist);sh[key]=sh['GWSRetainerClip'].copy();sh[key].translate(V(0,0,dist));pairs.append((key,'PendulumFrame'))
batch('positive_capture',pairs,True)
pairs=[]
for ang in range(-90,91,3):
 for n in('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'):
  key='swing'+str(ang)+n;sh[key]=b.ry(sh[n],ang);pairs.extend(((key,'GWSRetainerClip'),(key,'new_sun_added_material')))
batch('all_WS_swing_against_new_key_and_added_sun_boss',pairs)
r['swing_scope']='Actual final audit must repeat Motion coupled teeth. This probe only tests new key and added R6 boss; raw orbit does not rotate pinion teeth and is not a gear-mesh test.'
r['frame']={'valid':sh['PendulumFrame'].isValid(),'solids':len(sh['PendulumFrame'].Solids)};r['ready']=r['frame']['valid']and r['frame']['solids']==1 and all(not q['hits']and q['complete']for q in r['batches'].values());write();print('SUN PROBE',r['ready'],[(k,v['hits'][:3])for k,v in r['batches'].items()],flush=True)
