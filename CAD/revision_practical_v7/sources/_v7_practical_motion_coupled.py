"""Exact preserved native pinion coupling, ordinary-pose proof and full sweep."""
import os,sys,json,math,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);B=R/'revision_practical_v7';sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=B/'candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
moving=('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1');fixed=('PendulumFrame','GArmPlateR','CapR','CapL');base={n:world(n)for n in moving+fixed};g=b.ws_geom(p);ratio=p.ws_sun_teeth/p.ws_gear_teeth
r={'ready':False,'candidate_sha256':sha(src),'generator_sha256':b._GENERATOR_REVISION,'ratio':ratio,'native_expression_chain':{n:[[str(a),str(bb)]for a,bb in d.getObject(n).ExpressionEngine]for n in('WSGearProfile','WSGearProfileBL','WSGearTeeth','WSGearBody','WSGearPrint','GWSHub','GWSBore','WSMotor')},'motion_controls':{n:str(getattr(d.Motion,n))for n in('swing','arm_angle_r','arm_angle_l','chassis_angle','shell_angle')},'transform':'Rigid local self rotation−swing*51/15 around existing shaft line(0,Y,−ws_depth), followed by existing global orbit rotation−swing aroundY. All saved pinion material preserved.','pose_verification':[]}
def write():(O/'practical_motion_coupled.json').write_text(json.dumps(r,indent=2))
def transformed(n,angle):
 q=base[n].copy()
 if n=='WSGearPrint':q.rotate(V(0,0,-g['d']),V(0,1,0),-angle*ratio)
 return b.ry(q,angle)
write();assert all(type(o.Proxy).__module__=='ballgen7_practical'for o in d.Objects if hasattr(o,'Kind')),'Require ordinary restored current proxy modules for pose verification'
for angle in(-90.,-45.,0.,45.,90.):
 d.Motion.swing=angle;d.recompute();actual=world('WSGearPrint');expected=transformed('WSGearPrint',angle);removed=actual.cut(expected).Volume;added=expected.cut(actual).Volume;bounds=lambda q:[q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax];err=max(abs(x-y)for x,y in zip(bounds(actual),bounds(expected)));row={'swing':angle,'actual_valid':actual.isValid(),'actual_solids':len(actual.Solids),'native_minus_rigid_mm3':removed,'rigid_minus_native_mm3':added,'bounds_error_mm':err,'native_profile_placement':str(d.WSGearProfile.Placement),'native_bore_placement':str(d.GWSBore.Shape.Placement)};r['pose_verification'].append(row);write();print('ORDINARY_NATIVE_COUPLED_POSE',row,flush=True);assert row['actual_valid']and row['actual_solids']==1 and abs(removed)<1e-4 and abs(added)<1e-4 and err<1e-5,row
 d.Motion.swing=0.;d.recompute()
sh=dict(base);pairs=[]
for angle in range(-90,91,3):
 for n in moving:
  key='coupled'+n+str(angle);sh[key]=transformed(n,angle)
  for other in fixed:pairs.append((key,other))
rr=check_pairs(sh,pairs,workers=2);rows=[dict(a=a,b=bb,volume=v.volume,bounds=v.bounds)for(a,bb),v in zip(pairs,rr)];r['batch']={'complete':len(rr)==len(pairs),'count':len(rr),'rows':rows,'hits':[q for q in rows if q['volume']>.01]};r['ready']=r['batch']['complete']and not r['batch']['hits'];write();assert r['ready'],r['batch']['hits']
raw=B/'evidence/practical_audit_uncoupled_raw.json';audit=json.loads(raw.read_text());assert audit['candidate_sha256']==r['candidate_sha256'];assert all(q['complete']and not q['hits']for n,q in audit['batches'].items()if n!='affected_WS_full_swing');audit['superseded_uncoupled_sweep']={'raw_report':'evidence/practical_audit_uncoupled_raw.json','sha256':sha(raw),'reason':'Earlier sweep omitted mandatory native51:15 pinion self-rotation; corrected against five ordinary recomputed native poses, without changing geometry.','failure_rows':len(audit['batches']['affected_WS_full_swing']['hits']),'replacement':'evidence/practical_motion_coupled.json'};audit['batches']['affected_WS_full_swing']=r['batch'];audit['ready']=all(q['complete']and not q['hits']for q in audit['batches'].values());audit['coupled_motion_proof_sha256']=sha(O/'practical_motion_coupled.json');(O/'practical_audit.json').write_text(json.dumps(audit,indent=2));print('COUPLED_MECHANICAL_COMPLETION',audit['ready'],flush=True)
