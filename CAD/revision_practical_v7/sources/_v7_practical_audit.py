"""Persisted actual-material retention, assembly and affected-motion evidence."""
import os,sys,json,hashlib,itertools,math,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_practical_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
physical=set()
for node in ast.parse((R/'_v7_practical.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
sh={n:world(n)for n in physical};r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'batches':{},'actual_release_states':[],'retention_basis':'User tested stepper press fit is enough. All stepper shafts and pinion bores/teeth/hubs unchanged. No pinion thrust clips.'}
def write():(O/'practical_audit.json').write_text(json.dumps(r,indent=2))
def fail(k,e,t):r.update(exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=fail;write()
def batch(label,pairs,positive=False,tol=.01):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']<.001]if positive else[q for q in rows if q['volume']>tol]
 r['batches'][label]={'complete':len(rows)==len(pairs),'count':len(rows),'positive_contact_required':positive,'rows':rows,'hits':hits};write();print(label,len(rows),'HITS',hits[:8],flush=True)
# Verify the material of each unchanged pinion and metal shaft, independent
# of mesh reuse. Only numerical BREP serialization noise is ignored.
old=A.openDocument(str(R/'revision_integral_v7/candidate/Ball_v7.FCStd'))
r['unchanged_geometry']={}
for n in('MainGear','WSGearPrint','GArmPinionR','GArmPinionL','MainMotor','WSMotor','SideMotorR','SideMotorL','ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL'):
 a=old.getObject(n).Shape;bb=d.getObject(n).Shape;removed=a.cut(bb).Volume;added=bb.cut(a).Volume;r['unchanged_geometry'][n]={'removed_mm3':removed,'added_mm3':added};assert abs(removed)<1e-5 and abs(added)<1e-5,(n,removed,added)
# Fork deletions may only remove material; pinion geometry is untouched.
r['monotonic_fork_removals']={}
for n in('BatteryCase','GArmLidR','GArmLidL'):
 a=old.getObject(n).Shape;bb=d.getObject(n).Shape;added=bb.cut(a).Volume;removed=a.cut(bb).Volume;r['monotonic_fork_removals'][n]={'removed_mm3':removed,'added_mm3':added};assert abs(added)<1e-5 and removed>1.,(n,added,removed)
write()
# Deform actual saved front leaf material about its rooted top plane. This
# is an invertible volume-preserving shear, not removal of a blocking catch.
def sun_release(delta):
 q=sh['GArmPlateR'].copy();end=b.ws_geom(p)['gy1'];root=11.95
 for sign in(-1,1):
  reg=b.box(.001,4.3,end+3.099,end+5.101,-1.201,root)if sign>0 else b.box(-4.3,-.001,end+3.099,end+5.101,-1.201,root)
  mat=q.common(reg);fixed=q.cut(mat);M=A.Matrix();k=-sign*delta/(root+1.2);M.A13=k;M.A14=-k*root;q=fixed.fuse(mat.transformGeometry(M))
 assert q.isValid()and len(q.Solids)==1 and abs(q.Volume-sh['GArmPlateR'].Volume)<.02,('sun release',delta,q.Volume-sh['GArmPlateR'].Volume,len(q.Solids))
 r['actual_release_states'].append({'part':'GArmPlateR','release_mm':delta,'valid':q.isValid(),'solids':len(q.Solids),'volume_delta_mm3':q.Volume-sh['GArmPlateR'].Volume});return q
for rel in(0.,.2,.4,.6,.8):sh['sun_release'+str(rel)]=sun_release(rel)
batch('sun_release_seated',[(n,'PendulumFrame')for n in sh if n.startswith('sun_release')])
pairs=[]
for dist in(0.,.1,.2,.4,.6,.8,1.,1.3,1.7,2.,3.,4.,5.,6.,7.,8.,10.,15.,25.,40.):
 n='sun_entry'+str(dist);q=sh['sun_release0.8'].copy();q.translate(V(0,dist,0));sh[n]=q
 for other in physical-{'GArmPlateR','ShellRightJ','ShellLeftJ'}:pairs.append((n,other))
batch('sun_actual_released_axial_entry',pairs)
pairs=[]
for sign in(-1,1):
 n='sun_catch'+str(sign);q=sh['GArmPlateR'].copy();q.translate(V(0,sign*1.3,0));sh[n]=q;pairs.append((n,'PendulumFrame'))
batch('sun_retained_both_axial_directions',pairs,True)
# Cap release from actual saved material. Two7mm-wide fingers each have a
# 20mm free span and2mm bending stock. Outer tips lift1.2mm; computed strain
# estimate0.9% is a prototype requirement, not a fatigue certification.
def cap_release(side,delta):
 q=sh['Cap'+side].copy();sx=1 if side=='R'else -1
 if sx<0:q=q.mirror(V(),V(1,0,0))
 he=b.holder_end(p);root=20.1
 for y,z in b.cap_mount_points(p):
  angle=math.degrees(math.atan2(z,y));q.translate(V(0,-y,-z));q.rotate(V(),V(1,0,0),-angle)
  mat=q.common(b.box(he-6.01,he+1.21,3.3,6.31,-.001,root));fixed=q.cut(mat);M=A.Matrix();M.A23=-delta/root;M.A24=delta;q=fixed.fuse(mat.transformGeometry(M));q.rotate(V(),V(1,0,0),angle);q.translate(V(0,y,z))
 if sx<0:q=q.mirror(V(),V(1,0,0))
 assert q.isValid()and len(q.Solids)==1 and abs(q.Volume-sh['Cap'+side].Volume)<.03,('cap release',side,delta,q.Volume-sh['Cap'+side].Volume,len(q.Solids))
 r['actual_release_states'].append({'part':'Cap'+side,'release_mm':delta,'valid':q.isValid(),'solids':len(q.Solids),'volume_delta_mm3':q.Volume-sh['Cap'+side].Volume});return q
pairs=[]
for side in('R','L'):
 for rel in(0.,.3,.6,.9,1.2):
  n='cap_release'+side+str(rel);sh[n]=cap_release(side,rel)
  for other in physical-{'Cap'+side,'ShellRightJ','ShellLeftJ'}:pairs.append((n,other))
batch('caps_actual_rooted_release_after_shell_removal',pairs)
pairs=[]
for side in('R','L'):
 sx=1 if side=='R'else -1
 absent={'ShellRightJ','ShellLeftJ','GSideExt'+side,'GArm'+side,'GArmSpacer'+side,'PoleBearing'+side,'GPoleAdapter'+side,'Cap'+side}
 for dist in(0.,.1,.2,.4,.6,.8,1.,1.4,2.,3.,5.,8.,12.,20.,35.,60.):
  n='cap_entry'+side+str(dist);q=sh['cap_release'+side+'1.2'].copy();q.translate(V(sx*dist,0,0));sh[n]=q
  for other in physical-absent:pairs.append((n,other))
batch('caps_released_axial_entry_service_order',pairs)
pairs=[]
for side in('R','L'):
 for sign in(-1,1):
  n='cap_capture'+side+str(sign);q=sh['Cap'+side].copy();q.translate(V((1 if side=='R'else -1)*sign*.65,0,0));sh[n]=q;pairs.append((n,'PendulumFrame'))
batch('caps_axial_capture',pairs,True)
# Retained bench route is now more open after removing the cradle fork.
pairs=[]
for dist in(0.,.2,.5,1.,2.,4.,8.,16.,32.,60.):
 n='bench_ws_pinion'+str(dist);sh[n]=sh['WSGearPrint'].copy();sh[n].translate(V(0,0,-dist));pairs.append((n,'BatteryCase'))
for dist in(0.,.2,.5,1.,2.,4.,8.,16.,32.,60.,90.):
 n='bench_ws_motor'+str(dist);sh[n]=sh['WSMotor'].copy();sh[n].translate(V(0,-dist,0))
 for other in('BatteryCase','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'):pairs.append((n,other))
batch('WS_bench_pinion_then_motor_stock_entry',pairs)
ws={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'}
external={'ShellRightJ','ShellLeftJ','GArmR','GArmL','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}
pairs=[]
for dist in(0.,.2,.5,1.,2.,4.,8.,16.,32.,60.,90.):
 for stock in ws:
  n='loaded_WS_entry'+stock+str(dist);sh[n]=sh[stock].copy();sh[n].translate(V(0,dist,0))
  for other in physical-ws-external-{'GArmPlateR','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((n,other))
batch('whole_loaded_WS_module_onto_unchanged_stub',pairs)
# New material is stationary: check every WS moving object against the new
# sun and caps over its actual complete±90degree travel. Side motion remains
# inherited when its entire axial span is disjoint from all changed material.
moving=('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1');pairs=[]
for angle in range(-90,91,3):
 for name in moving:
  n='motion'+name+str(angle);q=sh[name].copy()
  if name=='WSGearPrint':q.rotate(V(0,0,-b.ws_geom(p)['d']),V(0,1,0),-angle*p.ws_sun_teeth/p.ws_gear_teeth)
  sh[n]=b.ry(q,angle)
  for other in('GArmPlateR','CapR','CapL','PendulumFrame'):pairs.append((n,other))
batch('affected_WS_full_swing',pairs)
batch('all_physical_static',list(itertools.combinations(sorted(physical),2)))
r['strain_estimates']={'cap':{'thickness_mm':2.,'free_length_mm':20.,'tip_release_mm':1.2,'outer_fibre_fraction':1.5*2*1.2/20**2},'sun':{'thickness_mm':2.,'free_length_mm':13.15,'tip_release_mm':.8,'outer_fibre_fraction':1.5*2*.8/13.15**2},'scope':'Small-deflection estimates only; physical force and fatigue require prototype.'}
r['ready']=all(q['complete']and not q['hits']for q in r['batches'].values());write();print('PRACTICAL_READY',r['ready'],flush=True)
