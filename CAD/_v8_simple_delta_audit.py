"""Exact saved V8 simplification audit. Never modifies published CAD."""
import os,sys,json,ast,hashlib,math,itertools,re
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_screwfree as old,ballgen8_simple as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;SRC=R/'revision_simple_v8/candidate/Ball_v8.FCStd';meta=json.loads(SRC.with_name('simple_build.json').read_text())
assert hashlib.sha256(SRC.read_bytes()).hexdigest()==meta['candidate_sha256'];assert bg._GENERATOR_REVISION==meta['generator_sha256']
ct={}
for n in ast.parse((R/'_v8_simple.py').read_text()).body:
 if isinstance(n,ast.Assign):
  for t in n.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(n.value))
physical=ct['PRINTED']|ct['HARDWARE'];report={'ready':False,'input_sha256':meta['candidate_sha256'],'generator_sha256':bg._GENERATOR_REVISION,'checks':{},'unexpected':[],'contacts':[],'limitations':['CAD mass estimates do not prove printed density, snap fatigue or powered operation.']}
def write():(O/'simple_delta_audit.json').write_text(json.dumps(report,indent=2))
def failure(k,e,t):report['exception']=str(e);write();sys.__excepthook__(k,e,t)
sys.excepthook=failure

def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s

def norm(s):
 def num(m):
  q=round(float(m.group()),10);return format(0. if q==0 else q,'.10f')
 return hashlib.sha256(re.sub(r'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?',num,s.exportBrepToString()).encode()).hexdigest()

base=A.openDocument(str(R/'Ball_v8.FCStd'));baseline={n:shape(base.getObject(n))for n in physical if base.getObject(n)}
d=A.openDocument(str(SRC));p=bg.P(d.Params);m=d.Motion;ss={n:shape(d.getObject(n))for n in physical}
changed={'PendulumFrame','CapR','CapL','GSideExtR','GSideExtL','GWSRetainerClip','GBalancePod','GBalanceCover','GTrimCoins'}
report['topology']={n:{'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume}for n,s in ss.items()}
report['unchanged']={n:norm(s)==norm(baseline[n])for n,s in ss.items()if n not in changed}
assert all(report['unchanged'].values()),'Unexpected unrelated physical geometry changed'
assert all(r['valid']and(r['solids']==1 if n in ct['PRINTED']else True)for n,r in report['topology'].items())

def batch(label,sh,pairs,mode='clear',baseline_contacts=False):
 rr=check_pairs(sh,pairs,workers=4);rows=[]
 for(a,b),v in zip(pairs,rr):
  row={'a':a,'b':b,'volume':v.volume,'bounds':v.bounds};rows.append(row)
  if mode=='capture':
   if v.volume<.02:report['unexpected'].append({'batch':label,'reason':'Missing positive capture',**row})
  elif v.volume>.03:
   inherited=False
   if baseline_contacts and a in baseline and b in baseline:
    br=check_pairs({'a':baseline[a],'b':baseline[b]},[('a','b')],workers=1)[0].volume
    if br>.03 and abs(v.volume-br)<.03:report['contacts'].append({'batch':label,'kind':'Unchanged bounded original fit','baseline_volume':br,**row});inherited=True
   if not inherited:report['unexpected'].append({'batch':label,**row})
 report['checks'][label]={'count':len(pairs),'rows':rows};write()

pairs=sorted({tuple(sorted((a,b)))for a in changed for b in physical if a!=b});batch('affected_static',ss,pairs,baseline_contacts=True)
# Current shaft/head retention and both actual arms slide on under bounded release.
sh={};pairs=[]
for side,sg in [('R',1),('L',-1)]:
 sh['ext'+side]=bg.simple_side_ext(p,sg,.6)
 for dist in(0.,.2,.5,1.,2.,4.,8.,15.,25.,35.):
  key=side+str(dist);q=ss['GArm'+side].copy();q.translate(V(sg*dist,0,0));sh[key]=q;pairs.append((key,'ext'+side))
batch('arm_entry',sh,pairs)
sh={};pairs=[]
for side,sg in [('R',1),('L',-1)]:
 q=ss['GArm'+side].copy();q.translate(V(sg*.5,0,0));sh['arm'+side]=q;sh['ext'+side]=ss['GSideExt'+side];pairs.append(('arm'+side,'ext'+side))
batch('arm_capture',sh,pairs,mode='capture')
# All actual weight-shift placements, not rotating a neutral shaft as a fake motor.
ws={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'}
fixed=changed-ws;sh={n:ss[n]for n in fixed};pairs=[]
for angle in range(-90,91,3):
 m.swing=angle;d.recompute()
 bad=[o.Name for o in d.Objects if 'Invalid'in o.State or'Error'in o.State];assert not bad,bad
 for n in ws:
  key=f'{n}@{angle}';sh[key]=shape(d.getObject(n));pairs +=[(key,b)for b in fixed]
m.swing=0.;d.recompute();batch('actual_ws_motion_changed_fixed',sh,pairs)
def cap_released(side,release):
 sg=1 if side=='R'else-1
 whole=ss['Cap'+side].copy()
 if sg<0:whole=whole.mirror(V(),V(1,0,0))
 he=bg.holder_end(p);root=he+2.6;fixed=whole;pieces=[]
 for angle in bg.CAP_MOUNT_ANGLES:
  tool=bg.rx(bg.box(he-10.1,root,50.,55.,-4.2,4.2),angle)
  leaf=whole.common(tool);fixed=fixed.cut(tool)
  leaf=bg.rx(leaf,-angle)
  if release:
   mat=A.Matrix();mat.A21=-release/12.4;mat.A24=release*root/12.4;leaf=leaf.transformGeometry(mat)
  pieces.append(bg.rx(leaf,angle))
 q=fixed
 for leaf in pieces:q=q.fuse(leaf)
 return q if sg>0 else q.mirror(V(),V(1,0,0))

# New cap leaves deform from their actual root and allow axial cap removal.
sh={'frame':ss['PendulumFrame']};pairs=[];report['cap_release']=[]
for side,sg in [('R',1),('L',-1)]:
 tabs0=bg.simple_cap_tabs(p,sg);body=ss['Cap'+side].cut(tabs0)
 for release in(0.,.35,.7,1.05,1.4):
  q=cap_released(side,release);report['cap_release'].append({'side':side,'release':release,'valid':q.isValid(),'solids':len(q.Solids),'volume':q.Volume})
 for dist in(0.,.5,1.,2.,4.,8.,15.,25.):
  key=side+str(dist);q=cap_released(side,1.4);q.translate(V(sg*dist,0,0));sh[key]=q;pairs.append((key,'frame'))
batch('cap_service',sh,pairs)
sh={'frame':ss['PendulumFrame']};pairs=[]
for side,sg in [('R',1),('L',-1)]:
 q=ss['Cap'+side].copy();q.translate(V(sg*.7,0,0));sh[side]=q;pairs.append((side,'frame'))
batch('cap_capture',sh,pairs,mode='capture')
# Main new assembly: insert pod with CNC, keeperB and shells removed.
fixed=physical-{'GBalancePod','GBalanceCover','GTrimCoins','GBoard_cnc','GSwitchKeeperB','ShellRightJ','ShellLeftJ'}
sh={n:ss[n]for n in fixed};pairs=[]
for dz in(0.,1.,3.,6.,10.,20.,35.,55.,80.):
 key='pod'+str(dz);q=bg.simple_balance_pod(p,1.9);q.translate(V(0,0,dz));sh[key]=q;pairs +=[(key,n)for n in fixed]
batch('pod_install',sh,pairs)
# Broad cover release can lift from the pod with the CNC board removed.
sh={'pod':ss['GBalancePod']};pairs=[]
for dz in(0.,.2,.5,1.,2.,5.,10.,20.,35.):
 key='cover'+str(dz);q=bg.simple_balance_cover(p,.8);q.translate(V(0,0,dz));sh[key]=q;pairs.append((key,'pod'))
batch('cover_service',sh,pairs)
sh={'pod':ss['GBalancePod'],'frame':ss['PendulumFrame']};pairs=[]
q=ss['GBalanceCover'].copy();q.translate(V(0,0,.5));sh['cover_escape']=q;pairs.append(('cover_escape','pod'))
q=ss['GBalancePod'].copy();q.translate(V(0,0,.5));sh['pod_escape']=q;pairs.append(('pod_escape','frame'))
batch('pod_cover_capture',sh,pairs,mode='capture')
# Estimate actual BOM equilibrium with all declared printed parts counted once.
hw={'SideMotorR':280,'SideMotorL':280,'MainMotor':280,'WSMotor':285,'GBoard_cnc':40,'GBoard_steck':13,'GBoard_stepdown':15,'Battery':80,'PoleBearingR':6,'PoleBearingL':6,'GSwitchA':1,'GSwitchB':1,'GXT60':15,'ShellRightJ':202.12,'ShellLeftJ':165.66,'GCoins':96,'GTrimCoins':3*len(ss['GTrimCoins'].Solids)}
def center(s):return sum((v.CenterOfMass*v.Volume for v in s.Solids),V())/sum(v.Volume for v in s.Solids)
mom={'fix':V(),'mov':V()};mass={'fix':0.,'mov':0.};detail=[]
for n,s in ss.items():
 rho=.553 if n=='PendulumFrame' else .92 if n=='BatteryCase' else .734 if n.startswith('Cap') else .85
 kg=hw.get(n,s.Volume*rho/1000)/1000;b='mov'if n in ws else'fix';c=center(s);mom[b]+=c*kg;mass[b]+=kg;detail.append({'name':n,'mass':kg,'center':[c.x,c.y,c.z],'body':b})
mom['fix']+=center(ss['PendulumFrame'])*.035;mass['fix']+=.035
f,a=mom['fix'],mom['mov']
def lean(t):
 t=math.radians(t);x=f.x+a.x*math.cos(t)-a.z*math.sin(t);z=f.z+a.x*math.sin(t)+a.z*math.cos(t);return math.degrees(math.atan2(x,math.hypot(f.y+a.y,z)))
vv=[lean(-90+i*.05)for i in range(3601)];report['mass']={'moments':{k:[v.x,v.y,v.z]for k,v in mom.items()},'mass':mass,'parts':detail,'extrema':[min(vv),max(vv)],'neutral':lean(0),'balance_x':float(d.Params.balance_x),'recommended_shift_x':-f.x/sum(x['mass']for x in detail if x['name']in('GBalancePod','GBalanceCover','GTrimCoins'))}
report['ready']=not report['unexpected']and all(x['valid']and x['solids']==1 for x in report['cap_release']);write();print('DELTA_AUDIT',report['ready'],'issues',len(report['unexpected']),'MASS',report['mass']['extrema'],flush=True)
