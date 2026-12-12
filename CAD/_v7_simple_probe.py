"""Read-only V7 mass/space probe for the simplified balance revision."""
import os,sys,json,math,ast,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_screwfree as b
R=Path(__file__).resolve().parent; O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector
contract={}
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name) and t.id in ('PRINTED','HARDWARE'):contract[t.id]=ast.literal_eval(node.value)
d=A.openDocument(str(R/'Ball_v7.FCStd'));sh={}
for n in contract['PRINTED']+contract['HARDWARE']:
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);sh[n]=s
moving={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'}
def com(s):return sum((q.CenterOfMass*q.Volume for q in s.Solids),V())/sum(q.Volume for q in s.Solids)
hw={'SideMotorR':280,'SideMotorL':280,'MainMotor':280,'WSMotor':280,'GBoard_cnc':40,'GBoard_steck':13,'GBoard_stepdown':15,'Battery':80,'PoleBearingR':6,'PoleBearingL':6,'GSwitchA':1,'GSwitchB':1,'GXT60':15,'GCoins':96}
rows=[];moment={'fix':V(),'mov':V()};mass={'fix':0.,'mov':0.}
for n,s in sh.items():
 if n in ('ShellRightJ','ShellLeftJ'):continue
 rho=.553 if n=='PendulumFrame' else .92 if n=='BatteryCase' else .734 if n.startswith('Cap') else .85
 m=hw.get(n,rho*s.Volume/1000)/1000;c=com(s);g='mov' if n in moving else 'fix';mass[g]+=m;moment[g]+=c*m
 rows.append(dict(name=n,mass_kg=m,com=[c.x,c.y,c.z],body=g,bounds=[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]))
# Actual stock wire allowance placed at frame and WS motor, explicitly estimated.
for g,n,m in [('fix','PendulumFrame',.035),('mov','WSMotor',.005)]:mass[g]+=m;moment[g]+=com(sh[n])*m
f,a=moment['fix'],moment['mov']
def lean(t):
 t=math.radians(t);x=f.x+a.x*math.cos(t)-a.z*math.sin(t);z=f.z+a.x*math.sin(t)+a.z*math.cos(t);return math.degrees(math.atan2(x,math.hypot(f.y+a.y,z)))
rr={'parts':rows,'mass':mass,'moments':{k:[v.x,v.y,v.z]for k,v in moment.items()},'baseline_extrema':[min(lean(-90+i*.05)for i in range(3601)),max(lean(-90+i*.05)for i in range(3601))]}
(O/'v7_mass_space.json').write_text(json.dumps(rr,indent=2));print(json.dumps({k:v for k,v in rr.items() if k!='parts'}),flush=True)
# Coarse coin-stack candidate spaces, actual installed shapes including shell.
candidates={};pairs=[]
for x in (-35.,-42.,-49.,-56.):
 for y in (-66.,-58.,-50.,-42.):
  for z in (-10.,-25.,-40.,-55.,-70.):
   # 18x10Rp coins alongY: coin envelope19.15diam/26.1long plus1.6mm shell.
   name=f'trim_{x}_{y}_{z}';s=Part.makeCylinder(11.5,29.3,V(x,y,z),V(0,1,0));candidates[name]=s
   pairs.extend((name,n)for n in sh)
res=check_pairs({**sh,**candidates},pairs,workers=3)
cs={name:[]for name in candidates}
for(a,n),v in zip(pairs,res):
 if v.volume>.01:cs[a].append({'part':n,'volume':v.volume})
rr['candidates']={n:v for n,v in cs.items()};rr['clear']=[n for n,v in cs.items()if not v]
(O/'v7_mass_space.json').write_text(json.dumps(rr,indent=2));print('CLEAR',rr['clear'],flush=True)
