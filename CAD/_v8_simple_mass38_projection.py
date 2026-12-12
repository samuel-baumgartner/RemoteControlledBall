"""Read-only measurements and exposed balance-cup space probe, shared AWS only."""
import FreeCAD as A,Part,os,json,sys,math,ast
from pathlib import Path
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
import ballgen8_screwfree as bg
import ballgen8_simple as bgnew
from parallel_collision import check_pairs
V=A.Vector
d=A.openDocument(str(R/'revision_simple_v8/prototype_28/Ball_v8.FCStd'))
c={}
for n in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(n,ast.Assign):
  for t in n.targets:
   if isinstance(t,ast.Name) and t.id in ('PRINTED','HARDWARE'):c[t.id]=set(ast.literal_eval(n.value))
physical=set(json.loads((R/'revision_simple_v8/prototype_28/simple_build.json').read_text())['topology']);ws={'BatteryCase','GCoins','WSMotor','WSGearPrint','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'}
def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
ss={n:shape(d.getObject(n))for n in physical}
def center(s):return sum((q.CenterOfMass*q.Volume for q in s.Solids),V())/sum(q.Volume for q in s.Solids)
hwm={'SideMotorR':280,'SideMotorL':280,'MainMotor':280,'WSMotor':285,'GBoard_cnc':40,'GBoard_steck':13,'GBoard_stepdown':15,'Battery':80,'PoleBearingR':6,'PoleBearingL':6,'GSwitchA':1,'GSwitchB':1,'GXT60':15,'GCoins':96,'GTrimCoins':84,'ShellRightJ':202.12,'ShellLeftJ':165.66}
rows=[];mom={'fix':V(),'mov':V()}
for n,s in ss.items():
 rho=.553 if n=='PendulumFrame' else .92 if n=='BatteryCase' else .734 if n.startswith('Cap') else .85
 m=hwm.get(n,s.Volume*rho/1000)/1000;b='mov'if n in ws else'fix';com=center(s);mom[b]+=com*m
 rows.append({'name':n,'mass_kg':m,'center':[com.x,com.y,com.z],'body':b,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]})
#35g fixed wiring at frame COM, a conservative repeat of project BOM.
mom['fix']+=center(ss['PendulumFrame'])*.035
out={'rows':rows,'moments':{k:[q.x,q.y,q.z]for k,q in mom.items()},'tests':[]}
(O/'measurements.json').write_text(json.dumps(out,indent=2))

# Replace only the three balance-pod operands in the mass estimate; compare
# existing frozen native frame against the proven38coin extendedcup geometry.
new={'GBalancePod':bgnew.simple_balance_pod(bgnew.P(d.Params)), 'GBalanceCover':bgnew.simple_balance_cover(bgnew.P(d.Params)), 'GTrimCoins':bgnew.simple_balance_coins(bgnew.P(d.Params))}
f=mom['fix']
for name,q in new.items():
 old=next(r for r in rows if r['name']==name);f-=V(*old['center'])*old['mass_kg'];kg=.114 if name=='GTrimCoins'else q.Volume*.85/1e6;f+=center(q)*kg
newmass=.114+sum(q.Volume*.85/1e6 for n,q in new.items()if n!='GTrimCoins')
out['projected38_fixed']=[f.x,f.y,f.z];out['shift_to_balance']=-f.x/newmass;out['balance_x_target']=d.Params.balance_x.Value-f.x/newmass
(O/'mass38_projection.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items()if k not in('rows','tests')}),flush=True)
