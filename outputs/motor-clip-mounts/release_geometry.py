"""Root-fixed, material-conserving piecewise affine leaf bends from SAVED BREP."""
from apply_motors import *
def bend(shape,axis,root,tip,move_axis,delta,step=.8):
 lo=min(root,tip);hi=max(root,tip);n=int((hi-lo)/step)+1
 def f(t):return delta*max(0,min(1,(t-root)/(tip-root)))**2
 bounds=[lo+(hi-lo)*i/n for i in range(n+1)]
 parts=[]
 for a,b in zip(bounds,bounds[1:]):
  boxlo=[-250]*3;boxhi=[250]*3;boxlo[axis]=a;boxhi[axis]=b
  slab=box(boxlo[0],boxhi[0],boxlo[1],boxhi[1],boxlo[2],boxhi[2])
  q=shape.common(slab)
  if q.Volume<1e-8:continue
  slope=(f(b)-f(a))/(b-a);shift=f(a)-slope*a
  mat=A.Matrix();setattr(mat,'A'+str(move_axis+1)+str(axis+1),slope);setattr(mat,'A'+str(move_axis+1)+'4',shift)
  parts.append(q.transformGeometry(mat))
 # Root extension remains undeformed; tip extension moves by delta.
 for a,b,dis in [(-250,lo,f(lo)),(hi,250,f(hi))]:
  aa=[-250]*3;bb=[250]*3;aa[axis]=a;bb[axis]=b
  q=shape.common(box(aa[0],bb[0],aa[1],bb[1],aa[2],bb[2]))
  if q.Volume>1e-8:q.translate(V(*[dis if i==move_axis else 0 for i in range(3)]));parts.append(q)
 out=parts[0].multiFuse(parts[1:]).removeSplitter()
 assert out.isValid(), 'invalid bent solid'
 assert abs(out.Volume-shape.Volume)<1e-4,('nonconservative bend',out.Volume,shape.Volume)
 return out

def released_main(d):
 p=systems(d)['MainMotor'];frame=world(d.PendulumFrame);local=tx(frame,p.inverse());bent=[];neutral=[]
 for i in [0,1]:
  s=Part.Shape();s.importBrep(str(ROOT/f'MainMotor-tongue-{i}.brep'));s=tx(s,p.inverse());actual=s.common(local)
  # Includes a 1mm root land in rigid wall.
  q=bend(actual,2,-10,23.1,1,1.5 if i else -1.5) # i=0 negative side in cradle loop
  neutral.append(actual);bent.append(q)
 out=local.cut(Part.makeCompound(neutral)).multiFuse(bent).removeSplitter()
 assert out.isValid() and len(out.Solids)==1,('released main connectivity',len(out.Solids))
 return tx(out,p)

def released_sides(d):
 frame=world(d.PendulumFrame)
 for sign in [1,-1]:
  m='SideMotorR' if sign>0 else 'SideMotorL'
  p=A.Placement(V(sign*25.75,-24.08870182891889,-26.75321371718619),A.Rotation(V(sign,0,0),V(0,-sign,0),V(0,0,-1),'ZXY'))
  local=tx(frame,p.inverse());neutral=[];bent=[]
  for i in [0,1]:
   s=Part.Shape();s.importBrep(str(ROOT/(m+f'-tongue-{i}.brep')));actual=tx(s,p.inverse()).common(local)
   neutral.append(actual);bent.append(bend(actual,2,-17,21.4,1,5.7 if i else -5.7))
  local=local.cut(Part.makeCompound(neutral)).multiFuse(bent).removeSplitter()
  assert local.isValid() and len(local.Solids)==1,(m,'release disconnected',len(local.Solids))
  frame=tx(local,p)
 return frame
