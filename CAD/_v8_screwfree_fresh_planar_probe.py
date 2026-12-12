"""Limited-angle simple-cutter correction of the reproduced V8 sweep-cut failure."""
import os,sys,json,hashlib,zipfile,time
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/diagnostic_014512/Ball_v8_failed_recompute.FCStd'));p=bg.P(d.Params)
base=d.PendulumTrimmed.Shape.copy();print('FRESH_LINKS',[(o.Name,str(o.State))for o in d.PendulumFrame.OutList],flush=True)
def hull(points):
 pts=sorted(set((round(x,10),round(z,10))for x,z in points))
 def cross(o,a,b):return(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
 halves=[]
 for sequence in(pts,list(reversed(pts))):
  half=[]
  for point in sequence:
   while len(half)>=2 and cross(half[-2],half[-1],point)<=1e-10:half.pop()
   half.append(point)
  halves.append(half[:-1])
 return halves[0]+halves[1]
t=time.time();tools=bg.sf_simple_swing_tools(p);angles=bg.sf_simple_swing_angles(p,tools);envelopes={}
import math
for name,tool in tools:
 bb=tool.BoundBox;points=[]
 for angle in angles:
  c=math.cos(math.radians(angle));sn=math.sin(math.radians(angle))
  for x in(bb.XMin,bb.XMax):
   for zz in(bb.ZMin,bb.ZMax):points.append((x*c-zz*sn,x*sn+zz*c))
 loop=hull(points);vectors=[App.Vector(x,bb.YMin,z)for x,z in loop]
 cutter=Part.Face(Part.makePolygon(vectors+[vectors[0]])).extrude(App.Vector(0,bb.YMax-bb.YMin,0))
 assert cutter.isValid()and len(cutter.Solids)==1 and cutter.Volume>0,name
 previous=base.Volume;base=base.cut(cutter);assert base.isValid()and base.Volume>=0 and base.Volume<=previous+.01,name
 envelopes[name]=cutter
 print('PLANAR_CUT',name,'faces',len(cutter.Faces),'remaining',base.Volume,'seconds',time.time()-t,flush=True)
print('PLANAR_CUT_COMPLETE',time.time()-t,base.Volume,flush=True)
base=base.cut(bg.sf_main_fork_slots(p))
for sh in(d.GMainLatchHooks.Shape,d.GCapMounts.Shape,bg.sf_main_fork_receiver(p),d.GSidePinionForkR.Shape,d.GSidePinionForkL.Shape,bg.sf_lid_counterfaces(p),bg.sf_pcb_bridges(p)):base=base.fuse(sh.copy())
base=base.cut(bg.switch_keepout(p)).cut(bg.sf_lid_slots(p))
base.exportBrep(str(O/'fresh_corrected_frame.brep'))
r={'source_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256((R/'tools/parallel_collision.py').read_bytes()).hexdigest(),'frame':{'valid':base.isValid(),'solids':len(base.Solids),'volumes':[s.Volume for s in base.Solids]},'samples':[]}
print('FRAME',r['frame'],flush=True)
sh={'frame':base};pairs=[]
for angle in list(range(-90,91,3))+[-88.5,-73.5,-58.5,-28.5,-1.5,1.5,28.5,58.5,73.5,88.5]:
 for name in('BatteryCase','WSMotor','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'):
  k=name+'@'+str(angle);sh[k]=bg.ry(d.getObject(name).Shape.copy(),angle);pairs.append((k,'frame'))
rr=check_pairs(sh,pairs,workers=3)
for pair,row in zip(pairs,rr):
 if row.volume>.001:print('REMAINING',pair,row.volume,row.bounds,flush=True)
 r['samples'].append({'pair':pair,'volume':row.volume,'bounds':row.bounds})
r['witnesses']=[]
for item in json.loads((R/'screwfree_v8/peer_v8_diagnostics/v8_bare_cut_peer.json').read_text())['strict_points']:
 point=App.Vector(*item['point']);inside=base.isInside(point,1e-7,False);r['witnesses'].append({'point':item['point'],'inside':inside})
sh={'frame':base};pairs=[]
for axis,vec in [('u',App.Vector(1,0,0)),('v',App.Vector(0,1,0)),('n',App.Vector(0,0,1))]:
 for sign in(-1,1):
  key=axis+str(sign);shape=d.GBoard_stepdown.Shape.copy();shape.translate(bg.rot(float(d.Params.stepdown_tilt)).Rotation.multVec(vec*sign*.8));sh[key]=shape;pairs.append((key,'frame'))
rr=check_pairs(sh,pairs,workers=3);r['pcb_restraint']=[{'direction':pair[0],'common':row.volume}for pair,row in zip(pairs,rr)]
print('PCB_RESTRAINT',r['pcb_restraint'],flush=True)
rr=check_pairs({'frame':base,'stub':bg.stub(p)},[('stub','frame')],workers=1);r['fixed_stub_missing']=bg.stub(p).Volume-rr[0].volume
r['small_hardware_restraint']=[]
for name in('GBoard_cnc','GBoard_steck','Battery','GXT60','GSwitchA','GSwitchB'):
 sh={'frame':base};pairs=[]
 for axis in range(3):
  for sign in(-1,1):
   key=str(axis)+':'+str(sign);delta=[0,0,0];delta[axis]=sign*.8;shape=d.getObject(name).Shape.copy();shape.translate(App.Vector(*delta));sh[key]=shape;pairs.append((key,'frame'))
 rows=check_pairs(sh,pairs,workers=3)
 for pair,row in zip(pairs,rows):r['small_hardware_restraint'].append({'part':name,'direction':pair[0],'common':row.volume})
print('SMALL_HARDWARE_RESTRAINT',r['small_hardware_restraint'],flush=True)
r['ready']=r['frame']['valid']and r['frame']['solids']==1 and all(x['volume']<.001 for x in r['samples'])and all(not x['inside']for x in r['witnesses'])and all(x['common']>.001 for x in r['pcb_restraint'])and r['fixed_stub_missing']<.001
(O/'fresh_planar_cut_probe.json').write_text(json.dumps(r,indent=2));print('PLANAR_READY',r['ready'],flush=True)
