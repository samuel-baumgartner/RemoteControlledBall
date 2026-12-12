"""Prototype geometry only; not imported by the frozen production generator."""
def functions(bg):
 V=bg.V
 def local_cuts(p):
  U,vh,wh=bg.head_dims(p);a,h,xb0,xb1,wb=bg.switch_dims(p)
  parts=[bg.box(xb1-.6,.1,-p.switch_plunger_diameter/2-.3,p.switch_plunger_diameter/2+.3,0.,wh+1.),bg.box(-U-.1,.1,-vh-.1,vh+.1,3.15,wh+.1),bg.box(-U-2.45,-U-.05,-3.1,3.1,-12.3,wh+.1),bg.box(-U-.05,-U+.4,-2.95,2.95,-5.85,-4.95)]
  for sign in (-1,1):
   va,vb=sorted((sign*(vh-.5),sign*(vh+.1)));parts.append(bg.box(-2.,-1.,va,vb,-.7,wh+.1))
  return bg.fuse(parts)
 def cuts(p):return bg.fuse([bg._placed(local_cuts(p),bg.stop_matrix(p,s))for s in (1,-1)])
 def keeper_local(p,release=0.):
  U,vh,wh=bg.head_dims(p);parts=[bg.box(-U-.9,-.35,-vh-.95,vh+.95,3.25,4.4)]
  for sign in (-1,1):
   va,vb=sorted((sign*(vh+.15),sign*(vh+.95)));parts.append(bg.box(-2.4,-.6,va,vb,-.5,3.3));va,vb=sorted((sign*(vh-.3),sign*(vh+.95)));parts.append(bg.box(-1.8,-1.2,va,vb,-.5,3.3))
  def shift(w):return -release*((3.3-w)/10.2)**2
  ws=[3.3-15.3*i/30 for i in range(31)]
  polygon=[(-U-.85+shift(w),w)for w in ws]+[(-U-.15+shift(w),w)for w in reversed(ws)]
  parts.append(bg.prism(polygon,'xz',-2.8,2.8))
  polygon=[(-U-.85+shift(w),w)for w in (-5.1,-5.7)]+[(-U+.25+shift(w),w)for w in (-5.7,-5.1)]
  parts.append(bg.prism(polygon,'xz',-2.8,2.8))
  return bg.fuse(parts)
 def keeper(p,sign,release=0.):return bg._placed(keeper_local(p,release),bg.stop_matrix(p,sign))
 return cuts,keeper,local_cuts
