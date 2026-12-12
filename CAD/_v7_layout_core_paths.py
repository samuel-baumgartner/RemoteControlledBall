"""Actual changed main drive/lids, fixed-sleeve wire and capture paths."""
import os,sys,json,ast,hashlib,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/os.environ.get('V7_LAYOUT_NATIVE','revision_layout_v7/candidate/Ball_v7.FCStd');d=A.openDocument(str(src));p=b.P(d.Params)
physical=set()
for node in ast.parse((R/'_v7_layout.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
sh={n:world(n)for n in physical};r={'ready':False,'diagnostic_only':src.parent.name!='candidate','candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'batches':{},'states':{}}
def write():(O/'layout_core_paths.json').write_text(json.dumps(r,indent=2))
def batch(label,pairs,positive=False):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if(q['volume']<=.001 if positive else q['volume']>.01)];r['batches'][label]={'complete':len(rows)==len(pairs),'rows':rows,'hits':hits};write()
external={'ShellRightJ','ShellLeftJ','GArmR','GArmL','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}
# Actual rooted support material bends; named hooks are never deleted to
# declare an insertion path clear. CNC is removed for main-motor service.
frame=sh['PendulumFrame']
def motor_release(delta):
 if delta==0:return frame.copy()
 local=b.rx(frame,-p.main_tilt);mr,c,w,zi,zo,yo,yedge=b.main_geom(p);rooty=yedge+p.latch_length;yc=yo-c
 for sign in(-1,1):
  za,zb=(-zo-.1,-zi+p.latch_hook_depth+.2)if sign<0 else(zi-p.latch_hook_depth-.2,zo+.1)
  region=b.box(p.main_latch_x-p.latch_tongue_width/2,p.main_latch_x+p.latch_tongue_width/2,yedge-.1,rooty,za,zb)
  material=local.common(region);fixed=local.cut(region);M=A.Matrix();k=-sign*delta/(rooty-yc);M.A32=k;M.A34=-k*rooty
  warped=material.transformGeometry(M);r.setdefault('release_diagnostics',[]).append({'stage':'upper'if sign>0 else'lower','delta':delta,'input_material':material.Volume,'warped_material':warped.Volume,'fixed_overlap':fixed.common(warped).Volume})
  local=fixed.fuse(warped)
 return b.rx(local,p.main_tilt)
for rel in(0.,.45,.9,1.35,1.8):
 q=motor_release(rel);r['states']['main'+str(rel)]={'valid':q.isValid(),'solids':len(q.Solids),'volume_mm3':q.Volume,'volume_delta_mm3':q.Volume-frame.Volume}
 write()
 if not q.isValid()or len(q.Solids)!=1 or abs(q.Volume-frame.Volume)>.02:
  if not r['diagnostic_only']:raise RuntimeError('Actual main release invalid '+str(r['states']['main'+str(rel)]))
sh['main_released_frame']=q
r['main_release']={'min_hook_clearance_deflection_mm':1.8,'tongue_thickness_mm':p.latch_tongue_thickness,'free_length_mm':p.latch_length,'approx_surface_strain':1.5*p.latch_tongue_thickness*1.8/p.latch_length**2,'service_first_remove':'CNC board; shells and external arms already off'}
pairs=[];axis=A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-1,0))
for dist in(0.,.25,.5,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
 key='main_module'+str(dist);sh[key]=Part.makeCompound([sh['MainMotor'],sh['MainGear']]);sh[key].translate(axis*dist)
 for other in physical-external-{'MainMotor','MainGear','GMainFork','PendulumFrame','GBoard_cnc'}:pairs.append((key,other))
 pairs.append((key,'main_released_frame'))
batch('main_module_entry_actual_rooted_release',pairs)
# Mainfork actual fixed-root released leaf, slides in from open+Y.
pairs=[]
for dist in(0.,.3,.5,1.,2.,3.,5.,10.,20.,35.,50.,70.):
 key='fork_entry'+str(dist);sh[key]=b.sf_main_fork(p,.9);sh[key].translate(V(0,dist,0))
 for other in physical-external-{'GMainFork'}:pairs.append((key,other))
batch('main_fork_entry',pairs)
# Every lift direction must hit actual printed retention.
pairs=[]
for sign in(-1,1):
 for dist in(.5,1.,2.):
  key='main_escape'+str(sign)+str(dist);sh[key]=sh['MainMotor'].copy();sh[key].translate(axis*(sign*dist));pairs.append((key,'PendulumFrame'))
for dx in(-1.,1.):
 key='motor_axial'+str(dx);sh[key]=sh['MainMotor'].copy();sh[key].translate(V(dx,0,0));pairs.append((key,'PendulumFrame'))
batch('main_motor_capture',pairs,True)
# Lid actual connected release and motor lift captures; seated main remains.
pairs=[]
for side,sx in [('R',1),('L',-1)]:
 for rel in(0.,.3,.6,.9,1.3):
  q=b.arm_lid(p,sx,rel);r['states'][side+str(rel)]={'valid':q.isValid(),'solids':len(q.Solids),'volume_mm3':q.Volume}
 for lift in(0.,.2,.5,1.,2.,3.,5.,10.,20.,35.,50.,70.):
  key='lid_entry'+side+str(lift);sh[key]=b.arm_lid(p,sx,1.3);sh[key].translate(V(0,0,lift))
  for other in physical-external-{'GArmLid'+side,'MainMotor','MainGear','GMainFork','GBoard_cnc'}:pairs.append((key,other))
batch('lids_before_main_drive',pairs)
pairs=[]
for side in('R','L'):
 for lift in(.25,.5,1.,2.):
  key='motor_lift'+side+str(lift);sh[key]=sh['SideMotor'+side].copy();sh[key].translate(V(0,0,lift));pairs.append((key,'GArmLid'+side))
batch('retained_side_motor_lift_capture',pairs,True)
r['ready']=all(q['valid']and q['solids']==1 for q in r['states'].values())and all(q['complete']and not q['hits']for q in r['batches'].values());r['remaining_gate']='Battery-to-XTwire path requires separate envelope evidence';write()
print('CORE PATHS',r['ready'],[(k,len(q['hits']))for k,q in r['batches'].items()],flush=True)
