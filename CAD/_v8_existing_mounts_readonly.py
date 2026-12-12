"""READ-ONLY stock ESP/Battery/Stepdown service proof on exact V8 d5/bc042.
No generator/model changes, no save and no document recompute.
"""
import os,sys,json,hashlib,math,ast
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
import v8_existing_mount_release_candidate as inherited
V=App.Vector;SRC=R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'
MODEL='d5b5b6dc0bdd3b51e34b472148edf17a8ca64df94bf7f5e676377501a43d8227';GEN='bc042baaa6d7acc2ec31e956ea6e5f32ba4359c632bbde0d14fee22fa2f24033';CHECKER='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
assert sha(SRC)==MODEL and sha(bg.__file__)==GEN and sha(R/'tools/parallel_collision.py')==CHECKER
d=App.openDocument(str(SRC));p=bg.P(d.Params);physical=set()
for node in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
ss={n:world(d.getObject(n))for n in physical};frame=ss['PendulumFrame'];r={'ready':False,'status':'running','input_sha256':MODEL,'generator_sha256':GEN,'checker_sha256':CHECKER,'audit_sha256':sha(__file__),'parts':{},'release_states':{},'batches':{},'unresolved':[],'protocols':{},'scope':'Geometric service proof; actual printed material flexibility/fatigue and hand access require physical fit test. No stock geometry is shortened or changed.'}
def record():(O/'v8_existing_mounts_readonly.json').write_text(json.dumps(r,indent=2))
def fail(kind,value,tb):r.update(ready=False,status='incomplete');r['unresolved'].append({'exception':str(value)});record();sys.__excepthook__(kind,value,tb)
sys.excepthook=fail;record()
for n in('GBoard_steck','GBoard_stepdown','Battery'):
 s=ss[n];r['parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'bounds':list((s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax))}
# Existing helper operates on REAL actual Frame material and rejoins at a
# stationary root; use only ESP and actual flat-rail Stepdown branches.
b=bg.board(p,'stepdown');r['stepdown_interface']={'tilt_deg':b['th'],'slides_vertically':bg.slides_vertically(b),'actual_source':'stepdown_stand -> '+('stepdown_columns/column_v'if bg.slides_vertically(b)else'rail_u')};assert not bg.slides_vertically(b),'This exact candidate expected45degree flat rails; do not use wrong release'

def release_existing(name,delta):
 if delta==0:return frame.copy(),None
 if name=='ESP':
  return frame.copy(),{'audit_mode':'First prove angular bottom-lip insertion on actual UNDEFORMED mount; no false tiny-ROI release'}
 if name=='Stepdown':
  out=inherited.stepdown(bg,p,frame.copy(),delta);return out,None
 B=bg.bay_geom(p);root=B['zo0']+p.battery_tongue_length;ym=(B['y0']+B['y1'])/2;tw=p.battery_tongue_width/2
 region=bg.box(B['xb']-p.battery_snap-.2,B['xo']+.1,ym-tw-.001,ym+tw+.001,B['zo0']-.1,root)
 # slits are alongZ: actual wall bends OUTWARD+X, rootZ remains fixed.
 M=App.Matrix();k=-delta/p.battery_tongue_length;M.A13=k;M.A14=-k*root
 material=frame.common(region);out=inherited.release(frame.copy(),region,M)
 return out,{'root_z_mm':root,'region_bounds':str(region.BoundBox),'actual_selected_volume':material.Volume,'selected_solids':len(material.Solids),'tip_outward_X_mm':delta,'length_mm':p.battery_tongue_length,'nominal_wall_mm':p.bay_wall,'cantilever_strain_screen':1.5*p.bay_wall*delta/p.battery_tongue_length**2}
released={}
for name,maximum in(('ESP',1.4),('Stepdown',1.2),('Battery',1.2)):
 r['release_states'][name]=[]
 for fraction in(0.,.25,.5,.75,1.):
  amount=maximum*fraction;shape,info=release_existing(name,amount);row={'amount_mm':amount,'valid':shape.isValid(),'solids':len(shape.Solids),'volume':shape.Volume,'volume_delta':shape.Volume-frame.Volume,'zero_is_exact_saved_frame':fraction==0,'detail':info};r['release_states'][name].append(row);record();assert row['valid']and row['solids']==1 and abs(row['volume_delta'])<.02
 released[name]=shape;shape.exportBrep(str(O/(name+'_released_frame.brep')));record();print('RELEASE',name,r['release_states'][name],flush=True)

def batch(label,shapes,pairs):
 rows=check_pairs(shapes,pairs,workers=2);raw=[{'a':a,'b':b,'volume':x.volume,'bounds':x.bounds}for(a,b),x in zip(pairs,rows)];hits=[x for x in raw if x['volume']>.001];r['batches'][label]={'pairs':len(raw),'complete':True,'hits':hits,'pair_volumes':raw};record();print('BATCH',label,len(pairs),'HITS',hits,flush=True)
# Unambiguous acyclic service precedence. External pole/arm hardware leaves
# before shell halves; then CNC,Stepdown,ESP. Battery is a separate branch.
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GArmRetainerR','GArmRetainerL','GOutputSpacerR','GOutputSpacerL'}
# Stepdown exits its ACTUAL flat rails in -localu/global-X, CNC already out.
sh=dict(ss);sh['releasedFrame']=released['Stepdown'];pairs=[]
for distance in(0.,.2,.5,1.,2.,4.,8.,16.,32.,48.,64.,80.):
 key='stepdown-u'+str(distance);s=ss['GBoard_stepdown'].copy();s.translate(V(-distance,0,0));sh[key]=s
 for other in physical-external-{'GBoard_stepdown','GBoard_cnc','PendulumFrame'}:pairs.append((key,other))
 pairs.append((key,'releasedFrame'))
batch('Stepdown_minusU_CNC_off',sh,pairs)
r['protocols']['Stepdown']={'pre_remove':sorted(external|{'GBoard_cnc'}),'release':'Actual negative-v rail sheared outward1.2mm with its +u root fixed; all material retained','withdrawal':'-localu/global-X 0..80mm','reverse_for_assembly':True}
# ESP follows its existing bottom-lip/top-snap design: hinge top outward,
# lift the bottom above its lip, then withdraw along +board-normal.
b=bg.board(p,'steck');rotation=bg.rot(b['th']);uc,hw,ve0,ve1,e0,e1=bg.esp_geom(p);pivot=rotation.multVec(V(uc,ve0-.5,e1));axis=V(1,0,0);sh=dict(ss);sh['releasedFrame']=released['ESP'];pairs=[];poses=[]
for angle in(0.,1.,2.,5.,8.,12.,15.):poses.append(('tilt'+str(angle),angle,0.,0.))
for lift in(.2,.5,1.,1.5,2.,3.):poses.append(('lift'+str(lift),15.,lift,0.))
for distance in(.2,.5,1.,2.,4.,8.,16.,24.,40.,60.):poses.append(('normal'+str(distance),15.,3.,distance))
for key,angle,lift,normal in poses:
 s=ss['GBoard_steck'].copy();s.rotate(pivot,axis,angle);s.translate(rotation.Rotation.multVec(V(0,lift,normal)));sh[key]=s
 for other in physical-external-{'GBoard_cnc','GBoard_stepdown','GBoard_steck','PendulumFrame'}:pairs.append((key,other))
 pairs.append((key,'releasedFrame'))
batch('ESP_bottom_lip_hinge_then_lift_then_normal',sh,pairs)
r['protocols']['ESP']={'pre_remove':sorted(external|{'GBoard_cnc','GBoard_stepdown'}),'release':'Actual nominal Frame; angular insertion first, without any material deformation','hinge_axis_world':list(axis),'pivot_world_mm':list(pivot),'rotation_deg':15.,'lift_localv_mm':3.,'withdrawal_local_normal_mm':60.,'reverse_for_assembly':True}
# Battery: electrical plug is disconnected first; keep its actual housings
# present as conservative blockers. No other internal part is removed.
sh=dict(ss);sh['releasedFrame']=released['Battery'];pairs=[]
for distance in(0.,.2,.5,1.,2.,4.,8.,16.,32.,48.,64.,80.,100.):
 key='battery-down'+str(distance);s=ss['Battery'].copy();s.translate(V(0,0,-distance));sh[key]=s
 for other in physical-external-{'Battery','PendulumFrame'}:pairs.append((key,other))
 pairs.append((key,'releasedFrame'))
batch('Battery_minusZ_actual_tongue_outX',sh,pairs)
r['protocols']['Battery']={'pre_remove':sorted(external),'electrical_precondition':'RemoveXT60gate and unplug before removing pack; housings conservatively remain in geometric blockers','release':'actual+x-wall tongue outward+X1.2mm, rootZ=zo0+15mm fixed','withdrawal_world_mm':[0,0,-100],'reverse_for_assembly':True}
# Acyclic shell-off removal graph, independent battery branch.
r['order_edges']=[['external_arm_retainers','arms'],['arms','output_spacers'],['output_spacers','shells_with_bearings_adapters'],['shells_with_bearings_adapters','CNC'],['CNC','Stepdown'],['Stepdown','ESP'],['shells_with_bearings_adapters','XT60gate'],['XT60gate','unplug_XT60'],['unplug_XT60','Battery']]
r['input_unchanged']=sha(SRC)==MODEL and sha(bg.__file__)==GEN;r['ready']=r['input_unchanged']and all(not x['hits']for x in r['batches'].values());r['status']='passed'if r['ready']else'failed';record();print('READONLY V8 EXISTING MOUNTS',r['ready'],flush=True)
