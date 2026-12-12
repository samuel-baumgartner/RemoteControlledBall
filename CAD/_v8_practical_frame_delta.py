"""Bounded signed Frame comparison outside all explicit practical change regions."""
import os,sys,json,hashlib,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);V=A.Vector;src=R/'revision_practical_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);old=A.openDocument(str(R/'revision_integral_v8/candidate/Ball_v8.FCStd'));A.setActiveDocument(d.Name);frame=d.PendulumFrame.Shape.copy();before=old.PendulumFrame.Shape.copy();regions=[]
def box_region(label,bb,pad=.1):
 q=b.box(bb.XMin-pad,bb.XMax+pad,bb.YMin-pad,bb.YMax+pad,bb.ZMin-pad,bb.ZMax+pad);regions.append((label,q))
for tag,doc in(('baseline',old),('candidate',d)):
 for i,solid in enumerate(doc.GCableRibs.Shape.Solids):box_region(tag+'_complete_spool_and_root_'+str(i),solid.BoundBox)
for name in('GMainForkReceiver','GSidePinionForkR','GSidePinionForkL'):
 if old.getObject(name):box_region('removed_'+name,old.getObject(name).Shape.BoundBox)
he=b.holder_end(p)
for sg in(-1,1):
 xa,xb=sorted((sg*(he-21.0),sg*(he+5.0)));outer=Part.makeCylinder(58.,xb-xa,V(xa,0,0),V(1,0,0));inner=Part.makeCylinder(27.,xb-xa+.2,V(xa-.1,0,0),V(1,0,0));regions.append(('long_cap_catches_and_receiver_rails_'+str(sg),outer.cut(inner)))
regions.append(('existing_battery_bay_mass_balance_relocation',b.box(-28.,25.,-23.,20.,-90.,8.3)))
regions.append(('only_narrow_printed_stub_tail_neck_and_head',b.box(-2.6,2.6,70.19,78.6,-2.6,2.6)))
r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(Path(b.__file__).read_bytes()).hexdigest(),'baseline_sha256':hashlib.sha256((R/'revision_integral_v8/candidate/Ball_v8.FCStd').read_bytes()).hexdigest(),'regions':[],'OCC_fuzzy_tolerance_mm':1e-8};a=frame.copy();q=before.copy()
def write():(O/'frame_delta.json').write_text(json.dumps(r,indent=2))
for name,mask in regions:
 a=a.cut(mask,1e-8);q=q.cut(mask,1e-8);r['regions'].append({'label':name,'bounds':str(mask.BoundBox),'mask_volume_mm3':mask.Volume,'candidate_outside_remaining_mm3':a.Volume,'baseline_outside_remaining_mm3':q.Volume});(O/'frame_delta.json').write_text(json.dumps(r,indent=2))
aq=a.cut(q,1e-8);lq=q.cut(a,1e-8);added=aq.Volume;lost=lq.Volume;aq.exportBrep(str(O/'outside_added.brep'));lq.exportBrep(str(O/'outside_lost.brep'));r['outside_added_bounds']=str(aq.BoundBox);r['battery_mask_top_explanation']='Measured shifted bay/tongue tip reachesZ8.2; initialZ8mask left0.0756566mm3 atX-10.2..-9.335,Y-.339...162,Z8..8.2. Final bounded bay mask extends only0.3mm toZ8.3.';r['outside_lost_bounds']=str(lq.BoundBox);r['outside_allowed_regions']={'candidate_added_mm3':added,'baseline_lost_mm3':lost,'threshold_mm3':.01,'candidate_valid':a.isValid(),'baseline_valid':q.isValid()}
core=Part.makeCylinder(13.5,57.29,V(0,13.,0),V(0,1,0));cb=before.common(core,1e-8);ca=frame.common(core,1e-8);r['original_journal_Dkey_and_central_load_root']={'radii_mm':[0,13.5],'Y_mm':[13.,70.29],'candidate_added_mm3':ca.cut(cb,1e-8).Volume,'baseline_lost_mm3':cb.cut(ca,1e-8).Volume,'baseline_volume_mm3':cb.Volume,'candidate_volume_mm3':ca.Volume}
r['protected_load_material']={}
for name,region in [('actual_journal',Part.makeCylinder(4.5,46.,V(0,18.5,0),V(0,1,0))),('unchanged_D_torque_key',Part.makeCylinder(3.75,5.79,V(0,64.5,0),V(0,1,0))),('broad_4p2mm_web',b.box(-12.,12.,13.,17.2,-3.,3.))]:
 cbp=before.common(region,1e-8);cap=frame.common(region,1e-8);r['protected_load_material'][name]={'baseline_mm3':cbp.Volume,'candidate_mm3':cap.Volume,'candidate_added_mm3':cap.cut(cbp,1e-8).Volume,'baseline_lost_mm3':cbp.cut(cap,1e-8).Volume}
r['original_journal_Dkey_and_central_load_root']['scope']='The broad13.5mm inspection cylinder includes relocated bay/lead-port material. Actual journal, Dkey and a broad4.2mm-deep central web are independently measured below; no solid13.5mm-radius disc is claimed.'
tool=b.integral_ws_rear_swept_relief(p);r['rear_hook_annular_opening']={'radii_mm':[13.5,25.5],'Y_mm':[17.2,19.4],'actual_remaining_mm3':frame.common(tool,1e-8).Volume,'broad_web_Y_depth_mm':4.2}
vals=[added,lost,r['rear_hook_annular_opening']['actual_remaining_mm3']]+[q[k]for q in r['protected_load_material'].values()for k in('candidate_added_mm3','baseline_lost_mm3')];r['ready']=a.isValid()and r['outside_allowed_regions']['baseline_valid']and all(math.isfinite(v)and-1e-6<=v<=.01 for v in vals);(O/'frame_delta.json').write_text(json.dumps(r,indent=2));print('FRAME_BOUNDED_DELTA',r['ready'],r['outside_allowed_regions'],r['original_journal_Dkey_and_central_load_root'],flush=True)
