import argparse
from isaaclab.app import add_launcher_args,launch_simulation
from isaaclab.sim import SimulationCfg,SimulationContext
p=argparse.ArgumentParser();add_launcher_args(p);args=p.parse_args(['--device','cpu','--visualizer','none'])
from isaaclab_newton.physics import NewtonCfg,MJWarpSolverCfg
cfg=SimulationCfg(dt=.005,device='cpu',physics=NewtonCfg(solver_cfg=MJWarpSolverCfg(use_mujoco_cpu=True)))
from cpu_manager import CpuBootstrapManager
cfg.physics.class_type=CpuBootstrapManager
with launch_simulation(cfg,args):
 sim=SimulationContext(cfg)
 from isaaclab_newton.physics import NewtonBuilderCfg
 builder=sim.get_or_create_backend(NewtonBuilderCfg(physics_cfg=cfg.physics))
 builder.add_mjcf('outputs/newton-bootstrap/robot.xml',parse_visuals=False,enable_self_collisions=True)
 sim.reset()
 for _ in range(100):sim.step(render=False)
 from isaaclab_newton.physics import NewtonManager
 import json,numpy as np
 q=NewtonManager.backend.state_0.body_q.numpy()
 print('ISAAC ASSET OK',q)
 open('outputs/newton-bootstrap/isaac-check.json','w').write(json.dumps({'loaded':True,'steps':100,'finite':bool(np.isfinite(q).all()),'device':'cpu','method':'native MJCF builder registered with Isaac Lab SimulationContext; no USD conversion'}))
 if not np.isfinite(q).all():raise RuntimeError('Isaac Lab state became non-finite')
