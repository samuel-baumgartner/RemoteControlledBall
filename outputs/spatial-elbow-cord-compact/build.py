"""Compact supported bare cord transmission. World-neutral BREP, placement-only motion."""
import os,sys,math,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ.get('PYTHONHOME','')+'/lib')
import FreeCAD as A,Part
V=A.Vector;ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'input/Ball_v8_spatial_elbows.FCStd'
X=V(1,0,0);U=V(0,24,-42);U.normalize();S=V(0,-U.z,U.y);H=V(116,24,-42);J=H+32*U
CW=.25;RM=8.4;MF=12.;RR=9.4;RF=8.4

def rt(c,a,q):return A.Placement(c,A.Rotation(a,q))*A.Placement(-c,A.Rotation())
def er(c,a,q):
 def v(p,u):return 'vector('+ ';'.join(str(t)+u for t in p)+')'
 return f'placement({v(c," mm")}; rotation({v(a,"")}; {q})) * placement({v(-c," mm")}; rotation(vector(1;0;0); 0 deg))'
def neutral(o):
 s=o.Shape.copy();s.Placement=A.Placement();return s
def rod(r,a,b):return Part.makeCylinder(r,(b-a).Length,a,b-a).fuse([Part.makeSphere(r,a),Part.makeSphere(r,b)],.001)
def disk(r,c,a,lo,hi):return Part.makeCylinder(r,hi-lo,c+lo*a,a)
def fuse(*ss):
 s=ss[0]
 for t in ss[1:]:s=s.fuse(t,.001)
 return s
def tor(r,t,c,a):return Part.makeTorus(r,t,c,a)
def mirror(s):return s.mirror(V(),X)
def tube(edges,r):
 w=Part.Wire(edges);e=w.Edges[0];return w.makePipeShell([Part.Wire([Part.makeCircle(r,e.valueAt(e.FirstParameter),e.tangentAt(e.FirstParameter))])],True,False)
def arc(c,a,b,axis,sign):
 va=a-c;vb=b-c;ang=math.atan2(axis.dot(va.cross(vb)),va.dot(vb))
 if sign*ang<=0:ang+=sign*2*math.pi
 mid=c+A.Rotation(axis,math.degrees(ang/2)).multVec(va)
 return Part.Arc(a,mid,b).toShape()

def build():
 assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()=='43a5ffacc8e72ce67196d06012e34101991221c052ada8959bb5f038d1630dc5'
 d=A.openDocument(str(SOURCE));m=d.Motion;k=json.loads((SOURCE.parent/'kinematics.json').read_text());new={};paths=[];pulleys=[];clearances=[];motornormals={};anchors=[]
 def add(n,s,fr,role):new[n]=(s,fr,role)
 def cable(n,ee,fr):
  sep=min([ee[i].distToShape(ee[j])[0] for i in range(len(ee)) for j in range(i+2,len(ee))] or [1e9])
  assert sep>2*CW+.05,(n,'self crossing/clearance',sep)
  clearances.append((fr,tube(ee,.45)));add(n,tube(ee,CW),fr,'cord');paths.append({'minimum_nonadjacent_centerline_distance_mm':sep,'edge_checks':[{'start':list(e.valueAt(e.FirstParameter)),'end':list(e.valueAt(e.LastParameter)),'start_tangent':list(e.tangentAt(e.FirstParameter)),'end_tangent':list(e.tangentAt(e.LastParameter)),'length':e.Length} for e in ee],'name':n,'frame':fr,'length':sum(e.Length for e in ee),'ends':[list(ee[0].valueAt(ee[0].FirstParameter)),list(ee[-1].valueAt(ee[-1].LastParameter))]})
 def pulley(n,c,a,fr,attach,backdir=None):
  a.normalize()
  # 683ZZ 3x7x3 bearing envelope; 8mm pitch U-groove pulley, 9mm flanges.
  wheel=fuse(disk(5,c,a,-1.8,1.8),disk(5.5,c,a,-1.8,-.6),disk(5.5,c,a,.6,1.8)).cut(disk(3.48,c,a,-2,2)).cut(tor(5,.30,c,a))
  wheel=fuse(wheel,disk(3.5,c,a,-1.8,-1.5).cut(disk(3.1,c,a,-2,2)))
  add(n+'_wheel',wheel,fr,'pulley');add(n+'_bearing',disk(3.5,c,a,-1.5,1.5).cut(disk(1.5,c,a,-2,2)),fr,'bearing')
  pin=fuse(disk(1.5,c,a,-5.5,6),disk(2.5,c,a,-6,-5)).cut(disk(1.6,c,a,5.1,5.64).cut(disk(.95,c,a,5,5.8)))
  add(n+'_pin',pin,fr,'pin')
  for sgsp in [-1,1]:
   spacer=disk(2,c,a,1.5,2.55).cut(disk(1.55,c,a,1.4,2.6)) if sgsp>0 else disk(2,c,a,-2.55,-1.5).cut(disk(1.55,c,a,-2.6,-1.4))
   add(n+('_inner_spacer_plus' if sgsp>0 else '_inner_spacer_minus'),spacer,fr,'spacer')
  add(n+'_retainer',disk(2.4,c,a,5.12,5.62).cut(disk(.95,c,a,5,5.8)),fr,'retainer')
  # Fork cheeks have real running gap, and join a root/shoulder mount behind wheel.
  back=V(136.6,c.y,c.z)-8*U if n.endswith("_turn") else c+11*(backdir if backdir is not None else U)
  cheeks=[]
  for sg in [-1,1]:
   p=c+sg*3.3*a;q=back+sg*3.3*a
   cheeks.extend([disk(2.8,c,a,sg*3.3-.75,sg*3.3+.75).cut(disk(1.55,c,a,-5,5)),rod(1.4,p,q)])
  legs=[rod(1.5,back,attach)] if fr=='root' else [rod(1.5,back,V(138,back.y,back.z)),rod(1.5,V(138,back.y,back.z),V(138,0,0)+25*U),rod(1.5,V(138,0,0)+25*U,V(136.5,0,0)+25*U)]
  support=fuse(*cheeks,rod(1.7,back-3.3*a,back+3.3*a),*legs)

  if fr=='shoulder':
   sg=1 if c.dot(S)>=0 else -1
   endpoint=(V(c.x,0,0)+24*U+sg*18*S) if n.endswith('_first') else (V(116,0,0)+25*U+sg*18*S) if n.startswith('fold_') else (V(136.5,0,0)+29*U+sg*12*S)
   support=fuse(support,rod(3 if n.endswith('_turn') else 2.5,back,endpoint))
  add(n+'_fork',support,fr,'support');pulleys.append({'name':n,'center':list(c),'axis':list(a),'frame':fr})
 def anchor(n,body,c,axis,r,rad,fr):
  # Smooth captive shoe bears on braid; threaded screw never contacts cord.
  boss=disk(2.2,c,rad,r-.5,r+3.74)
  body=fuse(body,boss).cut(tor(r,.30,c,axis)).cut(disk(.85,c,rad,r+.7,r+4)).cut(disk(.95,c,rad,r+.15,r+.75)).cut(disk(1.95,c,rad,r+3.74,r+7))
  shoe=disk(.8,c,rad,r+.24,r+.74)
  screw=fuse(disk(1,c,rad,r+.74,r+3.74),disk(1.9,c,rad,r+3.74,r+5.74))
  
  vv=rad.cross(axis);poly=[c+(r+5.79)*rad+.86*(math.cos(i*math.pi/3)*axis+math.sin(i*math.pi/3)*vv) for i in range(6)];poly.append(poly[0]);socket=Part.Face(Part.Wire(Part.makePolygon(poly).Edges)).extrude(-1.2*rad);screw=screw.cut(socket)
  add(n+'_shoe',shoe,fr,'saddle');add(n+'_screw',screw,fr,'anchor')
  anchors.append({'name':n,'center':list(c),'axis':list(axis),'radius':r,'radial':list(rad),'frame':fr,'shoe_half_length':.8})
  return body
 def rounded(n,pts,fr,attach):
  ee=[];last=pts[0]
  for i in range(1,len(pts)-1):
   p=pts[i];u=p-pts[i-1];v=pts[i+1]-p;u.normalize();v.normalize();theta=math.acos(max(-1,min(1,u.dot(v))))
   if theta<1e-5:continue
   t=5*math.tan(theta/2)
   assert t<.49*min((p-pts[i-1]).Length,(pts[i+1]-p).Length),(n,i,t)
   a=p-t*u;b=p+t*v;axis=u.cross(v);axis.normalize();c=a+5*axis.cross(u)
   ee.extend([Part.makeLine(last,a),arc(c,a,b,axis,1)]);last=b
   mid=(a-c)+(b-c);mid.normalize();pulley(n+'_idler'+str(i),c,axis,fr,attach,-mid)
  ee.append(Part.makeLine(last,pts[-1]));cable(n,ee,fr)
 # Main structural web is moved clear of root groove planes and fold cord plane.
 hub=fuse(disk(10,H,S,-5,5),disk(5.8,H,S,-9.4,9.4)).cut(disk(3.2,H,S,-20,20))
 bridge=J+15*S
 link=fuse(hub,rod(3,H+6.5*S+5*U,H+6.5*S+16*U-7*X),rod(3,H+6.5*S+16*U-7*X,bridge-7*X),rod(3,bridge-10*X,bridge+7*X),disk(10,J,X,-11.5,-8).cut(disk(3.2,J,X,-15,10)),disk(10,J,X,2.8,6.3).cut(disk(3.2,J,X,-15,10)),rod(3,J-10*X+7*S,bridge-10*X),rod(3,J+5.6*X+7*S,bridge+5.6*X))
 fore=neutral(d.Compact_fore_R)
 link=link.cut(disk(3.2,H,S,-20,20))
 # Distal groove at x116 belongs to the moving drum, not to an offset root junction.
 fore=fuse(fore,disk(8.9,J,X,-2.5,1.3).cut(disk(3.2,J,X,-4,3))).cut(fuse(tor(RF,.30,J,X),disk(11,J,X,-.3,.3).cut(disk(RF,J,X,-.4,.4))))
 retainer1=fuse(disk(1.5,H,S,11.5,17.5),disk(2.75,H,S,17.5,20.5))
 poly=[H+20.55*S+1.4434*(math.cos(i*math.pi/3)*X+math.sin(i*math.pi/3)*U) for i in range(6)];poly.append(poly[0]);retainer1=retainer1.cut(Part.Face(Part.Wire(Part.makePolygon(poly).Edges)).extrude(-1.5*S))
 add('root_pin_washer',disk(3.5,H,S,17,17.5).cut(disk(1.6,H,S,16.9,17.6)),'shoulder','washer')
 add('root_pin_spacer',disk(4,H,S,14.1,17).cut(disk(3.1,H,S,14,17.1)),'shoulder','spacer')
 fixedanchor=V(100,0,0)+30*U
 for sg in [-1,1]:
  tag='p' if sg>0 else 'm';P=H+sg*26*S;C=P+5*U
  # Fork crossing is at radius14. Hub leg remains entirely inside S=9.5.
  support=fuse(rod(1.5,H+sg*8*S+4*U+3.3*X,H+sg*8*S+14*U+3.3*X),rod(1.5,H+sg*8*S+14*U+3.3*X,H+sg*26*S+14*U+3.3*X),rod(1.5,H+sg*26*S+14*U+3.3*X,C+6*U+3.3*X))
  add('axis_'+tag+'_bracket',support,'root','support');pulley('axis_'+tag,C,X,'root',C+6*U+3.3*X)
  delta=J-C;D=delta.Length;e=delta/D;perp=X.cross(e);a=(5+RF)/D
  ns=[a*e+v*math.sqrt(1-a*a)*perp for v in [-1,1]]
  n=next(n for n in ns if (sg*X.cross(n)).dot(delta)>0)
  Q=C+5*n;T=J-RF*n
  cable('fold_'+tag+'_moving',[arc(C,P,Q,X,sg),Part.makeLine(Q,T)],'root')
  # Whole distal contact circle is a conservative changing-wrap envelope.
  
  if sg>0:add('fold_contact',tor(RF,CW,J,X),'fore','envelope')
  # One planar fixed guide carries the fold cord to the invariant axis contact.
  Cfix=H-5*U+sg*34*S
  delta=Cfix-V(116,0,0);D=delta.Length;e=delta/D;perp=X.cross(e);aa=(MF-5)/D
  ns=[aa*e+t*math.sqrt(1-aa*aa)*perp for t in [-1,1]]
  nn=next(v for v in ns if (-sg*X.cross(v)).dot(delta)>0)
  M=V(116,0,0)+MF*nn;Qfix=Cfix+5*nn;E=Cfix+5*U
  cable('fold_'+tag+'_incoming',[Part.makeLine(M,Qfix),arc(Cfix,Qfix,E,X,-sg),Part.makeLine(E,P)],'shoulder')
  back=-(nn+U);back.normalize();pulley('fold_'+tag+'_fixed',Cfix,X,'shoulder',fixedanchor,back)
  # Root: planar source tangent/guide, straight +U, supported 90-degree S guide, -X tail.
  motor=V(129+sg*2.4,0,0);Cfirst=motor+20*U+sg*8*S
  delta=Cfirst-motor;D=delta.Length;e=delta/D;perp=X.cross(e);aa=(RM+5)/D
  ns=[aa*e+t*math.sqrt(1-aa*aa)*perp for t in [-1,1]]
  nn=next(v for v in ns if (-sg*X.cross(v)).dot(delta)>0)
  motornormals[sg]=nn
  M=motor+RM*nn;Qfirst=Cfirst-5*nn;Efirst=Cfirst-sg*5*S
  cp=H+sg*3*S
  alpha=math.radians(-35 if sg>0 else -20)
  n=math.sin(alpha)*X+sg*math.cos(alpha)*U
  dx=129+sg*2.4-5-116
  u=((RR-5)-dx*math.sin(alpha))/math.cos(alpha) if sg>0 else (dx*math.sin(alpha)-(RR+5))/math.cos(alpha)
  Cturn=cp+dx*X+u*U;Troot=cp+RR*n
  Qturn=Cturn+5*X;Eturn=Cturn+sg*5*n
  cable('root_'+tag+'_incoming',[Part.makeLine(M,Qfirst),arc(Cfirst,Qfirst,Efirst,X,sg),Part.makeLine(Efirst,Qturn),arc(Cturn,Qturn,Eturn,S,1),Part.makeLine(Eturn,Troot)],'shoulder')
  back=nn+sg*S;back.normalize();pulley('root_'+tag+'_first',Cfirst,X,'shoulder',fixedanchor,back)
  back=X-U;back.normalize();pulley('root_'+tag+'_turn',Cturn,S,'shoulder',fixedanchor,back)
  link=link.cut(fuse(tor(RR,.30,cp,S),disk(11,cp,S,-.3,.3).cut(disk(RR,cp,S,-.4,.4))))
  add('root_'+tag+'_contact',tor(RR,CW,cp,S),'root','envelope')
  add('motor_root_'+tag+'_contact',tor(RM,CW,motor,X),'drive_root','envelope')
 if True:add('motor_fold_contact',tor(MF,CW,V(116,0,0),X),'drive_fold','envelope')
 # Outboard shaft support: smooth 3mm shaft in a nominal 683ZZ envelope.
 c=V(125,0,0)
 add('shaft_bearing',disk(3.5,c,X,-1.5,1.5).cut(disk(1.5,c,X,-2,2)),'shoulder','bearing')
 housing=fuse(disk(8,c,X,-2,2).cut(disk(3.55,c,X,-3,3)),disk(3.55,c,X,-2,-1.5).cut(disk(3.1,c,X,-3,3)),rod(3,c+5*U,c+25*U),rod(3,c+25*U,V(124,0,0)+25*U))
 housing=housing.cut(disk(3.55,c,X,-1.5,2.2)).cut(disk(6.9,c,X,1.5,3.2))
 housing=fuse(housing,disk(8,c,X,-3.5,-.6).cut(disk(4.8,c,X,-4,0)))
 cap=disk(6.8,c,X,1.5,3).cut(disk(3.1,c,X,1,4))
 for sg in [-1,1]:
  p=c+sg*4.7*S;housing=housing.cut(disk(.85,p,X,-1,2.5));cap=cap.cut(disk(1.1,p,X,1,4))
  bolt=fuse(disk(1,p,X,-1,3),disk(1.9,p,X,3,5))
  add('shaft_cap_bolt_'+str(sg),bolt,'shoulder','anchor')
 add('shaft_cap',cap,'shoulder','printed')
 add('shaft_housing',housing,'shoulder','support')
 # Load-bearing two-rib cage. Existing thin routing branches are locally braced,
 # not relied upon as long cantilevers. Plates stay within the existing envelope.
 def prism(c,w,h,delta):
  pts=[c-w/2*S-h/2*U,c+w/2*S-h/2*U,c+w/2*S+h/2*U,c-w/2*S+h/2*U]
  return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(delta)
 foot=prism(V(99,0,0)+20*U,42,20,3.5*X).common(disk(33,V(),X,99,102.5))
 cage=fuse(foot,prism(V(136,0,0)+25.5*U,42,11,3.5*X),prism(V(124,0,0)+25.5*U,42,11,3*X),*[prism(V(100,0,0)+20*U+sg*15*S,6,12,38*X+5*U+sg*3*S) for sg in [-1,1]])
 add('fixed_cage',cage,'shoulder','support')
 # Fixed fork branches form a single printed support attached to the original arm.
 fixed=[n for n,(s,f,r) in new.items() if f=='shoulder' and r=='support']
 moving=[n for n,(s,f,r) in new.items() if f=='root' and r=='support']
 arm=fuse(neutral(d.GArmR),*(new[n][0] for n in fixed),rod(2,H-14*U+12*S,H-10*U+24*S))
 link=fuse(link,*(new[n][0] for n in moving))
 for n in fixed+moving:del new[n]
 for p in pulleys:
  c=V(*p['center']);a=V(*p['axis']);tool=fuse(disk(1.6,c,a,-7,7),disk(2.05,c,a,-2.6,-1.49),disk(2.05,c,a,1.49,2.6))
  if p['frame']=='root':link=link.cut(tool)
  else:arm=arm.cut(tool)
 for p in pulleys:
  c=V(*p['center']);a=V(*p['axis'])
  if p['frame']=='shoulder':
   arm=arm.cut(disk(5.8,c,a,-1.95,1.95)).cut(disk(2.65,c,a,-6.2,-4.9)).cut(disk(2.65,c,a,5,5.8))
 # Bearing cage clearance for nested source (rotating wall); housing itself remains inside bore.
 arm=arm.cut(disk(9.3,V(),X,124.4,136.7).cut(disk(6.7,V(),X,124,131)))
 arm=arm.cut(disk(4.8,V(),X,117.6,123.2))
 link=link.cut(disk(3.2,H,S,-20,20))
 arm=arm.cut(disk(4.2,H,S,14.1,17.2))
 # Running clearances follow rigid supported routes only, never a fixed slot through the rotating root drum.
 for fr,tool in clearances:
  if fr=='shoulder':arm=arm.cut(tool)
  elif fr=='root':link=link.cut(tool)
 for shape in [arm,link,fore]:
  if not shape.isValid():shape.fix(.01,.001,.1)
 # Radial captive smooth shoes clamp the actual groove sectors. Accessible socket heads.
 for sg in [-1,1]:
  tag='p' if sg>0 else 'm';rad=math.cos(math.radians(20))*U+sg*math.sin(math.radians(20))*S
  fore=anchor('fold_'+tag,fore,J,X,RF,rad,'fore')
  phi=math.radians(20 if sg>0 else 35)
  link=anchor('root_'+tag,link,H+sg*3*S,S,RR,-sg*(math.cos(phi)*U-math.sin(phi)*X),'root')
 pin2=fuse(disk(4.5,J,X,-13,-11.7),disk(3,J,X,-12.2,9)).cut(Part.makeCylinder(.8,12,J+7.8*X-V(0,6,0),V(0,1,0)))
 clip2=neutral(d.Compact_clip2_R).transformGeometry(A.Placement(X,A.Rotation()).toMatrix())
 # Persist source motor bodies, extracting ONLY the two existing output rotors.
 groups={}
 for side in ['R','L']:
  lo=side.lower();h=getattr(m,'Joint1Pivot'+side);j=getattr(m,'Joint2Pivot'+side);ax=getattr(m,'Joint1Axis'+side)
  B=er(V(),X,'Motion.arm_angle_'+lo);P=B+' * '+er(h,ax,'Motion.elbow_pitch_'+lo);F=P+' * '+er(j,X,'Motion.elbow_fold_'+lo)
  for prop,expr in [('root_drive',f'arm_angle_{lo} - {RR/RM} * elbow_pitch_{lo}'),('fold_drive',f'arm_angle_{lo} + {RF/MF} * elbow_fold_{lo}')]:
   pn=prop+'_'+lo
   if pn not in m.PropertiesList:m.addProperty('App::PropertyAngle',pn,'Drive commands')
   m.setExpression(pn,expr)
  groups[side]={'root':list(getattr(m,'ElbowParts'+side)),'fore':list(getattr(m,'ForearmParts'+side)),'shoulder':[],'drive_root':[],'drive_fold':[]}
  for name,s in [('GArmLink'+side,link),('Compact_fore_'+side,fore),('GArm'+side,arm)]:
   o=d.getObject(name);o.setExpression('Placement',None);o.Placement=A.Placement();o.Shape=s if side=='R' else mirror(s);o.setExpression('Placement',B if name=='GArm'+side else P if name.startswith('GArmLink') else F)
  for nn,ssnew in [('Compact_pin2_'+side,pin2),('Compact_clip2_'+side,clip2),('Compact_retainer1_'+side,retainer1)]:
   oo=d.getObject(nn);oo.setExpression('Placement',None);oo.Placement=A.Placement();oo.Shape=ssnew if side=='R' else mirror(ssnew);oo.setExpression('Placement',B if nn.startswith('Compact_retainer1_') else P)
  o=d.getObject('GElbow'+side);ss=list(neutral(o).Solids);out=max(ss,key=lambda s:max(abs(s.BoundBox.XMin),abs(s.BoundBox.XMax)));ss.remove(out);out2=max(ss,key=lambda s:max(abs(s.BoundBox.XMin),abs(s.BoundBox.XMax)));ss.remove(out2);o.Shape=Part.makeCompound(ss)
  # External shafts/capstans only. Original internals and bearing fits remain untouched.
  # Turn off old rims outside x104 and x115, retaining coaxial torque-carrying cores.
  def right(z):return z if side=='R' else mirror(z)
  out=right(out);out2=right(out2)
  out=out.cut(disk(12,V(),X,115,120).cut(disk(3,V(),X,114,121)))
  out2=out2.cut(disk(12,V(),X,104,109).cut(disk(5.8,V(),X,103,110)))
  rear=disk(4.5,V(),X,117.8,123).cut(disk(3.05,V(),X,117,119.5)).cut(disk(1.55,V(),X,119.4,124))
  steel=disk(1.5,V(),X,119.6,135.6)
  ext=disk(9,V(),X,124.6,136.5).cut(disk(7,V(),X,124,130.5)).cut(disk(1.55,V(),X,124,137))
  ext2=fuse(disk(8.3,V(),X,106.8,111).cut(disk(5.85,V(),X,106,108.3)),disk(5.8,V(),X,108.3,117.4).cut(disk(3.2,V(),X,108,119)),disk(12.6,V(),X,114.2,117.4).cut(disk(3.2,V(),X,113,119)))
  ext2=fuse(ext2,disk(7.2,V(),X,110.5,114.35)).cut(disk(3.2,V(),X,106,119)).cut(disk(5.2,V(),X,110.5,114.35))
  for sg in [-1,1]:
   c=V(129+sg*2.4,0,0)
   ext=ext.cut(fuse(tor(RM,.30,c,X),disk(11,c,X,-.3,.3).cut(disk(RM,c,X,-.4,.4))))
  c=V(116,0,0);ext2=ext2.cut(fuse(tor(MF,.30,c,X),disk(14,c,X,-.3,.3).cut(disk(MF,c,X,-.4,.4))))
  local=dict(new)
  for key,c,axis,lo,hi,fr in [('root_coupler_screw',V(118.5,0,0),U,2.5,4.5,'drive_root'),('fold_coupler_screw',V(107.5,0,0),U,5,8,'drive_fold')]:
   screw=disk(1,c,axis,lo,hi)
   if fr=='drive_root':rear=rear.cut(disk(.85,c,axis,lo-.1,hi+.5))
   else:ext2=ext2.cut(disk(.85,c,axis,lo-.1,hi+.5))
   
   if fr=='drive_root':out=out.cut(disk(1,c,axis,lo,3.1))
   else:out2=out2.cut(disk(1,c,axis,lo,5.9))
   local[key]=(screw,fr,'anchor')
  for sg in [-1,1]:
   tag='p' if sg>0 else 'm'
   # Local additions route into local dictionary after constructing both assemblies.
   before=set(new)
   rad=-math.cos(math.radians(20))*U+sg*math.sin(math.radians(20))*S
   ext2=anchor('motor_fold_'+tag,ext2,V(116,0,0),X,MF,rad,'drive_fold')
   ext=anchor('motor_root_'+tag,ext,V(129+sg*2.4,0,0),X,RM,-motornormals[sg],'drive_root')
   for key in set(new)-before:local[key]=new[key]
   for key in set(new)-before:del new[key]
  # Smooth steel shaft is retained and driven by separate printed couplers.
  for key,c,host in [('rear_shaft_screw',V(121.5,0,0),'rear'),('front_shaft_screw',V(134.5,0,0),'front')]:
   screw=disk(1,c,U,1.2,4.2);steel=steel.cut(disk(1,c,U,1.2,1.6))
   if host=='rear':rear=rear.cut(disk(.85,c,U,1.1,4.6))
   else:ext=ext.cut(disk(.85,c,U,1.1,4.3)).cut(disk(1.05,c,U,4.2,10))
   local[key]=(screw,'drive_root','anchor')
  # Re-cut both channels through the clamp bosses; each strand has its own axial plane.
  for sg in [-1,1]:ext=ext.cut(tor(RM,.30,V(129+sg*2.4,0,0),X))
  local['root_steel_shaft']=(steel,'drive_root','metal_shaft');local['root_rear_coupler']=(rear,'drive_root','coupler')
  local['root_extension']=(ext,'drive_root','coupler');local['fold_extension']=(ext2,'drive_fold','coupler')
  local['root_output']=(out,'drive_root','rotor');local['fold_output']=(out2,'drive_fold','rotor')
  lo=side.lower()
  for n,(s,fr,role) in local.items():
   o=d.addObject('Part::Feature','Cord_'+n+'_'+side);o.Shape=s if side=='R' else mirror(s);o.addProperty('App::PropertyString','DriveRole');o.DriveRole=role;o.setExpression('Placement',{'root':P,'fore':F,'shoulder':B,'drive_root':er(V(),X,'Motion.root_drive_'+lo),'drive_fold':er(V(),X,'Motion.fold_drive_'+lo)}[fr]);groups[side][fr].append(o.Name)
  for pn,ls in [('ElbowParts',groups[side]['root']),('ForearmParts',groups[side]['fore']),('ShoulderParts',groups[side]['shoulder']),('DriveParts',groups[side]['drive_root']+groups[side]['drive_fold'])]:
   pn+=side
   if pn not in m.PropertiesList:m.addProperty('App::PropertyStringList',pn,'Spatial kinematics')
   setattr(m,pn,ls)
 for side in ['R','L']:
  for name in ['GElbow'+side,'GArm'+side,'GArmLink'+side]+list(getattr(m,'ElbowParts'+side))+list(getattr(m,'ForearmParts'+side))+list(getattr(m,'ShoulderParts'+side))+list(getattr(m,'DriveParts'+side))+['Compact_'+p+'_'+side for p in ['pin1','retainer1','pin2','clip2','clamp']]:
   o=d.getObject(name)
   if o:d.Pendulum.addObject(o)
 for nstatic in ['GCncShield1','GCncShield2']:d.Pendulum.addObject(d.getObject(nstatic))
 m.DriveStatus='CAD validation in progress: supported bare antagonistic cord drive'
 d.recompute();d.saveAs(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'))
 k.update({'drive_validated':False,'groups':groups,'paths':paths,'pulleys':pulleys,'commands':dict(m.ExpressionEngine),'anchors':anchors,'radii_mm':{'root':RR,'fold':RF,'root_motor':RM,'fold_motor':MF}})
 k['geometry']={o.Name:{'valid':o.Shape.isValid(),'solids':len(o.Shape.Solids),'volume_mm3':o.Shape.Volume,'role':getattr(o,'DriveRole','frame/retained hardware')} for o in d.Objects if hasattr(o,'Shape') and (o.Name.startswith('Cord_') or o.Name in [nn for na in k['names'].values() for nn in na.values()])}
 k['cable_handling']='supported thin bare cords; invariant on-axis root contacts; whole-circle conservative contact envelopes; runtime Placement only'
 for side in ['R','L']:
  for prop in ['ElbowParts','ForearmParts','ShoulderParts','DriveParts']:k[prop+side]=list(getattr(m,prop+side))
 (ROOT/'kinematics.json').write_text(json.dumps(k,indent=2));print('BUILT',len(new),flush=True)
if __name__=='__main__':build()
