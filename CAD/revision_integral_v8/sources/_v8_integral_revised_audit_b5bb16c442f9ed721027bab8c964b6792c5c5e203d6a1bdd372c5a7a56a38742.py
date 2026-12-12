"""Fresh corrected-native gates plus strict subtractive drive-clearance transfer."""
import os,json,hashlib,zipfile,xml.etree.ElementTree as E,math
from pathlib import Path
R=Path(__file__).resolve().parent;source=(R/'_v8_integral_audit.py').read_text()
# Fail a required batch immediately; a diagnostic process exit alone never
# establishes readiness. Keep every signed raw row and the failing result.
source=source.replace("write();print('INTEGRAL_BATCH',name,len(pairs),'hits',len(hits),flush=True)","write();print('INTEGRAL_BATCH',name,len(pairs),'hits',len(hits),flush=True)\n if hits:raise RuntimeError('Required batch failed: '+name)")
namespace={'__file__':str(R/'_v8_integral_audit.py'),'__name__':'__main__'}
current=source[:source.index('# New fixed frame versus unchanged drive rotors')]
exec(compile(current,str(R/'_v8_integral_audit.py'),'exec'),namespace)
d=namespace['d'];r=namespace['r'];p=namespace['p'];b=namespace['b'];A=namespace['A'];V=namespace['V'];frame=namespace['frame'];batch=namespace['batch'];ss=namespace['ss'];write=namespace['write'];O=namespace['O']
assert not r['unresolved']and all(q['passed']for q in r['batches'].values())
history=R/'revision_integral_v8/history_pre_swept_relief';oldfile=history/'candidate/Ball_v8.FCStd';oldreport=history/'evidence/motion/integral_audit.json';prior=json.loads(oldreport.read_text());row=prior['batches']['changed_frame_vs_main_and_side_tooth_phases'];assert row['passed']and not row['hits']and row['pair_count']==233
assert prior['candidate_sha256']==hashlib.sha256(oldfile.read_bytes()).hexdigest()
def payloads(file):
 with zipfile.ZipFile(file)as z:
  xml=E.fromstring(z.read('Document.xml'));out={}
  for o in xml.findall('./ObjectData/Object'):
   shape=o.find("./Properties/Property[@name='Shape']/Part")
   if shape is not None and shape.get('file'):out[o.get('name')]=z.read(shape.get('file'))
  return out
oldpayload=payloads(oldfile);newpayload=payloads(namespace['src']);same={n:oldpayload[n]==newpayload[n]for n in namespace['physical']-{'PendulumFrame'}}
assert all(same.values()),'Pure-subtractive drive transfer requires every other physical part and pose unchanged.'
old=A.openDocument(str(oldfile));oldframe=old.PendulumFrame.Shape.copy();A.setActiveDocument(d.Name);tool=b.integral_ws_rear_swept_relief(p)
print('ACTUAL_SAVED_FRAME_SUBTRACTIVE_CERTIFICATE_START',flush=True)
added=frame.cut(oldframe,1e-8).Volume;outside=frame.common(tool).Volume;removed=oldframe.common(tool);volume_error=(oldframe.Volume-frame.Volume)-removed.Volume
core=namespace['Part'].makeCylinder(13.5,7,V(0,13,0),V(0,1,0));before=oldframe.common(core);after=frame.common(core);core_lost=before.cut(after,1e-8).Volume;core_added=after.cut(before,1e-8).Volume
outer=namespace['Part'].makeCylinder(25.5,.35,V(0,17.2,0),V(0,1,0));inner=namespace['Part'].makeCylinder(13.5,.75,V(0,17.,0),V(0,1,0));wing=outer.cut(inner).common(b.box(-30,30,17.1,17.6,-7,6));skin_after=frame.common(wing).Volume
proof={'prior_native_sha256':prior['candidate_sha256'],'candidate_sha256':r['candidate_sha256'],'prior_drive_report_sha256':hashlib.sha256(oldreport.read_bytes()).hexdigest(),'candidate_minus_prior_mm3':added,'remaining_relief_material_mm3':outside,'removed_mm3':removed.Volume,'removed_volume_consistency_error_mm3':volume_error,'existing_central_region_volume_before_mm3':before.Volume,'existing_central_region_volume_after_mm3':after.Volume,'central_region_lost_mm3':core_lost,'central_region_added_mm3':core_added,'central_region_radius_mm':13.5,'actual_journal_radius_mm':float(p.ws_stub_radius),'broad_web_Y_depth_mm':4.2,'former_wing_skin_remaining_mm3':skin_after,'OCC_fuzzy_tolerance_mm':1e-8,'other_physical_saved_BREP_identical':same}
assert all(math.isfinite(q)and-1e-6<=q<=1e-5 for q in(added,outside,core_lost,core_added,skin_after))and abs(volume_error)<.001,proof
r['saved_frame_pure_subtraction_certificate']=proof
row=dict(row);row.update(inherited_from_exact_prior_candidate=True,transfer='All prior zero Frame-clearance intersections remain zero because actual saved Frame is a strict material subset, all other physical BREP/poses identical. No positive captures or supports are transferred by this argument.')
r['batches']['changed_frame_vs_main_and_side_tooth_phases']=row;A.closeDocument(old.Name);A.setActiveDocument(d.Name);write()
# Actual affected battery, motor and fixed-sun captures are measured anew.
sh=dict(ss);pairs=[]
for name,blockers in [('Battery',['PendulumFrame']),('MainMotor',['PendulumFrame']),('SideMotorR',['PendulumFrame','GArmLidR']),('SideMotorL',['PendulumFrame','GArmLidL']),('GArmPlateR',['PendulumFrame','GWSRetainerClip','BatteryCase'])]:
 keyb=name+'ActualRetention';sh[keyb]=namespace['Part'].makeCompound([ss[n]for n in blockers])
 for ax in range(3):
  for sg in(-1,1):
   q=ss[name].copy();dv=[0.,0.,0.];dv[ax]=sg*1.;q.translate(V(*dv));key=f'{name}actualCapture{ax}:{sg}';sh[key]=q;pairs.append((key,keyb))
batch('revised_actual_battery_motor_and_fixed_sun_captures',sh,pairs,True)
hook=b.integral_ws_top_latches(p).common(b.box(-30,30,17.2,19.4,-30,30));missing=hook.cut(tool,1e-8).Volume;assert-1e-6<=missing<=1e-5
sh={'PendulumFrame':frame};pairs=[]
for angle in[-90+1.5*i for i in range(121)]:
 q=hook.copy();q.rotate(V(),V(0,1,0),-angle);key='rearHook'+str(angle);sh[key]=q;pairs.append((key,'PendulumFrame'))
batch('actual_rear_hooks_121poses_and_halfsteps',sh,pairs)
r['continuous_rear_hook_annular_coverage']={'nominal_rear_hook_outside_annular_tool_mm3':missing,'radial_min_mm':math.hypot(12.2,7.5),'radial_max_mm':math.hypot(19.8,14.35),'relief_radii_mm':[13.5,25.5],'relief_Y_mm':[17.2,19.4],'proof':'Radius is invariant under every continuous rotation aboutY. Entire nominal rear-hook material lies within the axisymmetric annular opening. The central preserved region contains the existing journal/bridge, not a solid13.5mm-radius disc. Release is on the bench with WS module off journal.'}
r['revised_audit_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();r['ready']=not r['unresolved']and all(q['passed']for q in r['batches'].values());write();print('CORRECTED_INTEGRAL_AUDIT_READY',r['ready'],flush=True)
