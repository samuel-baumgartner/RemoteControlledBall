"""Read saved BRep only; never recompute or save input. Intended hierarchy, not buggy CAD groups."""
import os,sys,json,hashlib,math
from pathlib import Path
sys.path.insert(0,os.environ['PYTHONHOME']+'/lib')
import FreeCAD as A, Part
import numpy as np
O=Path('outputs/newton-bootstrap'); (O/'meshes').mkdir(exist_ok=True)
d=A.openDocument(str(O/'input/Ball_v8_spatial_elbows.FCStd')); k=json.loads((O/'input/kinematics.json').read_text())
links={n:dict(parent=p,origin=o,axis=ax,limits=lim,parts=[]) for n,p,o,ax,lim in [('shell',None,[0,0,0],None,None),('chassis','shell',[0,0,0],[1,0,0],None),('swing','chassis',[0,0,0],[0,-1,0],[-90,90])]}
for s in 'RL':
 for n,p,o,ax,lim in [('shoulder'+s,'chassis',[0,0,0],[1,0,0],[-90,90]),('elbow'+s,'shoulder'+s,k['Joint1Pivot'+s],k['Joint1Axis'+s],[0,50]),('forearm'+s,'elbow'+s,k['Joint2Pivot'+s],k['Joint2Axis'+s],[-35,35])]:links[n]=dict(parent=p,origin=o,axis=ax,limits=lim,parts=[])
names=set(json.loads(Path('outputs/spatial-elbow/visible.json').read_text()))
for s in 'RL':names.update(k['names'][s].values())
# Choose final components only, never App::Part compounds or Boolean dependencies.
parts=[];excluded=[]
for n in sorted(names):
 o=d.getObject(n)
 if not o or not hasattr(o,'Shape') or o.Shape.Volume<.01:excluded.append(n);continue
 shape=o.Shape.copy();shape.Placement=o.getGlobalPlacement()
 link='chassis'
 if n.startswith(('Shell','PoleBearing','GPoleAdapter')):link='shell'
 # The named BatteryCase is a swinging weight cradle; the actual battery is
 # explicitly fixed in a separate chassis bay in this revision (saved label
 # and Placement both confirm this). Do not reuse the V2 moving-battery layout.
 if n in ['BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL']:link='swing'
 for s in 'RL':
  if n in ['GArm'+s,'GArmGear'+s,'GSideExt'+s,'GOutputSpacer'+s,'Compact_pin1_'+s,'Compact_clamp_'+s,'Compact_retainer1_'+s]:link='shoulder'+s
  if n in k['ElbowParts'+s]:link='elbow'+s
  if n in k['ForearmParts'+s]:link='forearm'+s
 # GElbow compounds contain two motor assemblies each. Keep their separate solids once.
 for i,z in enumerate(shape.Solids):
  v=z.Volume;c=np.array(list(z.CenterOfMass))/1000
  # All below are estimates, NEVER measurements. Replace with supplied audit overrides when available.
  rule='provisional PLA solid density 1240 kg/m3 (no slicer correction)';mass=v*1.24e-6
  if n in ['MainMotor','SideMotorR','SideMotorL','WSMotor'] or n.startswith('GElbow') and v>50000:
   mass=.22;rule='parent supplied legacy MOTOR_KG=.22; each complete motor representation once'
  elif n=='GCoins':mass=.0022;rule='provisional 2.2 g per CAD 19.15mm coin; denomination unconfirmed'
  elif n=='Battery':mass=.10;rule='placeholder 100g battery; bench mass missing'
  elif n.startswith(('Compact_pin','Compact_clip','Compact_clamp','Compact_retainer')) or n.startswith('PoleBearing'):
   mass=v*7.85e-6;rule='provisional steel 7850 kg/m3'
  elif n.startswith('GCncShield'):mass=v*2.70e-6;rule='provisional aluminum 2700 kg/m3; stock material unconfirmed'
  elif n.startswith('GBoard') or n.startswith('GSwitch') or n=='GXT60':mass=v*1.8e-6;rule='provisional composite 1800 kg/m3'
  # Prefer current audit's legacy BOM rules over initial generic placeholders.
  audit='incoming/CAD/tools/verify_simple_balance.py'
  if rule.startswith('provisional PLA'):
   rho=.553 if n=='PendulumFrame' else .92 if n=='BatteryCase' else .734 if n.startswith('Cap') else .9 if 'Pinion' in n else .85
   mass=v*rho*1e-6;rule=f'{audit}: inherited effective printed density {rho} g/cm3; estimate'
  hardware={'MainMotor':.280,'SideMotorR':.280,'SideMotorL':.280,'WSMotor':.280,'Battery':.080,'GBoard_steck':.013,'GBoard_stepdown':.015,'GSwitchA':.001,'GSwitchB':.001,'GXT60':.015,'PoleBearingR':.012,'PoleBearingL':.012,'GCncShield1':.040,'GCncShield2':.040}
  if n in hardware:mass=hardware[n];rule=f'{audit}: legacy hardware BOM estimate (CNC shields .040 each inherited from GBoard_cnc)'
  if n=='GCoins':mass=.003;rule='incoming/CAD/tools/audit_mass.py: 3g per actual CAD coin solid, estimate'
  if n.startswith('Shell'):
   sliced=json.loads((O/'incoming/sim/sliced_masses.json').read_text());mass=sliced['shell_right' if n=='ShellRightJ' else 'shell_left']/1000;rule='incoming/sim/sliced_masses.json legacy v2 sliced PETG absolute shell mass; geometry revision mismatch possible'
  I=z.MatrixOfInertia
  inertia=np.array([[getattr(I,'A%d%d'%(a,b)) for b in range(1,4)] for a in range(1,4)])*mass/v*1e-6
  origin=np.array(links[link]['origin'])/1000
  ident=n+'_'+str(i); verts,faces=z.tessellate(.65)
  path=O/'meshes'/(ident+'.obj')
  with path.open('w') as f:
   for a in verts:f.write('v %.9g %.9g %.9g\n'%tuple(np.array(list(a))/1000-origin))
   for a in faces:f.write('f %d %d %d\n'%tuple(x+1 for x in a))
  p=dict(name=ident,cad_object=n,solid=i,link=link,volume_m3=v*1e-9,mass_kg=mass,com_world_m=c.tolist(),com_link_m=(c-origin).tolist(),inertia_com_kg_m2=inertia.tolist(),mass_source=rule,mesh='meshes/'+ident+'.obj')
  parts.append(p);links[link]['parts'].append(ident)
for name,l in links.items():
 pp=[p for p in parts if p['link']==name];m=sum(p['mass_kg'] for p in pp);c=sum(p['mass_kg']*np.array(p['com_link_m']) for p in pp)/m
 I=np.zeros((3,3))
 for p in pp:
  r=np.array(p['com_link_m'])-c;I+=np.array(p['inertia_com_kg_m2'])+p['mass_kg']*(np.dot(r,r)*np.eye(3)-np.outer(r,r))
 l.update(mass_kg=m,com_link_m=c.tolist(),inertia_com_kg_m2=I.tolist())
manifest=dict(cad_sha256=hashlib.sha256((O/'input/Ball_v8_spatial_elbows.FCStd').read_bytes()).hexdigest(),units='metres kilograms radians',hierarchy='intended independent reconstruction; CAD group attachment defect bypassed',parts=parts,links=links,excluded_tiny_or_missing=excluded,limitations=['All masses estimates with per-part source attribution; no current bench audit','GElbow motor solids each counted once, small internal transmission solids lumped to chassis; rotor and gearing dynamics omitted','Battery fixed to chassis per saved label and Placement; BatteryCase is the separately swinging weight cradle','No internal contacts; shell analytic external sphere only; arm capsules approximate contact','Ideal elbow actuation UNVALIDATED; limits geometry only; torque/speed placeholders'])
(O/'manifest.json').write_text(json.dumps(manifest,indent=2))
# CAD expression comparison without recompute: evaluate saved symbolic pivot contract at nonzero q.
proof=[]
for s in 'RL':
 h=A.Vector(*k['Joint1Pivot'+s]);j=A.Vector(*k['Joint2Pivot'+s]);ax=A.Vector(*k['Joint1Axis'+s]);tip=A.Vector(*k['TipPoint'+s])
 def rt(c,axis,q):return A.Placement(c,A.Rotation(axis,q))*A.Placement(-c,A.Rotation())
 for shoulder,q,f in [(0,50,0),(23,40,-25),(-30,15,20)]:
  x=(rt(A.Vector(),A.Vector(1,0,0),shoulder)*rt(h,ax,q)*rt(j,A.Vector(1,0,0),f)).multVec(tip)
  proof.append(dict(side=s,angles_deg=[shoulder,q,f],tip_m=(np.array(list(x))/1000).tolist(),source='FreeCAD Placement pivot composition; independent MJCF forward check follows'))
(O/'cad-pose-reference.json').write_text(json.dumps(proof,indent=2))
print('exported',len(parts),'solids',sum(p['mass_kg'] for p in parts),'kg estimated')
