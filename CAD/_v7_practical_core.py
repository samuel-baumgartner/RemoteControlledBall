"""Exact V7 integral-retention delta, actual release and affected assembly checks."""
import os,sys,json,ast,hashlib,itertools,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_practical_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
physical=set()
for node in ast.parse((R/'_v7_practical.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
sh={n:world(n)for n in physical};frame=sh['PendulumFrame'];a=b.integral_xt_dimensions(p);r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'batches':{},'release_states':{},'retention_basis':{'main_pinion':'User-tested press fit; metal shaft/bore geometry preserved exactly. No geometric axial catch or predicted holding force claimed.'}}
def write():(O/'practical_core.json').write_text(json.dumps(r,indent=2))
def batch(label,pairs,positive=False,threshold=.01):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':x,'b':y,'volume':v.volume,'bounds':v.bounds}for(x,y),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']<=.001]if positive else[q for q in rows if q['volume']>threshold]
 r['batches'][label]={'complete':len(rows)==len(pairs),'count':len(rows),'rows':rows,'hits':hits};write();print(label,'pairs',len(rows),'HITS',hits[:5],flush=True)
# Complete fresh static batch is persisted separately in practical_audit.json.
# Extract only complete actual cantilever material below the fixed roof roots.
# Apply determinant-one shear to that real saved material, not a deleted hook.
def release(rel):
 q=frame.copy();root=a['root']-.25
 for sign in(-1,1):
  xa,xb=sorted((a['x']+sign*6.25,a['x']+sign*(a['inner']+a['thickness']+2.4)))
  region=b.box(xa,xb,a['y']-a['half_width']-.01,a['y']+a['half_width']+.01,a['tip']-.01,root)
  material=q.common(b.integral_xt_leaf(p,sign).common(region));fixed=q.cut(material);M=A.Matrix();k=-sign*rel/(root-a['tip']);M.A13=k;M.A14=-k*root;warped=material.transformGeometry(M)
  r.setdefault('actual_leaf_material',[]).append({'sign':sign,'release':rel,'input':material.Volume,'warped':warped.Volume,'overlap_fixed':fixed.common(warped).Volume})
  q=fixed.fuse(warped)
 return q
for rel in(0.,.45,.9,1.35,1.8):
 q=release(rel);r['release_states'][str(rel)]={'valid':q.isValid(),'solids':len(q.Solids),'volume_delta':q.Volume-frame.Volume};sh['released'+str(rel)]=q
 assert q.isValid()and len(q.Solids)==1 and abs(q.Volume-frame.Volume)<.02,r['release_states']
pairs=[]
for rel in(0.,.45,.9,1.35,1.8):pairs.append(('GXT60','released'+str(rel)))
batch('actual_release_clear_at_seated_plug',pairs)
external={'ShellRightJ','ShellLeftJ','GArmR','GArmL','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}
# Boards and WS module are removed for connector/pack service; complete side
# modules may remain installed. The mating half is conservatively retained.
service_absent=external
pairs=[]
for dist in(0.,.2,.5,1.,2.,3.,5.,8.,12.,20.,30.,50.,70.):
 n='plug_entry'+str(dist);q=sh['GXT60'].copy();q.translate(V(0,0,-dist));sh[n]=q
 for other in physical-service_absent-{'GXT60','PendulumFrame'}:pairs.append((n,other))
 pairs.append((n,'released1.8'))
batch('complete_stock_mated_plug_entry_from_below',pairs)
pairs=[]
for axis in range(3):
 for sg in(-1,1):
  n='plug_capture'+str(axis)+str(sg);q=sh['GXT60'].copy();q.translate(V(*(sg*.5 if j==axis else 0 for j in range(3))));sh[n]=q;pairs.append((n,'PendulumFrame'))
batch('stock_connector_six_direction_capture',pairs,True)
# Two actual3mm leads lie side-by-side in X, not a round6mm tube forced
# through the5.9mmY roof window. Long entry rays cover the30mm service stroke.
pairs=[];r['entry_lead_assumptions']={'diameter_mm':3.,'side_by_side_X_offsets_mm':[-3.5,3.5],'upper_window_mm':[12.8,5.9],'flexible_service_slack':'User confirmed short-side exit and sufficient free lead; arrange available slack externally before insertion.'}
for dx in(-3.5,3.5):
 n='entry_lead'+str(dx);sh[n]=Part.makeCylinder(1.5,60,V(a['x']+dx,a['y'],-52.),V(0,0,1));pairs.append((n,'PendulumFrame'))
 for other in physical-external-{'GXT60','PendulumFrame'}:pairs.append((n,other))
batch('two_actual_3mm_leads_through_open_upper_window',pairs)
# Exterior support and release-tool routes before hardware, around the open
# 5.6mm-wide leaves. The 1.3mm tool approaches from -Y and can move outward.
pairs=[];r['tool_routes']=[]
for sg in(-1,1):
 for rel in(0.,.45,.9,1.35,1.8):
  root=a['root']-.25;z=a['tip']+.15;k=-sg*rel/(root-a['tip']);shift=k*(z-root)
  x=a['x']+sg*(6.35-.8)+shift
  n='release_tool'+str(sg)+str(rel);q=Part.makeCylinder(.65,45,V(x,a['y']-a['half_width']-45.2,z),V(0,1,0));sh[n]=q;pairs.append((n,'released'+str(rel)))
  for other in physical-service_absent-{'PendulumFrame'}:pairs.append((n,other))
  r['tool_routes'].append({'name':n,'x':x,'z':z,'diameter':1.3,'approach':'-Y exterior toward inner end of free hook; ends0.2mm before front face'})
 # Frame X-up underside of each leaf is open to the same exterior approach.
 for z in(a['tip']+3,a['tip']+10,a['root']-3):
  x=a['x']+sg*a['inner']-(a['thickness']if sg<0 else 0.)
  stand=x-.85 if sg<0 else a['x']+6.35-.85
  n='leaf_support_riser'+str(sg)+str(z);sh[n]=Part.makeCylinder(.65,z+100,V(stand,a['y'],-100),V(0,0,1));pairs.append((n,'PendulumFrame'))
  n='leaf_support_pick'+str(sg)+str(z);sh[n]=Part.makeCylinder(.65,x-.2-stand,V(stand,a['y'],z),V(1,0,0));pairs.append((n,'PendulumFrame'));r['tool_routes'].append({'name':n,'x':x,'z':z,'diameter':1.3,'approach':'open -Z riser then +X into leaf underside; ends0.2mm before -X face'})
batch('support_and_release_tool_corridors',pairs)
# Existing battery enters from below through its actual rooted bay tongue.
# Main and electronics/WS are installed after pack for the checked route.
B=b.bay_geom(p);ym=(B['y0']+B['y1'])/2;root=B['zo0']+p.battery_tongue_length;reg=b.box(p.battery_x+B['xb']-p.battery_snap-.2,p.battery_x+B['xo']+.1,ym-p.battery_tongue_width/2-.001,ym+p.battery_tongue_width/2+.001,B['zo0']-.1,root)
mat=frame.common(reg);M=A.Matrix();k=-1.2/(root-B['zo0']);M.A13=k;M.A14=-k*root;released_battery=frame.cut(reg).fuse(mat.transformGeometry(M));assert released_battery.isValid()and len(released_battery.Solids)==1 and abs(released_battery.Volume-frame.Volume)<.02
sh['battery_released_frame']=released_battery;pairs=[]
for dist in(0.,.2,.5,1.,2.,3.,5.,10.,20.,40.,70.,100.):
 n='battery_entry'+str(dist);q=sh['Battery'].copy();q.translate(V(0,0,-dist));sh[n]=q;pairs.append((n,'battery_released_frame'))
 for other in physical-service_absent-{'Battery','PendulumFrame','MainMotor','MainGear','GXT60'}:pairs.append((n,other))
batch('shifted_pack_entry_actual_rooted_bay_release',pairs)
# Main insertion's unchanged real wall tongues, with the frame's new XT and
# shifted bay included in every pair. No separate pinion key is required.
def main_release(delta):
 local=b.rx(frame,-p.main_tilt);mr,c,w,zi,zo,yo,yedge=b.main_geom(p);rooty=yedge+p.latch_length;yc=yo-c
 for sign in(-1,1):
  za,zb=(-zo-.1,-zi+p.latch_hook_depth+.2)if sign<0 else(zi-p.latch_hook_depth-.2,zo+.1)
  reg=b.box(p.main_latch_x-p.latch_tongue_width/2,p.main_latch_x+p.latch_tongue_width/2,yedge-.1,rooty,za,zb);mat=local.common(reg);fixed=local.cut(reg);M=A.Matrix();k=-sign*delta/(rooty-yc);M.A32=k;M.A34=-k*rooty;local=fixed.fuse(mat.transformGeometry(M))
 return b.rx(local,p.main_tilt)
sh['main_released_frame']=main_release(1.8);assert sh['main_released_frame'].isValid()and len(sh['main_released_frame'].Solids)==1 and abs(sh['main_released_frame'].Volume-frame.Volume)<.02
pairs=[];axis=A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-1,0))
for dist in(0.,.25,.5,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
 n='main_entry'+str(dist);q=Part.makeCompound([sh['MainMotor'],sh['MainGear']]);q.translate(axis*dist);sh[n]=q;pairs.append((n,'main_released_frame'))
 for other in physical-external-{'MainMotor','MainGear','PendulumFrame','GBoard_cnc'}:pairs.append((n,other))
batch('main_motor_and_tested_pressfit_pinion_entry',pairs)
r['scope']='Exact static, rooted-release, stock assembly and open tool paths; independent bounded-motion inheritance proof is CAD/_v7_integral_delta.py.'
r['ready']=all(x['complete']and not x['hits']for x in r['batches'].values());write();print('V7_INTEGRAL_CORE_READY',r['ready'],flush=True)
