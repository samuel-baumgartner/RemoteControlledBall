"""Real remote prospective-frame/keeper paths, captures, tool and WS checks."""
import os,sys,json,hashlib,ast
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
from v7_switch_keeper_geometry import functions
cuts,keeper,local_cuts=functions(bg)
src=R/'validation_v7_screwfree/checkpoint_v4/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
physical=set()
for n in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)and t.id in ('PRINTED','HARDWARE')for t in n.targets):physical.update(ast.literal_eval(n.value))
sh={n:world(d.getObject(n))for n in physical};sh['PendulumFrame']=sh['PendulumFrame'].cut(cuts(p));r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'parts':{},'batches':{}}
for side,sign in (('A',1),('B',-1)):
 sh['Keeper'+side]=keeper(p,sign);sh['Released'+side]=keeper(p,sign,.6)
for n in ['PendulumFrame','KeeperA','KeeperB','ReleasedA','ReleasedB']:
 s=sh[n];r['parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume};s.exportBrep(str(O/(n+'.brep')))
def batch(name,pairs,capture=False):
 rr=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}for(a,b),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.01] if not capture else[q for q in rows if q['volume']<=.01];r['batches'][name]={'pairs':len(rows),'hits':hits,'pair_volumes':rows};(O/'v7_switch_keeper_probe.json').write_text(json.dumps(r,indent=2));print(name,'hits',len(hits),flush=True)
# Closed fit, keeper-release motion and stock switch straight insertion.
pairs=[]
for side,sign in (('A',1),('B',-1)):
 for dist in (0.,.2,.5,1.,2.,3.,5.,10.,20.,35.,60.):
  k='switch-entry'+side+str(dist);s=sh['GSwitch'+side].copy();s.translate(App.Vector(0,dist,0));sh[k]=s;pairs.append((k,'PendulumFrame'))
 for dist in (0.,.2,.5,1.,2.,3.,5.,10.,20.,35.):
  k='keeper-entry'+side+str(dist);s=sh['Released'+side].copy();s.translate(App.Vector(0,dist,0));sh[k]=s
  for n in physical-{'ShellRightJ','ShellLeftJ'}:pairs.append((k,n))
 for n in physical-{'ShellRightJ','ShellLeftJ'}:pairs.append(('Keeper'+side,n))
batch('assembly',pairs)
# All6 independent switch and keeper escape directions, actual prospective frame.
pairs=[]
for name in ('GSwitchA','GSwitchB','KeeperA','KeeperB'):
 for axis in range(3):
  for sign in (-1,1):
   key='capture'+name+str(axis)+str(sign);s=sh[name].copy();s.translate(V:=App.Vector(*(sign*.5 if i==axis else 0 for i in range(3))));sh[key]=s
   # Query aggregate of actual installed blockers, to record bound for eachdir.
   target='blockers'+name;sh[target]=Part.makeCompound([sh[n]for n in ('PendulumFrame','KeeperA','KeeperB','GSwitchA','GSwitchB')if n!=name]);pairs.append((key,target))
batch('capture',pairs,True)
# Top-finger release reachable from above, boards removed first ifnecessary.
pairs=[]
for side,sign in (('A',1),('B',-1)):
 U,vh,wh=bg.head_dims(p);M=bg.stop_matrix(p,sign);point=M.multVec(App.Vector(-U-.6,0,-12.));key='release-tool'+side;direction=App.Vector(-sign,0,-.1);direction.normalize();sh[key]=Part.makeCylinder(.65,30.,point,direction)
 for n in physical-{'GSwitch'+side,'ShellRightJ','ShellLeftJ','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,n))
batch('release_tools',pairs)
# Dense actual moving envelopes vs both fixed keepers and changed Frame.
pairs=[]
for angle in range(-90,91,3):
 for name in ('BatteryCase','GCoins','WSMotor','WSGearPrint','GCoinRetainer0','GCoinRetainer1'):
  k=str(angle)+name;sh[k]=bg.ry(sh[name],angle)
  for other in ('KeeperA','KeeperB'):pairs.append((k,other))
batch('denseWS',pairs)
r['ready']=all(v['valid']and v['solids']==1 for v in r['parts'].values()) and all(not v['hits']for v in r['batches'].values());(O/'v7_switch_keeper_probe.json').write_text(json.dumps(r,indent=2));print('KEEPER READY',r['ready'],flush=True)
