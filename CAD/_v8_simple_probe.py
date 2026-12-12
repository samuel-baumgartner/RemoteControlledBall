"""Read-only measurements and exposed balance-cup space probe, shared AWS only."""
import FreeCAD as A,Part,os,json,sys,math,ast
from pathlib import Path
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
import ballgen8_screwfree as bg
from parallel_collision import check_pairs
V=A.Vector
d=A.openDocument(str(R/'Ball_v8.FCStd'))
c={}
for n in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(n,ast.Assign):
  for t in n.targets:
   if isinstance(t,ast.Name) and t.id in ('PRINTED','HARDWARE'):c[t.id]=set(ast.literal_eval(n.value))
physical=c['PRINTED']|c['HARDWARE'];ws={'BatteryCase','GCoins','WSMotor','WSGearPrint','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'}
def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
ss={n:shape(d.getObject(n))for n in physical}
def center(s):return sum((q.CenterOfMass*q.Volume for q in s.Solids),V())/sum(q.Volume for q in s.Solids)
hwm={'SideMotorR':280,'SideMotorL':280,'MainMotor':280,'WSMotor':285,'GBoard_cnc':40,'GBoard_steck':13,'GBoard_stepdown':15,'Battery':80,'PoleBearingR':6,'PoleBearingL':6,'GSwitchA':1,'GSwitchB':1,'GXT60':15,'GCoins':96}
rows=[];mom={'fix':V(),'mov':V()}
for n,s in ss.items():
 if n.startswith('Shell'):continue
 rho=.553 if n=='PendulumFrame' else .92 if n=='BatteryCase' else .734 if n.startswith('Cap') else .85
 m=hwm.get(n,s.Volume*rho/1000)/1000;b='mov'if n in ws else'fix';com=center(s);mom[b]+=com*m
 rows.append({'name':n,'mass_kg':m,'center':[com.x,com.y,com.z],'body':b,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]})
#35g fixed wiring at frame COM, a conservative repeat of project BOM.
mom['fix']+=center(ss['PendulumFrame'])*.035
out={'rows':rows,'moments':{k:[q.x,q.y,q.z]for k,q in mom.items()},'tests':[]}
(O/'measurements.json').write_text(json.dumps(out,indent=2))
for x,z in [(-36,-68),(-39,-68),(-42,-68),(-45,-65),(-40,-65)]:
 cup=Part.makeCylinder(11.4,31,V(x,-25,z),V(0,1,0)).cut(Part.makeCylinder(9.9,30,V(x,-25.1,z),V(0,1,0)))
 sh={'cup':cup,**ss};pairs=[('cup',n)for n in sorted(ss)];rr=check_pairs(sh,pairs,workers=4)
 out['tests'].append({'x':x,'z':z,'contacts':[{'part':b,'volume':v.volume}for(a,b),v in zip(pairs,rr)if v.volume>1e-5],'all_volumes':[v.volume for v in rr]})
 (O/'measurements.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out['moments']),flush=True)
