import os,sys,json,itertools
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_layout
import ballgen8_integral as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v8.FCStd'));p=b.P(d.Params)
r={'ready':False,'states':{},'batches':{}}
def write():(O/'prototype.json').write_text(json.dumps(r,indent=2))
def shape(o):
 q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
ct={}
import ast
for n in ast.parse((R/'_v8_layout.py').read_text()).body:
 if isinstance(n,ast.Assign):
  for t in n.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(n.value))
physical=(ct['PRINTED']|ct['HARDWARE'])-{'GWSMotorKeeper','GMainPinionFork','GXT60Gate'}
ss={n:shape(d.getObject(n))for n in physical};oldcase=ss['BatteryCase'];oldframe=ss['PendulumFrame'];case=b.integral_ws_cradle(p);frame=b.integral_xt60_frame(p,oldframe)
for n,q in [('case',case),('frame',frame)]:
 r['states'][n]={'valid':q.isValid(),'solids':len(q.Solids),'volume':q.Volume};q.exportBrep(str(O/(n+'.brep')))
write()
def batch(name,sh,pairs,capture=False):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[x for x in rows if(x['volume']<.001 if capture else x['volume']>.02)];r['batches'][name]={'passed':not hits,'rows':rows,'hits':hits};write();print(name,len(pairs),'hits',hits[:12],flush=True)
ss.update(BatteryCase=case,PendulumFrame=frame)
batch('static_changed',ss,[(a,n)for a in('BatteryCase','PendulumFrame')for n in physical-{a}])
sh=dict(ss);pairs=[]
for name,release in [('case',0.),('case',.8),('case',1.6),('case',2.4),('case',3.2),('frame',0.),('frame',.45),('frame',.9),('frame',1.35),('frame',1.8)]:
 q=b.integral_ws_cradle(p,release)if name=='case'else b.integral_xt60_frame(p,oldframe,release);key=f'{name}release{release}';sh[key]=q;r['states'][key]={'valid':q.isValid(),'solids':len(q.Solids),'volume_delta':q.Volume-(case.Volume if name=='case'else frame.Volume)}
 sh[name+'Release']=q
write()
# Bench motor rear-entry with the shaft/pinion initially located in the open
# fork. Later compare the full loaded module against the actual fixed frame.
sh['releasedCase']=b.integral_ws_cradle(p,3.2);pairs=[]
for dist in(0.,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.):
 q=ss['WSMotor'].copy();q.translate(V(0,-dist,0));key='motorEntry'+str(dist);sh[key]=q;pairs.append((key,'releasedCase'));pairs.append((key,'WSGearPrint'))
batch('motor_bench_rear_entry',sh,pairs)
sh=dict(ss);sh['releasedFrame']=b.integral_xt60_frame(p,oldframe,1.8);pairs=[]
for dist in(0.,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.):
 q=ss['GXT60'].copy();q.translate(V(0,-dist,0));key='plugEntry'+str(dist);sh[key]=q;pairs.append((key,'releasedFrame'))
batch('XT_track_entry',sh,pairs)
sh=dict(ss);pairs=[]
for name,block in [('WSMotor','BatteryCase'),('GXT60','PendulumFrame')]:
 for ax in range(3):
  for sg in(-1,1):
   q=ss[name].copy();delta=[0.,0.,0.];delta[ax]=sg*1.;q.translate(V(*delta));key=f'{name}capture{ax}:{sg}';sh[key]=q;pairs.append((key,block))
batch('six_direction_capture',sh,pairs,True)
r['ready']=all(x['valid']and x['solids']==1 and abs(x.get('volume_delta',0))<.02 for x in r['states'].values())and all(x['passed']for x in r['batches'].values());write();print('PROTO_READY',r['ready'],flush=True)
