"""Bounded CPU policy-gradient plumbing test on native Newton SolverMuJoCo.
Actor sees accelerometer firmware approximation + command counts, never exact velocities.
"""
import os,json,math
os.environ['OMP_NUM_THREADS']='1'
import numpy as np,torch,newton,warp as wp,mujoco
from pathlib import Path
O=Path('outputs/newton-bootstrap');CFG=json.loads(Path('newton_setup/sensor_config.json').read_text());torch.set_num_threads(1)
class BallEnv:
 def __init__(self):
  b=newton.ModelBuilder();b.add_mjcf(str(O/'robot.xml'),parse_visuals=False,enable_self_collisions=True);self.m=b.finalize('cpu');self.solver=newton.solvers.SolverMuJoCo(self.m,use_mujoco_cpu=True);self.c=self.m.control();self.reset()
 def reset(self):
  self.s=self.m.state();self.t=self.m.state();newton.eval_fk(self.m,self.m.joint_q,self.m.joint_qd,self.s);self.solver.reset(self.s);self.counts=np.zeros(8);self.ema=np.zeros(2);self.hist=np.zeros((4,12));self.last_v=np.zeros(3);self.dlpf=np.array([0.,0.,9.81]);self.prev_angle=np.zeros(2);self.last_pos=np.zeros(3);self.first=True;self.steps=0;return self.hist.flatten().astype(np.float32)
 def step(self,a):
  # First two channels drive relative chassis X and swing -Y. Park remaining arm joints with bounded servo.
  a=np.clip(a,-1,1);vel=np.zeros(8);vel[:2]=a*.5;self.counts+=vel*.02;self.counts[1:]=np.clip(self.counts[1:],-np.pi/2,np.pi/2)
  for _ in range(10):
   q=self.s.joint_q.numpy();qd=self.s.joint_qd.numpy();tau=np.clip(1.0*(self.counts-q[7:])+.1*(vel-qd[6:]),-.3,.3);tau[(np.abs(qd[6:])>.5)&(tau*qd[6:]>0)]=0;force=np.zeros(self.m.joint_dof_count,dtype=np.float32);force[6:]=tau;self.c.joint_f.assign(force);self.s.clear_forces();self.solver.step(self.s,self.t,self.c,None,.002);self.s,self.t=self.t,self.s
  # Virtual accelerometer from chassis mount velocity: finite differenced specific force.
  # Mount translation included through v_point=v_com+omega cross (R*lever).
  bq=self.s.body_q.numpy();bv=self.s.body_qd.numpy();pose=bq[1];rot=np.array(wp.quat_to_matrix(wp.quat(*pose[3:]))).reshape(3,3)
  lever=np.array(CFG['imu_mount_position_chassis_m'])-self.m.body_com.numpy()[1];mount_v=bv[1,:3]+np.cross(bv[1,3:],rot@lever);acc=(mount_v-self.last_v)/.02 if not self.first else np.zeros(3);self.last_v=mount_v.copy();self.first=False
  mount_rot=np.array(wp.quat_to_matrix(wp.quat(*CFG['imu_mount_rotation_xyzw']))).reshape(3,3);specific=mount_rot.T@rot.T@(acc-np.array([0,0,-9.81]));self.dlpf+=(1-np.exp(-2*np.pi*CFG['mpu_dlpf_hz']*.02))*(specific-self.dlpf);ax,ay,az=self.dlpf
  angle=np.array([math.atan2(-ax,az)+math.radians(65),math.atan2(ay,abs(az))]);angle=(angle+np.pi)%(2*np.pi)-np.pi
  self.ema+=.2*((angle-self.ema+np.pi)%(2*np.pi)-np.pi);self.ema=(self.ema+np.pi)%(2*np.pi)-np.pi
  row=np.r_[self.ema,self.counts,a];self.hist=np.roll(self.hist,-1,axis=0);self.hist[-1]=row
  # Privileged reward only: desired forward world-Y speed .10m/s. Not supplied to actor.
  speed=bv[0,1];reward=float(np.exp(-((speed-.1)/.15)**2)-.01*np.square(a).sum());self.steps+=1
  done=self.steps>=100 or not np.isfinite(bq).all() or bq[0,2]<.07
  return self.hist.flatten().astype(np.float32),reward,done,{'privileged_world_y_velocity':float(speed),'specific_force':specific.tolist(),'root_z':float(bq[0,2])}
def main():
 torch.manual_seed(7);np.random.seed(7);envs=[BallEnv() for _ in range(4)]
 # Repeat reset-step trajectory, including Newton solver reset.
 trajectories=[]
 for _ in range(2):
  e=envs[0];e.reset();v=[]
  for i in range(20):v.append(e.step(np.array([.1,-.1]))[0])
  trajectories.append(np.array(v))
 err=float(np.max(np.abs(trajectories[0]-trajectories[1])))
 policy=torch.nn.Sequential(torch.nn.Linear(48,32),torch.nn.Tanh(),torch.nn.Linear(32,2));opt=torch.optim.Adam(policy.parameters(),lr=.001);records=[]
 for iteration in range(3):
  obs=np.array([e.reset() for e in envs]);logs=[];rewards=[]
  for t in range(64):
   mu=policy(torch.tensor(obs));dist=torch.distributions.Normal(mu,.3);raw=dist.sample();actions=torch.tanh(raw);logs.append(dist.log_prob(raw).sum(-1));trans=[e.step(a.numpy()) for e,a in zip(envs,actions)];rewards.append([x[1] for x in trans]);obs=np.array([e.reset() if x[2] else x[0] for e,x in zip(envs,trans)])
  ret=torch.zeros(4);returns=[]
  for rr in reversed(rewards):ret=torch.tensor(rr)+.98*ret;returns.insert(0,ret)
  returns=torch.stack(returns);adv=(returns-returns.mean())/(returns.std()+1e-6);loss=-(torch.stack(logs)*adv).mean();opt.zero_grad();loss.backward();opt.step();records.append({'iteration':iteration,'mean_reward':float(np.mean(rewards)),'loss':loss.item()})
 torch.save(policy.state_dict(),O/'policy-plumbing.pt')
 result={'backend':'Newton 1.6.1 SolverMuJoCo CPU','num_envs':4,'control_hz':50,'physics_hz':500,'total_training_transitions':768,'updates':records,'reset_max_error':err,'reset_repeatable':err<1e-6,'finite':all(np.isfinite(x['loss']) for x in records),'claim':'policy-gradient plumbing only, no demonstrated drive/turn skill or sim-to-real readiness','sensor_model':'finite-difference chassis-point specific force at 50Hz; configurable unknown mount pose defaults, COM-to-mount lever, one-pole 21Hz DLPF approximation, no noise; EMA wrapped alpha .2 and firmware angle formulas; NOT firmware-faithful calibration','effort_limit_Nm':.3,'requested_speed_limit_rad_s':.5,'actor_observation':'4 history frames of pitch roll 8 command counts 2 previous actions; no privileged velocity','privileged_reward':'world Y velocity tracking .10m/s'}
 (O/'rl-check.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 if not result['finite'] or not result['reset_repeatable']:raise RuntimeError('RL smoke failed finite-update or repeatable-reset checks')
if __name__=='__main__':main()
