"""Preserve actual winding bodies/roots after the changed Frame recompute."""
import os,sys,json,hashlib,math
from pathlib import Path
import FreeCAD as A
import ballgen8_integral as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
src=R/'revision_integral_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);sh={'frame':d.PendulumFrame.Shape.copy()};pairs=[];records=[]
for name,q in zip(('R','L','Main'),b.simple_winder_parts(p)):
 x,y0,y1,floor=b.sf_winder_specs(p)[name];work=q.common(b.box(x-6,x+6,y0-6,y1+6,floor-.09,floor+8.1));holder=d.getObject('HolderCylL'if name=='L'else'HolderCylR').Shape;root=q.common(holder);sh[name]=work;sh[name+'Root']=root;pairs.extend([(name,'frame'),(name+'Root','frame')]);records.append({'name':name,'desired_working_volume_mm3':work.Volume,'root_volume_mm3':root.Volume})
rr=check_pairs(sh,pairs,workers=2)
for i,row in enumerate(records):row.update(missing_working_material_mm3=row['desired_working_volume_mm3']-rr[2*i].volume,retained_root_overlap_mm3=rr[2*i+1].volume)
# New bottom saddle is axially beyond side winders; new roof tongues remain
# radially below the winding band even throughout full rotation aboutY.
g=b.ws_geom(p);tongue=b.integral_ws_top_latches(p).BoundBox;saddle=b.integral_ws_saddle(p).BoundBox;radius=math.hypot(max(abs(tongue.XMin),abs(tongue.XMax)),max(abs(tongue.ZMin),abs(tongue.ZMax)));wire_outer=3.25+2+p.raceway_clearance
gaps={'top_tongues_to_side_wound_wire_Z_all_angles':44.5+.2-radius,'lower_saddle_to_side_wound_wire_Y':saddle.YMin-(26.75+wire_outer),'all_new_material_to_main_wound_wire_Y':min(tongue.YMin,saddle.YMin)-(p.main_winder_y1+wire_outer)}
r={'ready':all(-1e-6<=q['missing_working_material_mm3']<.01 and q['retained_root_overlap_mm3']>.01 for q in records)and min(gaps.values())>.1,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'records':records,'new_material_vs_wound_cable_clearance_bounds_mm':gaps,'scope':'Each full working bobbin/lip and actual holder root retained in saved Frame. Prior winding entry paths unchanged; new WS material has axial or full-angle radial separation from those fixed wound-cable bands.'}
(O/'integral_winders.json').write_text(json.dumps(r,indent=2));print('INTEGRAL_WINDERS',r['ready'],flush=True)
