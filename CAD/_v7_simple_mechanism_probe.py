"""Targeted actual rooted integral-head and restored-spool prototype."""
import os,sys,json,math,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_screwfree as old
import ballgen7_simple as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v7.FCStd'));p=b.P(d.Params)
sh={}
names=[]
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):names+=list(ast.literal_eval(node.value))
for n in names:
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);sh[n]=s
report={'ready':False,'release':[],'hits':[]};pairs=[]
for side,sx in [('R',1),('L',-1)]:
 for r in (0.,.15,.3,.45,.6):
  s=b.side_ext(p,sx,r);key=f'ext{side}_{r}';sh[key]=s;report['release'].append({'part':key,'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume})
  if r==.6:
   for dist in(0.,.5,1.,2.,3.,5.,8.,12.,20.,35.):
    key2=f'entry{side}_{dist}';arm=sh['GArm'+side].copy();arm.translate(V(sx*dist,0,0));sh[key2]=arm;pairs.append((key2,key))
  elif r==0:
   for n in names:
    if n not in('GSideExt'+side,'GArmKeeper'+side):pairs.append((key,n))
spools=b.cable_winders(p);sh['newspools']=spools
for sn,ss in [('rightspool',b.top_winder(p,1)),('leftspool',b.top_winder(p,-1)),('mainspool',b.winder(p,'y',V(-13.05,-53,0),10,41,59))]:
 sh[sn]=ss
 for n in ('ShellRightJ','ShellLeftJ'):pairs.append((sn,n))
for n in names:
 if n!='PendulumFrame' and not n.startswith('GWinderKeeper'):pairs.append(('newspools',n))
for ang in range(-90,91,5):
 for n in ('BatteryCase','GCoins','WSMotor','WSGearPrint','GCoinRetainer0','GCoinRetainer1'):
  key=f'sw{ang}{n}';s=sh[n].copy();s.rotate(V(),V(0,1,0),-ang);sh[key]=s;pairs.append(('newspools',key))
results=check_pairs(sh,pairs,workers=3)
report['pairs']=[{'a':a,'b':bb,'volume':v.volume}for(a,bb),v in zip(pairs,results)]
report['hits']=[r for r in report['pairs']if r['volume']>.01]
report['ready']=not report['hits'] and all(r['valid'] and r['solids']==1 for r in report['release'])
(O/'v7_mechanism_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items()if k!='pairs'}),flush=True)
