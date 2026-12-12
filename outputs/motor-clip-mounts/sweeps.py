"""Conservative analytic swept motor envelopes, independently checked against saved motor."""
from apply_motors import *
def motor_sweep(d,m,world_delta):
 p=systems(d)[m]
 # Bounding prisms for actual stock body, boss, full shaft and molded connector.
 bounds=[[-19.75,19.75,-21.15,21.15,-21.15,21.15],[19.75,22.25,-11,11,-11,11],[19.75,43.25,-2.5,2.5,-2.5,2.5]]
 bounds.append([-19.75,-10.35,-8.1,8.1,21.15,29.15] if m=='MainMotor' else [-19.75,-10.35,-8.1,8.1,-29.15,-21.15])
 base=[box(*b) for b in bounds];base=base[0].multiFuse(base[1:]).removeSplitter()
 motor=tx(world(d.getObject(m)),p.inverse())
 assert motor.cut(base).Volume<1e-5,(m,'envelope does not contain saved motor')
 delta=p.Rotation.inverted().multVec(world_delta);parts=[]
 for b in bounds:
  q=list(b)
  for i in range(3):q[2*i]+=min(0,delta[i]);q[2*i+1]+=max(0,delta[i])
  parts.append(box(*q))
 out=parts[0].multiFuse(parts[1:]).removeSplitter()
 assert out.isValid() and len(out.Solids)==1
 # Independent interior-path containment probes catch transform/envelope mistakes.
 for f in [0,.013,.317,.73,1]:
  s=motor.copy();s.translate(delta*f);assert s.cut(out).Volume<1e-5
 return tx(out,p)
