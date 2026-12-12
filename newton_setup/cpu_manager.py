"""Local CPU bootstrap adapter: no contact-sensor reporting.
Newton 1.6.1 CPU SolverMuJoCo.get_max_contact_count is unimplemented.
Physical contacts remain inside native MuJoCo; don't use this for contact sensors.
"""
from isaaclab_newton.physics.mjwarp_manager import NewtonMJWarpManager
from isaaclab_newton.physics import NewtonManager
class CpuBootstrapManager(NewtonMJWarpManager):
 @classmethod
 def _initialize_contacts(cls):
  NewtonManager._contacts=None
