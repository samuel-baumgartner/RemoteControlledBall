"""Three bounded whole-main-spool alternatives; no source/native writes."""
import os,sys,json,ast,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'revision_practical_v8/direct_frame_proof/preflight_inputs.FCStd'));p=b.P(d.Params);ct={}
for node in ast.parse((R/'_v8_practical.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(node.value))
physical=ct['PRINTED']|ct['HARDWARE']
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
ss={n:world(n)for n in physical};bg=ss['PendulumFrame'].cut(d.GCableRibs.Shape.copy(),1e-8);sh=dict(ss);pairs=[];r={'ready':False,'layouts':{},'batches':{},'preflight_only':True}
def write():(O/'bounded_roof_finish.json').write_text(json.dumps(r,indent=2))
def spool(x,y0,y1,floor,base,flange=5.):
 return b.winder(p,'y',V(x,(y0+y1)/2,0),y1-y0,base,floor+5.).fuse(b.sf_stadium(x,y0,y1,flange,floor-1.,floor))
def wrap(x,y0,y1,z):
 rr=4.3;P=V(x+rr,y0,z);path=Part.Wire([Part.makeLine(P,V(x+rr,y1,z)),Part.Arc(V(x+rr,y1,z),V(x,y1+rr,z),V(x-rr,y1,z)).toShape(),Part.makeLine(V(x-rr,y1,z),V(x-rr,y0,z)),Part.Arc(V(x-rr,y0,z),V(x,y0-rr,z),P).toShape()]);return path.makePipeShell([Part.Wire([Part.makeCircle(1.1,P,V(0,1,0))])],True,False)
sideSpecs=[('R',45.5,10.75,26.75,44.),('L',-45.5,10.75,26.75,44.)];sides=[];sideBands=[];sideWires=[]
for name,x,y0,y1,floor in sideSpecs:
 q=spool(x,y0,y1,floor,math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+3)**2)-.5,5.4);sh['side'+name]=q;sides.append('side'+name)
 sh['sideBand'+name]=b.sf_stadium(x,y0,y1,5.55,floor+.1,floor+4.9).cut(b.sf_stadium(x,y0,y1,3.15,floor,floor+5.));sideBands.append('sideBand'+name)
 for level in(1.3,3.7):
  key='sideWire'+name+str(level);sh[key]=wrap(x,y0,y1,floor+level);sideWires.append(key)
F=b.frame_refs(p);rawfloor=F['main_top']+p.main_winder_height-5.
layouts=[('original_tilted_roof',0.,-15.7,-3.7,rawfloor,p.main_tilt)]
for tag,x,y0,y1,floor,angle in layouts:
 base=F['main_top']-1. if angle else math.sqrt(p.side_holder_radius**2-(max(abs(y0),abs(y1))+3)**2)-.5
 raw=spool(x,y0,y1,floor,base);q=b.rx(raw,angle);sh[tag+'Main']=q;work=b.rx(raw.common(b.box(x-11,x+11,y0-11,y1+11,floor-1.001,floor+14)),angle);sh[tag+'Working']=work
 band=b.rx(b.sf_stadium(x,y0,y1,5.55,floor+.1,floor+4.9).cut(b.sf_stadium(x,y0,y1,3.15,floor,floor+5.)),angle);sh[tag+'Band']=band
 frame=bg.fuse(q)
 for key in sides:frame=frame.fuse(sh[key])
 sh[tag+'Frame']=frame;r['layouts'][tag]={'x':x,'y0':y0,'y1':y1,'floor':floor,'tilt_deg':angle,'full_body_bounds':str(q.BoundBox),'existing_frame_root_overlap_mm3':q.common(bg,1e-8).Volume,'hits':[]}
 pairs.extend((tag+'Main',n)for n in physical-{'PendulumFrame'})
 pairs.append((tag+'Band',tag+'Frame'));pairs.extend((key,tag+'Frame')for key in sideBands+sideWires)
 for level in(1.3,3.7):
  key=tag+'Wire'+str(level);sh[key]=b.rx(wrap(x,y0,y1,floor+level),angle);pairs.extend((key,n)for n in physical-{'PendulumFrame'});pairs.append((key,tag+'Frame'))
 for side,sg in(('R',1),('L',-1)):
  for n in('SideMotor'+side,'GArmPinion'+side,'GArmLid'+side):
   for z in(0.,.2,1.,2.,4.,8.,12.,20.,30.,40.,50.,60.,70.,85.):
    a=b.sf_lid_released(p,sg,1.3)if n.startswith('GArmLid')else ss[n].copy();a.translate(V(0,0,z));key=tag+n+str(z);sh[key]=a;pairs.append((key,tag+'Frame'))
 for dist in(0.,.2,1.,2.,4.,8.,12.,16.,24.,32.,40.,60.,85.):
  for n in('MainMotor','MainGear'):
   a=ss[n].copy();a.translate(A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-dist,0)));key=tag+n+'entry'+str(dist);sh[key]=a;pairs.append((key,tag+'Main'))
# A connected2mm wire and1.3mm pick have an actual open lay-in path.
for tag,x,y0,y1,floor,angle in layouts:
 for radius in(.65,1.1):
  point=A.Rotation(V(1,0,0),angle).multVec(V(x,y1+4.3,floor+1.3));direction=A.Rotation(V(1,0,0),angle).multVec(V(0,1,0));key=tag+'OpenLayIn'+str(radius);sh[key]=Part.makeCylinder(radius,20.,point,direction);pairs.append((key,tag+'Frame'));pairs.extend((key,n)for n in physical-{'PendulumFrame','ShellRightJ','ShellLeftJ'})
for name,x,y0,y1,floor in sideSpecs:
 sg=1 if name=='R'else -1
 for radius in(.65,1.1):
  key='SideOpenLayIn'+name+str(radius);sh[key]=Part.makeCylinder(radius,35.,V(x+sg*4.3,(y0+y1)/2,floor+1.3),V(sg,0,0));pairs.extend((key,n)for n in physical-{'PendulumFrame','ShellRightJ','ShellLeftJ'});pairs.append((key,tag+'Frame'))
# Existing proven continuous restricted-angle hulls, not a false full360 ring.
envs=b.sf_planar_swing_envelopes(p)
for tag,_,_,_,_,_ in layouts:
 for name,q in envs:
  key='actualLimitedWS'+name;sh[key]=q;pairs.extend((key,target)for target in[tag+'Working',tag+'Band',tag+'Wire1.3',tag+'Wire3.7'])
write();rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.02]
for tag,*_ in layouts:
 r['layouts'][tag]['hits']=[q for q in hits if tag in q['a']or tag in q['b']];r['layouts'][tag]['passed']=not r['layouts'][tag]['hits']and r['layouts'][tag]['existing_frame_root_overlap_mm3']>.01
r.update(rows=rows,hits=hits,pair_count=len(rows),ready=any(q['passed']for q in r['layouts'].values()));write();print('BOUNDED_SPOOL_LAYOUTS',[(n,q['passed'],len(q['hits']))for n,q in r['layouts'].items()],flush=True)
