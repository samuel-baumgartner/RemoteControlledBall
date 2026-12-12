"""Integrated hardware-dimension correction ONLY; not an accepted motor installation.
No source writes. Does not bless inherited or newly exposed collisions.
"""
from geometry import *
def apply_hardware_correction(document):
 for side,sign in [('R',1),('L',-1)]:
  o=document.getObject('GElbow'+side)
  if o is None:raise ValueError('Expected populated compact assembly')
  # Saved GElbow members: pitch, its four drive elements, hand, its three drive elements.
  members=list(o.Shape.Solids)
  if len(members)!=9:raise ValueError('Unexpected compound topology; refuse ambiguous motor replacement')
  for index,front,y,z in [(0,58,22,3),(5,60,-27,21)]:
   # Preserve front face/axis here to isolate the dimensional correction from layout.
   # New body extends six millimetres further inboard than the obsolete 34mm core.
   p=A.Placement(V(sign*(front-20),y,z),A.Rotation(V(0,0,1),0 if sign==1 else 180))
   world_shape=tx(corrected(),p)
   # General group transform, without assuming the part is top-level or zero placement.
   parent=o.getGlobalPlacement()*o.Placement.inverse()
   members[index]=tx(world_shape,parent.inverse())
  o.Shape=Part.makeCompound(members)
 document.recompute()
 return {'status':'hardware correction only; collision-invalid source poses retained','accepted':False}
