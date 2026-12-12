"""Prove full rear-hook annular clearance and preserve the central WS load root."""
import os,sys,json,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_integral as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_integral_v8/history_pre_swept_relief/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);old=d.PendulumFrame.Shape.copy();tool=b.integral_ws_rear_swept_relief(p);new=old.cut(tool);removed=old.common(tool)
root=Part.makeCylinder(13.5,7,V(0,13.,0),V(0,1,0));before=old.common(root);after=new.common(root);mass=removed.Volume*.553/1e6;removed_COM=sum((q.CenterOfMass*q.Volume for q in removed.Solids),V())/removed.Volume
meta=json.loads((src.with_name('integral_build.json')).read_text());f=V(*meta['mass_balance']['moments_kg_mm']['fixed']);f-=removed_COM*mass
r={'ready':False,'Frame_valid':new.isValid(),'Frame_solids':len(new.Solids),'Frame_added_material_mm3':new.cut(old,1e-8).Volume,'Frame_removed_material_mm3':removed.Volume,'removed_COM_mm':list(removed_COM),'central_root_removed_material_mm3':before.cut(after,1e-8).Volume,'central_root_added_material_mm3':after.cut(before,1e-8).Volume,'predicted_fixed_x_kg_mm':f.x,'old_fixed_x_kg_mm':meta['mass_balance']['moments_kg_mm']['fixed'][0]}
wing_outer=Part.makeCylinder(25.5,.35,V(0,17.2,0),V(0,1,0));wing_inner=Part.makeCylinder(13.5,.75,V(0,17.,0),V(0,1,0));wing=wing_outer.cut(wing_inner).common(b.box(-30,30,17.1,17.6,-7.,6.))
r['former_wing_skins']={'before_mm3':old.common(wing).Volume,'after_mm3':new.common(wing).Volume,'broad_band_remaining_Y_depth_mm':4.2}
new.exportBrep(str(O/'swept_relief_frame.brep'));sh={'newFrame':new};pairs=[]
hook=b.integral_ws_top_latches(p).common(b.box(-30,30,17.55,19.4,-30,30));radial_min=math.hypot(12.2,7.5);radial_max=math.hypot(19.8,14.35);r['continuous_rear_hook_certificate']={'radial_min':radial_min,'radial_max':radial_max,'relief_inner_radius':13.5,'relief_outer_radius':25.5,'all_angles_annular_containment_mm3':hook.cut(tool,1e-8).Volume}
for angle in[-90+1.5*i for i in range(121)]:
 q=hook.copy();q.rotate(V(),V(0,1,0),-angle);key='hook'+str(angle);sh[key]=q;pairs.append((key,'newFrame'))
rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':q.volume}for(a,bb),q in zip(pairs,rr)];r['rows']=rows;r['ready']=r['Frame_valid']and r['Frame_solids']==1 and-1e-6<=r['Frame_added_material_mm3']<=1e-5 and-1e-6<=r['central_root_removed_material_mm3']<=1e-5 and-1e-6<=r['central_root_added_material_mm3']<=1e-5 and-1e-6<=r['continuous_rear_hook_certificate']['all_angles_annular_containment_mm3']<=1e-5 and r['former_wing_skins']['after_mm3']<.00001 and all(q['volume']<.001 for q in rows)
(O/'swept_relief_proto.json').write_text(json.dumps(r,indent=2));print('SWEPT_RELIEF_PROTO',r['ready'],r,flush=True)
