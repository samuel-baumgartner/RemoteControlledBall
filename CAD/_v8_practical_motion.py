"""Continuous conservative new-material sweeps plus prior exact-clearance transfer."""
import os,sys,json,math,hashlib,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();src=R/'revision_practical_v8/candidate/Ball_v8.FCStd';meta=json.loads(src.with_name('practical_build.json').read_text());assert sha(src)==meta['candidate_sha256']and sha(b.__file__)==meta['generator_sha256'];d=A.openDocument(str(src));p=b.P(d.Params);m=d.Motion
oldfile=R/'revision_integral_v8/candidate/Ball_v8.FCStd';old=A.openDocument(str(oldfile));A.setActiveDocument(d.Name)
def world(doc,n):
 o=doc.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
ct={}
for node in ast.parse((R/'_v8_practical.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(node.value))
physical=ct['PRINTED']|ct['HARDWARE'];ss={n:world(d,n)for n in physical};oshs={n:world(old,n)for n in physical};r={'ready':False,'candidate_sha256':sha(src),'generator_sha256':sha(b.__file__),'audit_sha256':sha(__file__),'prior_native_sha256':sha(oldfile),'batches':{},'containment':{},'delta':{},'unresolved':[]}
def write():(O/'practical_motion.json').write_text(json.dumps(r,indent=2))
def fail(k,e,t):r.update(exception=str(e));write();sys.__excepthook__(k,e,t)
sys.excepthook=fail;write()
def zero(v):return math.isfinite(v)and-1e-6<=v<=1e-5
def batch(name,sh,pairs):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.01];r['batches'][name]={'passed':not hits,'pair_count':len(pairs),'rows':rows,'hits':hits}
 if hits:r['unresolved'].append({'batch':name,'hit_count':len(hits)})
 write();print('PRACTICAL_MOTION_BATCH',name,len(pairs),'hits',len(hits),flush=True)
# Every old zero-clearance proof transfers through actual material subsets.
case_added=ss['BatteryCase'].cut(oshs['BatteryCase'],1e-8).Volume;r['delta']['cradle_added_mm3']=case_added;assert zero(case_added)
added=ss['PendulumFrame'].cut(oshs['PendulumFrame'],1e-8);removed=oshs['PendulumFrame'].cut(ss['PendulumFrame'],1e-8);r['delta'].update(frame_added_mm3=added.Volume,frame_removed_mm3=removed.Volume)
added.exportBrep(str(O/'actual_added_frame.brep'))
# Literal unchanged parts certify the inherited drivetrain and shell/bearing proofs.
changed={'PendulumFrame','BatteryCase','CapR','CapL','GArmPlateR','Battery'};assert all(meta['retained_geometry_equivalent'][n]for n in physical-changed)
prior=R/'revision_integral_v8/evidence/motion/integral_audit.json';pr=json.loads(prior.read_text());assert pr['ready']and not pr['unresolved']and pr['candidate_sha256']==sha(oldfile)and all(q['passed']and not q['hits']for q in pr['batches'].values())
r['prior_clearance_transfer']={'report_sha256':sha(prior),'all_prior_zero_clearances_retained_except_new_material_and_changed_parts':True,'case_is_actual_material_subset':True,'unmodified_drivetrain_native_geometry_certified':True,'positive_captures_not_transferred':True}
# Build an axisymmetric analytic envelope and prove it contains the complete
# actual BREP with an independent OCC subtraction. Rotation then cannot leave
# it at any angle. No sampled pose count is substituted for a continuous proof.
def radial_envelope(q,axis='y',center=V(),inner=False):
 bb=q.BoundBox;verts,_=q.tessellate(.025)
 if axis=='y':
  rmax=max(math.hypot(v.x-center.x,v.z-center.z)for v in verts)+.1;start=V(center.x,bb.YMin-.01,center.z);direction=V(0,1,0);length=bb.YLength+.02;line=Part.makeLine(V(center.x,bb.YMin-1,center.z),V(center.x,bb.YMax+1,center.z))
 else:
  rmax=max(math.hypot(v.y-center.y,v.z-center.z)for v in verts)+.1;start=V(bb.XMin-.01,center.y,center.z);direction=V(1,0,0);length=bb.XLength+.02;line=Part.makeLine(V(bb.XMin-1,center.y,center.z),V(bb.XMax+1,center.y,center.z))
 rmin=max(0.,q.distToShape(line)[0]-.1)if inner else 0.
 env=Part.makeCylinder(rmax,length,start,direction)
 if rmin>.001:env=env.cut(Part.makeCylinder(rmin,length+.2,start-direction*.1,direction))
 missing=q.cut(env,1e-8).Volume;assert zero(missing),(axis,missing)
 return env,{'axis':axis,'radii_mm':[rmin,rmax],'complete_actual_BREP_outside_mm3':missing,'tessellation_proposal_deflection_mm':.025,'independent_OCC_containment_tolerance_mm':1e-8,'radius_margin_mm':.1}
sh={'newFrameMaterial':added,'newSun':ss['GArmPlateR'],'newCapR':ss['CapR'],'newCapL':ss['CapL'],'Battery':ss['Battery']};pairs=[];ws={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL'}
from _v8_practical_envelopes import make_envelopes
envs,r['continuous_WS_enclosure']=make_envelopes(b,p,ss)
sh.update(envs)
for key in envs:pairs.extend((key,nm)for nm in('newFrameMaterial','newSun','newCapR','newCapL','Battery'))
batch('continuous_full_WS_all_new_material_and_changed_fixed_parts',sh,pairs)
# New frame additions and long cap leaves against every drive self phase.
sh={'newFrameMaterial':added,'CapR':ss['CapR'].cut(oshs['CapR'],1e-8),'CapL':ss['CapL'].cut(oshs['CapL'],1e-8)};pairs=[];mainc=A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0))
for n,c in[('MainGear',mainc)]+[(f'GArmPinion{s}',V(0,p.arm_axis_y,p.arm_axis_z))for s in('R','L')]+[(f'GArmGear{s}',V())for s in('R','L')]:
 q=ss[n];bb=q.BoundBox;cuts=[bb.XMin,bb.XMax]
 if n.startswith('GArmGear'):
  g=b.arm_gear_geom(p);sg=-1 if n.endswith('L')else 1
  cuts+= [sg*g[k]for k in('xg0','xg1','cap0','cap1')if bb.XMin<sg*g[k]<bb.XMax]
 cuts=sorted(set(cuts))
 for i,(xa,xb)in enumerate(zip(cuts,cuts[1:])):
  if xb-xa<1e-7:continue
  piece=q.common(b.box(xa,xb,-120,120,-120,120))
  if piece.Volume<1e-7:continue
  key=n+'EveryPhaseBand'+str(i);sh[key],r['containment'][key]=radial_envelope(piece,'x',c,True);pairs.extend((key,nm)for nm in('newFrameMaterial','CapR','CapL'))
batch('continuous_main_side_pinion_and_ring_every_phase',sh,pairs)
# Relative shell clock: rotate the complete new fixed parts oppositely into
# envelopes about the shell X axis, then check actual reused shell geometry.
sh={'ShellRightJ':ss['ShellRightJ'],'ShellLeftJ':ss['ShellLeftJ']};pairs=[]
for n in('CapR','CapL','GArmPlateR'):
 q=ss[n].cut(oshs[n],1e-8)
 if q.Volume<1e-7:continue
 key=n+'allRelativeShellClocks';sh[key],r['containment'][key]=radial_envelope(q,'x',inner=True);pairs.extend((key,s)for s in('ShellRightJ','ShellLeftJ'))
# Split added frame by axial X bands before revolving, so unrelated new bay,
# winding and cap-root material never creates a giant bounding cylinder.
bb=added.BoundBox;cuts=sorted(set([bb.XMin,bb.XMax]+[v for v in(-79.,-54.,-34.,-15.,0.,15.,34.,54.,79.)if bb.XMin<v<bb.XMax]))
for i,(xa,xb)in enumerate(zip(cuts,cuts[1:])):
 q=added.common(b.box(xa,xb,-120,120,-120,120))
 if q.Volume<1e-7:continue
 key='frameAddedShellBand'+str(i);sh[key],r['containment'][key]=radial_envelope(q,'x',inner=True);pairs.extend((key,s)for s in('ShellRightJ','ShellLeftJ'))
batch('continuous_shell_clock_all_new_fixed_material',sh,pairs)
# Continuous annular rear-hook clearance and original journal remain explicit.
tool=b.integral_ws_rear_swept_relief(p);r['rear_annular_relief']={'actual_Frame_remaining_mm3':ss['PendulumFrame'].common(tool).Volume,'radii_mm':[13.5,25.5],'Y_mm':[17.2,19.4],'broad_web_depth_mm':4.2};assert zero(r['rear_annular_relief']['actual_Frame_remaining_mm3'])
r['ready']=not r['unresolved']and all(q['passed']for q in r['batches'].values());write();print('PRACTICAL_CONTINUOUS_MOTION_READY',r['ready'],flush=True)
