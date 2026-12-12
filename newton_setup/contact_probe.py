import newton,warp as wp
b=newton.ModelBuilder();b.add_mjcf('outputs/newton-bootstrap/robot.xml',parse_visuals=False,enable_self_collisions=True);m=b.finalize('cpu');s=newton.solvers.SolverMuJoCo(m,use_mujoco_cpu=True)
print([a for a in dir(s) if 'model' in a]);mm=s.mj_model
for a in ['geom_contype','geom_conaffinity','geom_type','geom_pos','exclude_signature']:print(a,getattr(mm,a))
