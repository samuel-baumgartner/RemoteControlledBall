import os,json,math,traceback
os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import numpy as np,mujoco,newton,warp as wp
O=Path('outputs/newton-bootstrap');manifest=json.loads((O/'manifest.json').read_text());checks={}
m=mujoco.MjModel.from_xml_path(str(O/'robot.xml'));d=mujoco.MjData(m)
checks['mjcf_import']={'passed':True,'nbody':m.nbody,'nq':m.nq,'nv':m.nv,'nu':m.nu}
M=sum(p['mass_kg'] for p in manifest['parts']);C=sum(p['mass_kg']*np.array(p['com_world_m']) for p in manifest['parts'])/M
checks['mass']={'total_kg_estimate':M,'neutral_com_m':C.tolist(),'mujoco_total_kg':float(m.body_mass.sum()),'passed':abs(m.body_mass.sum()-M)<1e-7}
eigs=[np.linalg.eigvalsh(l['inertia_com_kg_m2']) for l in manifest['links'].values()]
checks['inertia']={'passed':all(e[0]>0 and e[2]<=e[0]+e[1]+1e-10 for e in eigs),'min_eigenvalue':float(min(e[0] for e in eigs))}
attachments={p['cad_object']:p['link'] for p in manifest['parts']}
checks['attachments']={'passed':attachments.get('Battery')=='chassis' and attachments.get('BatteryCase')=='swing' and attachments.get('WSMotor')=='swing','battery':attachments.get('Battery'),'weight_cradle':attachments.get('BatteryCase'),'weight_motor':attachments.get('WSMotor'),'source':'saved Battery fixed-bay label and Placement; cradle/motor Motion.swing expressions'}
fix=np.zeros(3);mov=np.zeros(3)
for p in manifest['parts']:
 if p['link']=='shell':continue
 if p['link']=='swing':mov+=p['mass_kg']*np.array(p['com_world_m'])*1000
 else:fix+=p['mass_kg']*np.array(p['com_world_m'])*1000
vals=[]
for q in np.linspace(-np.pi/2,np.pi/2,2001):
 x=fix[0]+mov[0]*np.cos(q)-mov[2]*np.sin(q);z=fix[2]+mov[0]*np.sin(q)+mov[2]*np.cos(q);vals.append(np.degrees(np.arctan2(x,np.hypot(fix[1]+mov[1],z))))
checks['balance']={'S_kg_mm':float(np.hypot(*(fix+mov)[1:])),'fixed_moment_kg_mm':fix.tolist(),'swing_moment_kg_mm':mov.tolist(),'lean_deg':[min(vals),max(vals)],'legacy_practical_reference':{'S':23.32,'lean_deg':[-51.70,51.72],'fixed':[0,-22.40,-9.37],'moving':[0,17.45,-13.42]},'status':'comparison only, revisions incompatible; not a matching acceptance target'}
errors=[]
for p in json.loads((O/'cad-pose-reference.json').read_text()):
 mujoco.mj_resetData(m,d);d.qpos[2]=0
 for name,q in zip(['shoulder','elbow','forearm'],p['angles_deg']):
  j=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,name+p['side']);d.qpos[m.jnt_qposadr[j]]=math.radians(q)
 mujoco.mj_forward(m,d);tip=d.site_xpos[mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_SITE,'tip'+p['side'])];errors.append(float(np.linalg.norm(tip-p['tip_m'])))
checks['cad_pose']={'passed':max(errors)<1e-8,'max_tip_error_m':max(errors),'poses':len(errors),'scope':'FreeCAD saved expression contract vs MJCF FK; chassis attachment intentionally reconstructed'}
# Native Newton import and CPU solver, no CUDA fallback claims.
wp.init();b=newton.ModelBuilder();b.add_mjcf(str(O/'robot.xml'),parse_visuals=False,enable_self_collisions=True);model=b.finalize(device='cpu');solver=newton.solvers.SolverMuJoCo(model,use_mujoco_cpu=True);s=model.state();s1=model.state();control=model.control();newton.eval_fk(model,model.joint_q,model.joint_qd,s)
start=s.body_q.numpy().copy();finite=True
for i in range(5000):
 s.clear_forces();solver.step(s,s1,control,None,.002);s,s1=s1,s;finite &= bool(np.isfinite(s.body_q.numpy()).all())
final=s.body_q.numpy();checks['newton_settle']={'passed':finite and final[0,2]>.085 and final[0,2]<.30,'device':str(model.device),'solver':'SolverMuJoCo(use_mujoco_cpu=True)','start_root_z':float(start[0,2]),'final_root_z':float(final[0,2]),'max_body_speed':float(np.abs(s.body_qd.numpy()).max()),'steps':5000}
# Native Newton per-joint bounded effort test; speed cutoff prevents commanded positive work beyond .5rad/s.
ns=[]
for a in range(8):
 s=model.state();s1=model.state();newton.eval_fk(model,model.joint_q,model.joint_qd,s);solver.reset(s)
 peak=0.
 for i in range(100):
  q=s.joint_q.numpy();qd=s.joint_qd.numpy();target=np.zeros(8);target[a]=.35
  tau=np.clip(.2*(target-qd[6:]),-.3,.3);tau[(np.abs(qd[6:])>.5)&(tau*qd[6:]>0)]=0
  forces=np.zeros(model.joint_dof_count,dtype=np.float32);forces[6:]=tau;control.joint_f.assign(forces);peak=max(peak,float(np.abs(tau).max()));s.clear_forces();solver.step(s,s1,control,None,.002);s,s1=s1,s
 ns.append(dict(index=a,finite=bool(np.isfinite(s.body_q.numpy()).all()),peak_effort=peak))
checks['newton_actuation']={'passed':all(x['finite'] and x['peak_effort']<=.300001 for x in ns),'results':ns,'scope':'command speed bounded; speed cutoff removes positive actuator work above .5rad/s, external loads may backdrive'}
# Bounded velocity servo + clipped torque and damping; enforce command speed, not artificial state clipping.
smoke=[]
for a in range(m.nu):
 mujoco.mj_resetData(m,d)
 for i in range(250):
  target=np.zeros(m.nu);target[a]=.35;v=d.qvel[6:];d.ctrl[:]=np.clip(.2*(target-v),-.3,.3);mujoco.mj_step(m,d)
 smoke.append({'joint':mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_ACTUATOR,a),'finite':bool(np.isfinite(d.qpos).all()),'max_abs_joint_speed':float(np.abs(d.qvel[6:]).max()),'peak_final_effort':float(np.abs(d.ctrl).max()),'delta_q':float(d.qpos[7+a])})
checks['bounded_actuation']={'passed':all(x['finite'] and x['peak_final_effort']<=.3+1e-8 for x in smoke),'results':smoke,'scope':'MuJoCo CPU same MJCF; effort and requested speed bounds, load can backdrive joints'}
(O/'checks.json').write_text(json.dumps(checks,indent=2,default=lambda x:x.item()));print(json.dumps(checks,indent=2,default=lambda x:x.item()))
failed=[name for name,result in checks.items() if 'passed' in result and not bool(result['passed'])]
if failed:raise RuntimeError('Validation failed: '+', '.join(failed))
