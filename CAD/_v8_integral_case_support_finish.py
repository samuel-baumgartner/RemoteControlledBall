"""Finish both actual top-pad approaches where a merged bbox sampled solid roof."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_integral
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_integral_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));case=d.BatteryCase.Shape.copy();prior=R/'revision_integral_v8/evidence/case_support_initial/integral_case_overhang_access.json';r=json.loads(prior.read_text());assert r['candidate_sha256']==hashlib.sha256(src.read_bytes()).hexdigest()
assert [q['index']for q in r['rows']if not q['ready']]==[6]
row=next(q for q in r['rows']if q['index']==6);sh={'case':case};pairs=[];targets=[]
for sign in(-1,1):
 point=V(sign*16.,22.3,-8.385);inside=case.isInside(point,1e-6,True);assert inside
 for z in(-8.385,-7.9):
  key=f'pad{sign}:{z}';origin=V(sign*16.,23.6,z);sh[key]=Part.makeCylinder(.65,40.,origin,V(0,0,1));pairs.append((key,'case'));targets.append({'key':key,'side':sign,'origin_mm':list(origin),'direction':[0,0,1],'length_mm':40.,'actual_pad_point_mm':list(point),'actual_pad_point_inside_native':inside,'feature':'Individual top-pad support below overhang; source-defined±16mm pad centers, open+Z roof approach'})
rr=check_pairs(sh,pairs,workers=2)
for target,vol in zip(targets,rr):target['native_common_mm3']=vol.volume
assert all(any(q['native_common_mm3']<.001 for q in targets if q['side']==side)for side in(-1,1))
row['candidates'].extend(targets);row['clear_routes'].extend(q for q in targets if q['native_common_mm3']<.001);row['ready']=True;row['merged_bbox_sampling_note']='The layer report merged the two separated±16mm roof-pad overhangs into one bounds box spanning central solid roof. Old center/quarter samples hit that unrelated roof. Both actual pad supports now have independently clear1.3mm+Z removal approaches; original failed paths are retained.'
r.update(ready=all(q['ready']for q in r['rows']),initial_report_sha256=hashlib.sha256(prior.read_bytes()).hexdigest(),completion_audit_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
(O/'integral_case_overhang_access.json').write_text(json.dumps(r,indent=2));print('BOTH_TOP_PAD_SUPPORT_APPROACHES',r['ready'],flush=True)
