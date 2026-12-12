"""Exact checkpoint screwfree release, open-mouth and support-access checks.

This bounds the geometric space for named snap deflections; it does not prove
printed-material bending strength or substitute for a real assembly fit test.
"""
import os,sys,json,hashlib,ast,itertools
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v5/Ball_v7.FCStd';meta=json.loads(src.with_name('v7_screwfree_build.json').read_text());assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['provenance']['candidate_sha256'];assert bg._GENERATOR_REVISION==meta['provenance']['generator_sha256']
contract={}
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for target in node.targets:
   if isinstance(target,ast.Name) and target.id in ('PRINTED','HARDWARE'):contract[target.id]=set(ast.literal_eval(node.value))
physical=contract['PRINTED']|contract['HARDWARE'];d=App.openDocument(str(src));p=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
sh={n:world(d.getObject(n)) for n in physical};pairs=[];r={'ready':False,'input_sha256':meta['provenance']['candidate_sha256'],'generator_sha256':bg._GENERATOR_REVISION,'checker_sha256':hashlib.sha256((R/'tools/parallel_collision.py').read_bytes()).hexdigest(),'checks':{},'limitations':['Snap strength, repeated bending, printer fit and real support removal require physical tests.']}
# Axial cap insertion after spreading ONLY its two named catch leaves. Their
# roots/bridges are outboard of every obstacle throughout this outward path.
for side,sign in (('R',1),('L',-1)):
 rigid=sh['Cap'+side].cut(bg.cap_clip(p,sign))
 for dist in (0.,.5,1.,2.,3.,5.,8.,12.,20.,40.):
  n='cap-entry'+side+str(dist);s=rigid.copy();s.translate(App.Vector(sign*dist,0,0));sh[n]=s
  for other in ('PendulumFrame','GArmGear'+side,'GArmPinion'+side,'SideMotor'+side,'GArmLid'+side):pairs.append((n,other))
values=check_pairs(sh,pairs,workers=3);r['checks']['cap_entry']={'pairs':len(pairs),'pair_volumes':[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)],'hits':[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,values) if v.volume>.01],'deflection_bound_mm':.9,'excluded':'Only the actual two CapClip leaf/root construction solids, not arbitrary cap material. Root bridges are outboard of frame end.'}
# Individual cap release corridor at the outward side of each finger. Shells
# and arms are removed first; the actual internal geared mechanism remains.
pairs=[];he=bg.holder_end(p)
for side,sign in (('R',1),('L',-1)):
 for i,(y,z) in enumerate(bg.cap_mount_points(p)):
  angle=__import__('math').atan2(z,y);u=App.Vector(0,__import__('math').cos(angle),__import__('math').sin(angle));center=App.Vector(sign*(he-1.),y,z)+u*5.6
  n='cap-release'+side+str(i);sh[n]=Part.makeCylinder(1.,12.,center,u)
  for other in physical-{'ShellRightJ','ShellLeftJ','GArmR','GArmL','GArmKeeperR','GArmKeeperL','Cap'+side}:pairs.append((n,other))
values=check_pairs(sh,pairs,workers=3);r['checks']['cap_release_tools']={'pairs':len(pairs),'pair_volumes':[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)],'tool_diameter_mm':2.,'hits':[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,values) if v.volume>.01]}
# Arm keys withdraw radially from exposed necks, after removing only the
# flexing neck mate from the obstacle list. There is no closed captive pin.
pairs=[]
for side in ('R','L'):
 for dist in (0.,.5,1.,2.,3.,5.,8.,12.):
  n='arm-key'+side+str(dist);s=sh['GArmKeeper'+side].copy();s.translate(App.Vector(0,dist,0));sh[n]=s
  for other in physical-{'GArmKeeper'+side,'GSideExt'+side}:pairs.append((n,other))
values=check_pairs(sh,pairs,workers=3);r['checks']['arm_key_release']={'pairs':len(pairs),'pair_volumes':[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)],'neck_diameter_mm':3.2,'mouth_mm':3.,'nominal_jaw_deflection_each_mm':.1,'hits':[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,values) if v.volume>.01]}
# Winder straps release sideways. Exclude only the two local peg head/neck
# envelopes from the frame, retaining every other surrounding frame feature.
pairs=[]
for name,g in bg.winder_records(p).items():
 pegclear=bg.fuse([Part.makeCylinder(4.5,3.0,App.Vector(g['x'],y,g['z1']-2.6)) for y in g['ys']]);frame=sh['PendulumFrame'].cut(pegclear);framekey='winder-frame'+name;sh[framekey]=frame
 direction=1 if name=='R' else -1
 for dist in (0.,.5,1.,2.,3.,5.,8.,12.):
  n='winder-key'+name+str(dist);s=sh['GWinderKeeper'+name].copy();s.translate(App.Vector(direction*dist,0,0));sh[n]=s;pairs.append((n,framekey))
  for other in physical-{'PendulumFrame','GWinderKeeper'+name,'ShellRightJ','ShellLeftJ'}:pairs.append((n,other))
values=check_pairs(sh,pairs,workers=3);r['checks']['winder_strap_release']={'pairs':len(pairs),'pair_volumes':[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)],'peg_neck_diameter_mm':4.6,'mouth_mm':4.2,'nominal_jaw_deflection_each_mm':.2,'hits':[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,values) if v.volume>.01]}
# Load/unload coins outside the frame. Floor-support extraction uses the full
# straight19mm corridor through the rear wall, stopping before the closed floor.
pairs=[]
for dist in (0.,1.,2.,5.,10.,20.,40.,60.):
 n='coin-load'+str(dist);s=sh['GCoins'].copy();s.translate(App.Vector(0,-dist,0));sh[n]=s;pairs.append((n,'BatteryCase'))
for i,(x,z,y0,y1) in enumerate(bg.arm_coin_tubes(p)):
 end=y0+bg._coin_count(p,y0,y1)*p.arm_coin_thickness-.3;start=bg.ws_geom(p)['y0']-20.
 n='coin-support-extraction'+str(i);sh[n]=Part.makeCylinder(9.5,end-start,App.Vector(x,start,z),App.Vector(0,1,0));pairs.append((n,'BatteryCase'))
values=check_pairs(sh,pairs,workers=3);r['checks']['coin_loading_and_support_access']={'pairs':len(pairs),'pair_volumes':[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)],'support_extraction_diameter_mm':19.,'cup_bore_diameter_mm':p.arm_coin_diameter+2*p.arm_coin_fit,'hits':[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,values) if v.volume>.01]}
# Exposed upper mainkey release and both open receiver support channels.
pairs=[];c=bg.sf_main_center(p);x=p.main_motor_front_x+10.2
sh['main-key-release-tool']=Part.makeCylinder(.65,50.,App.Vector(x,6.6,c.z+11.6))
for other in physical-{'GMainFork','ShellRightJ','ShellLeftJ'}:pairs.append(('main-key-release-tool',other))
for sign in (-1,1):
 za,zb=sorted((c.z+sign*3.2,c.z+sign*10.4));key='receiver-support-channel'+str(sign);sh[key]=bg.box(x-.85,x+.85,-1.,35.,za,zb);pairs.append((key,'PendulumFrame'))
values=check_pairs(sh,pairs,workers=3);r['checks']['main_key_release_and_support_channels']={'pairs':len(pairs),'pair_volumes':[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,values)],'tool_diameter_mm':1.3,'open_support_channel_blade_mm':[1.7,7.2],'hits':[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds} for (a,b),v in zip(pairs,values) if v.volume>.01]}
r['ready']=all(not row['hits'] for row in r['checks'].values());r['input_unchanged']=hashlib.sha256(src.read_bytes()).hexdigest()==r['input_sha256'];r['ready'] &=r['input_unchanged'];(O/'v7_screwfree_access.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
