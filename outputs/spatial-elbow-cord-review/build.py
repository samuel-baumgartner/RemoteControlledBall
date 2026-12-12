"""Compact supported bare cord transmission. World-neutral BREP, placement-only motion."""
import os,sys,math,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ.get('PYTHONHOME','')+'/lib')
import FreeCAD as A,Part
V=A.Vector;ROOT=Path(__file__).resolve().parent;SOURCE=ROOT.parent/'spatial-elbow/Ball_v8_spatial_elbows.FCStd'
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
  clearances.append((fr,tube(ee,.45)));add(n,tube(ee,CW),fr,'cord');paths.append({'name':n,'frame':fr,'length':sum(e.Length for e in ee),'ends':[list(ee[0].valueAt(ee[0].FirstParameter)),list(ee[-1].valueAt(ee[-1].LastParameter))]})
 def pulley(n,c,a,fr,attach,backdir=None):
  a.normalize()
  # 683ZZ 3x7x3 bearing envelope; 8mm pitch U-groove pulley, 9mm flanges.
  wheel=fuse(disk(5,c,a,-1.8,1.8),disk(5.5,c,a,-1.8,-.6),disk(5.5,c,a,.6,1.8)).cut(disk(3.5,c,a,-2,2)).cut(tor(5,.30,c,a))
  add(n+'_wheel',wheel,fr,'pulley');add(n+'_bearing',disk(3.5,c,a,-1.5,1.5).cut(disk(1.5,c,a,-2,2)),fr,'bearing')
  add(n+'_pin',fuse(disk(1.5,c,a,-5.5,5.5),disk(2.5,c,a,-6,-5)),fr,'pin')
  add(n+'_retainer',disk(2.4,c,a,5,5.7).cut(disk(1.4,c,a,4.9,5.8)),fr,'retainer')
  # Fork cheeks have real running gap, and join a root/shoulder mount behind wheel.
  back=c+11*(backdir if backdir is not None else U)
  cheeks=[]
  for sg in [-1,1]:
   p=c+sg*3.3*a;q=back+sg*3.3*a
   cheeks.extend([disk(2.8,c,a,sg*3.3-.75,sg*3.3+.75).cut(disk(1.55,c,a,-5,5)),rod(1.4,p,q)])
  legs=[rod(1.5,back,attach)] if fr=='root' else [rod(1.5,back,V(149,back.y,back.z)),rod(1.5,V(149,back.y,back.z),V(149,0,0)+25*U),rod(1.5,V(149,0,0)+25*U,attach)]
  support=fuse(*cheeks,rod(1.7,back-3.3*a,back+3.3*a),*legs)
  add(n+'_fork',support,fr,'support');pulleys.append({'name':n,'center':list(c),'axis':list(a),'frame':fr})
 def anchor(n,body,c,axis,r,rad,fr):
  # Smooth captive shoe bears on braid; threaded screw never contacts cord.
  boss=disk(1.8,c,rad,r-.5,r+2.3)
  body=fuse(body,boss).cut(tor(r,.30,c,axis)).cut(disk(.85,c,rad,r+.7,r+3)).cut(disk(.95,c,rad,r+.15,r+.75))
  shoe=disk(.9,c,rad,r+.24,r+.74)
  screw=fuse(disk(1,c,rad,r+.74,r+2.5),disk(1.6,c,rad,r+2.3,r+2.9))
  
  vv=rad.cross(axis);poly=[c+(r+2.95)*rad+.86*(math.cos(i*math.pi/3)*axis+math.sin(i*math.pi/3)*vv) for i in range(6)];poly.append(poly[0]);socket=Part.Face(Part.Wire(Part.makePolygon(poly).Edges)).extrude(-.8*rad);screw=screw.cut(socket)
  add(n+'_shoe',shoe,fr,'saddle');add(n+'_screw',screw,fr,'anchor')
  anchors.append({'name':n,'center':list(c),'axis':list(axis),'radius':r,'radial':list(rad),'frame':fr,'shoe_half_length':.9})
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
 link=fuse(hub,rod(3,H+7*S+5*U,H+7*S+16*U+7*X),rod(3,H+7*S+16*U+7*X,bridge+7*X),rod(3,bridge-10*X,bridge+7*X),disk(10,J,X,-11.5,-8).cut(disk(3.2,J,X,-15,10)),disk(10,J,X,2,5.5).cut(disk(3.2,J,X,-15,10)),rod(3,J-10*X+7*S,bridge-10*X),rod(3,J+4.8*X+7*S,bridge+4.8*X))
 fore=neutral(d.Compact_fore_R)
 link=link.cut(disk(3.2,H,S,-20,20))
 # Distal groove at x116 belongs to the moving drum, not to an offset root junction.
 fore=fuse(fore,disk(8.9,J,X,-2.5,1.3).cut(disk(3.2,J,X,-4,3))).cut(fuse(tor(RF,.30,J,X),disk(11,J,X,-.3,.3).cut(disk(RF,J,X,-.4,.4))))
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
  motor=V(140+sg*.6,0,0);Cfirst=motor+20*U+sg*6.2*S
  delta=Cfirst-motor;D=delta.Length;e=delta/D;perp=X.cross(e);aa=(RM-5)/D
  ns=[aa*e+t*math.sqrt(1-aa*aa)*perp for t in [-1,1]]
  nn=next(v for v in ns if (sg*X.cross(v)).dot(delta)>0)
  motornormals[sg]=nn
  M=motor+RM*nn;Qfirst=Cfirst+5*nn;Efirst=Cfirst-sg*5*S
  cp=H+sg*1.2*S;Troot=cp+sg*RR*U;Cturn=Troot+(19+sg*.6)*X-5*U
  Qturn=Cturn+5*X;Eturn=Cturn+5*U
  cable('root_'+tag+'_incoming',[Part.makeLine(M,Qfirst),arc(Cfirst,Qfirst,Efirst,X,sg),Part.makeLine(Efirst,Qturn),arc(Cturn,Qturn,Eturn,S,1),Part.makeLine(Eturn,Troot)],'shoulder')
  back=-(nn-sg*S);back.normalize();pulley('root_'+tag+'_first',Cfirst,X,'shoulder',fixedanchor,back)
  back=-X-U;back.normalize();pulley('root_'+tag+'_turn',Cturn,S,'shoulder',fixedanchor,back)
  link=link.cut(fuse(tor(RR,.30,cp,S),disk(11,cp,S,-.3,.3).cut(disk(RR,cp,S,-.4,.4))))
  add('root_'+tag+'_contact',tor(RR,CW,cp,S),'root','envelope')
  add('motor_root_'+tag+'_contact',tor(RM,CW,motor,X),'drive_root','envelope')
 if True:add('motor_fold_contact',tor(MF,CW,V(116,0,0),X),'drive_fold','envelope')
 # Outboard shaft support: smooth 3mm shaft in a nominal 683ZZ envelope.
 c=V(130,0,0)
 add('shaft_bearing',disk(3.5,c,X,-1.5,1.5).cut(disk(1.5,c,X,-2,2)),'shoulder','bearing')
 add('shaft_housing',fuse(disk(5.5,c,X,-2,2).cut(disk(3.55,c,X,-3,3)),rod(1.8,c+5*U,c+25*U),rod(1.8,c+25*U,fixedanchor)),'shoulder','support')
 # Fixed fork branches form a single printed support attached to the original arm.
 fixed=[n for n,(s,f,r) in new.items() if f=='shoulder' and r=='support']
 moving=[n for n,(s,f,r) in new.items() if f=='root' and r=='support']
 arm=fuse(neutral(d.GArmR),*(new[n][0] for n in fixed),rod(2,H-14*U+12*S,H-10*U+24*S))
 link=fuse(link,*(new[n][0] for n in moving))
 for n in fixed+moving:del new[n]
 for p in pulleys:
  c=V(*p['center']);a=V(*p['axis']);tool=disk(1.6,c,a,-7,7)
  if p['frame']=='root':link=link.cut(tool)
  else:arm=arm.cut(tool)
 link=link.cut(disk(3.2,H,S,-20,20))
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
  link=anchor('root_'+tag,link,H+sg*1.2*S,S,RR,-sg*U,'root')
 # Persist source motor bodies, extracting ONLY the two existing output rotors.
 groups={}
 for side in ['R','L']:
  lo=side.lower();h=getattr(m,'Joint1Pivot'+side);j=getattr(m,'Joint2Pivot'+side);ax=getattr(m,'Joint1Axis'+side)
  B=er(V(),X,'Motion.arm_angle_'+lo);P=B+' * '+er(h,ax,'Motion.elbow_pitch_'+lo);F=P+' * '+er(j,X,'Motion.elbow_fold_'+lo)
  for prop,expr in [('root_drive',f'arm_angle_{lo} + {RR/RM} * elbow_pitch_{lo}'),('fold_drive',f'arm_angle_{lo} + {RF/MF} * elbow_fold_{lo}')]:
   pn=prop+'_'+lo
   if pn not in m.PropertiesList:m.addProperty('App::PropertyAngle',pn,'Drive commands')
   m.setExpression(pn,expr)
  groups[side]={'root':list(getattr(m,'ElbowParts'+side)),'fore':list(getattr(m,'ForearmParts'+side)),'shoulder':[],'drive_root':[],'drive_fold':[]}
  for name,s in [('GArmLink'+side,link),('Compact_fore_'+side,fore),('GArm'+side,arm)]:
   o=d.getObject(name);o.setExpression('Placement',None);o.Placement=A.Placement();o.Shape=s if side=='R' else mirror(s);o.setExpression('Placement',B if name=='GArm'+side else P if name.startswith('GArmLink') else F)
  o=d.getObject('GElbow'+side);ss=list(neutral(o).Solids);out=max(ss,key=lambda s:max(abs(s.BoundBox.XMin),abs(s.BoundBox.XMax)));ss.remove(out);out2=max(ss,key=lambda s:max(abs(s.BoundBox.XMin),abs(s.BoundBox.XMax)));ss.remove(out2);o.Shape=Part.makeCompound(ss)
  # External shafts/capstans only. Original internals and bearing fits remain untouched.
  # Turn off old rims outside x104 and x115, retaining coaxial torque-carrying cores.
  def right(z):return z if side=='R' else mirror(z)
  out=right(out);out2=right(out2)
  out=out.cut(disk(12,V(),X,115,120).cut(disk(3,V(),X,114,121)))
  out2=out2.cut(disk(12,V(),X,104,109).cut(disk(5.8,V(),X,103,110)))
  ext=fuse(disk(4.5,V(),X,117.8,123).cut(disk(3.05,V(),X,117,119.5)),disk(1.5,V(),X,122,140.8),disk(9,V(),X,138.6,141.4))
  ext2=fuse(disk(7,V(),X,106.8,111).cut(disk(5.85,V(),X,106,108.3)),disk(5.8,V(),X,108.3,117.4).cut(disk(3.2,V(),X,108,119)),disk(12.6,V(),X,114.2,117.4).cut(disk(3.2,V(),X,113,119)))
  ext2=ext2.cut(disk(3.2,V(),X,106,119))
  for sg in [-1,1]:
   c=V(140+sg*.6,0,0)
   ext=ext.cut(fuse(tor(RM,.30,c,X),disk(11,c,X,-.3,.3).cut(disk(RM,c,X,-.4,.4))))
  c=V(116,0,0);ext2=ext2.cut(fuse(tor(MF,.30,c,X),disk(14,c,X,-.3,.3).cut(disk(MF,c,X,-.4,.4))))
  local=dict(new)
  for key,c,axis,lo,hi,fr in [('root_coupler_screw',V(118.5,0,0),U,2.7,4.5,'drive_root'),('fold_coupler_screw',V(107.5,0,0),U,5.5,7,'drive_fold')]:
   screw=disk(1,c,axis,lo,hi)
   if fr=='drive_root':ext=ext.cut(disk(.85,c,axis,lo-.1,hi+.1))
   else:ext2=ext2.cut(disk(.85,c,axis,lo-.1,hi+.1))
   local[key]=(screw,fr,'anchor')
  for sg in [-1,1]:
   tag='p' if sg>0 else 'm'
   # Local additions route into local dictionary after constructing both assemblies.
   before=set(new)
   rad=-math.cos(math.radians(20))*U+sg*math.sin(math.radians(20))*S
   ext2=anchor('motor_fold_'+tag,ext2,V(116,0,0),X,MF,rad,'drive_fold')
   ext=anchor('motor_root_'+tag,ext,V(140+sg*.6,0,0),X,RM,-motornormals[sg],'drive_root')
   for key in set(new)-before:local[key]=new[key]
   for key in set(new)-before:del new[key]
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
 m.DriveStatus='CAD validation in progress: supported bare antagonistic cord drive'
 d.recompute();d.saveAs(str(ROOT/'Ball_v8_spatial_elbows.FCStd'))
 k.update({'drive_validated':False,'groups':groups,'paths':paths,'pulleys':pulleys,'commands':dict(m.ExpressionEngine),'anchors':anchors,'radii_mm':{'root':RR,'fold':RF,'root_motor':RM,'fold_motor':MF}})
 (ROOT/'kinematics.json').write_text(json.dumps(k,indent=2));print('BUILT',len(new),flush=True)
if __name__=='__main__':build()
