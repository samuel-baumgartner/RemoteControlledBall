"""Signed3mm3WSslot delta and full actual motor/cradle/sun assembly sequence."""
import os,sys,json,math,hashlib,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_simple,ballgen7_layout as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_layout_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
oldpath=R/'Ball_v7.FCStd';assert hashlib.sha256(oldpath.read_bytes()).hexdigest()=='ec0f8b5297ca2edc3d17030c3d99a4eeff4489beccdbbcb6006967b7ea85b6e1';old=A.openDocument(str(oldpath));op=b.P(old.Params)
def world(doc,n):
 o=doc.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
physical=set()
for node in ast.parse((R/'_v7_layout.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
sh={n:world(d,n)for n in physical};case=sh['BatteryCase'];previous=world(old,'BatteryCase');removed=previous.cut(case);added=case.cut(previous);delta_tool=b.arm_snap_cuts0(p).cut(b.arm_snap_cuts0(op));expected=previous.common(delta_tool)
r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'signed_material':{'old_minus_new_mm3':removed.Volume,'new_minus_old_mm3':added.Volume,'removed_outside_slot_extension_mm3':removed.cut(expected).Volume,'expected_not_removed_mm3':expected.cut(removed).Volume,'local_removed_solids':[{'volume_mm3':q.Volume,'com_mm':list(q.CenterOfMass),'bounds_mm':[q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax]}for q in removed.Solids],'old_slit_mm':op.latch_slit,'new_slit_mm':p.latch_slit,'active_tongue_thickness_mm':p.latch_tongue_thickness,'active_y_ranges_mm':b.arm_snap_y_ranges(p)},'batches':{},'unexpected':[]}
assert abs(removed.Volume-3.)<.001 and added.Volume<.001 and removed.cut(expected).Volume<.001 and expected.cut(removed).Volume<.001
def write():(O/'layout_ws_assembly.json').write_text(json.dumps(r,indent=2))
def batch(label,pairs,positive=False,allow_sun_snap=False):
 values=check_pairs(sh,pairs,workers=2);rows=[];hits=[]
 for(a,bb),v in zip(pairs,values):
  row={'a':a,'b':bb,'volume_mm3':v.volume,'bounds':v.bounds};rows.append(row)
  bad=v.volume<=.001 if positive else v.volume>.01
  if bad and allow_sun_snap and bb=='PendulumFrame'and v.volume<3.8:
   common=sh[a].common(sh[bb]);g=b.ws_geom(p);region=Part.makeCylinder(p.ws_key_radius+.2,g['gy1']+20.,V(0,0,0),V(0,1,0))
   if common.cut(region).Volume<.001:row['bounded_contact']='unchanged fixedsun splitridge; keyed stub region only';bad=False
  if bad:hits.append(row)
 r['batches'][label]={'complete':len(values)==len(pairs),'count':len(values),'rows':rows,'hits':hits};r['unexpected'] +=[{'batch':label,**q}for q in hits];write()
# On bench: empty cradle captures the pinion through its openlower Ufork.
pairs=[]
for dz in(0.,.2,.5,1.,2.,4.,8.,16.,32.,60.):
 key='pinion_into_empty_cradle'+str(dz);sh[key]=sh['WSGearPrint'].copy();sh[key].translate(V(0,0,-dz));pairs.append((key,'BatteryCase'))
batch('bench_pinion_from_below',pairs)
# The motor then enters along its ownshaft, so its bottomchamfer staysabove
# the positive hooks; no large plastic clip spreading is needed.
pairs=[]
for dy in(0.,.2,.5,1.,2.,4.,8.,16.,32.,60.,90.):
 key='bare_motor_axial'+str(dy);sh[key]=sh['WSMotor'].copy();sh[key].translate(V(0,-dy,0))
 for other in('BatteryCase','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'):pairs.append((key,other))
batch('bench_motor_from_rear_minusY',pairs)
# Loaded module mountsfrom+Y ontoactualfixedstub; sunoff untilseated.
ws={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'}
external={'ShellRightJ','ShellLeftJ','GArmR','GArmL','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}
pairs=[]
for dy in(0.,.2,.5,1.,2.,4.,8.,16.,32.,60.,90.):
 for n in ws:
  key='loaded_cradle'+str(dy)+n;sh[key]=sh[n].copy();sh[key].translate(V(0,dy,0))
  for other in physical-ws-external-{'GArmPlateR','GWSRetainerClip','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,other))
batch('whole_loaded_cradle_onto_saved_stub',pairs)
# Actual fixedsun/key slideslast; retain the existing deliberatelysplit ridge.
pairs=[]
for dy in(0.,.2,.5,1.,2.,4.,8.,16.,32.,60.):
 key='fixed_sun_entry'+str(dy);sh[key]=sh['GArmPlateR'].copy();sh[key].translate(V(0,dy,0))
 for other in physical-external-{'GArmPlateR','GWSRetainerClip','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,other))
batch('fixed_sun_key_after_loaded_cradle',pairs)
# The entire new key arms shear about the real fixed roots; no material is deleted.
r['retainer_states']=[]
for rel in(0.,.1,.2,.3,.4):
 q=b.layout_ws_retainer(p,rel);state={'tip_spread_each_mm':rel,'valid':q.isValid(),'solids':len(q.Solids),'volume_delta_mm3':q.Volume-sh['GWSRetainerClip'].Volume};r['retainer_states'].append(state);assert q.isValid()and len(q.Solids)==1 and abs(state['volume_delta_mm3'])<.02
r['retainer_release']={'root_z_mm':12.,'free_arm_length_mm':13.2,'arm_width_mm':2.5,'axial_stock_mm':2.4,'tip_spread_each_mm':.3,'relaxed_mouth_mm':3.2,'released_mouth_mm':3.8,'neck_diameter_mm':3.6,'approx_surface_strain':1.5*2.5*.3/13.2**2,'material_map_determinant':1.}
pairs=[]
for dz in(0.,.1,.2,.3,.5,1.,2.,4.,8.,16.,32.,60.):
 key='sun_key_entry'+str(dz);sh[key]=b.layout_ws_retainer(p,.3);sh[key].translate(V(0,0,dz))
 for other in physical-{'GWSRetainerClip','ShellRightJ','ShellLeftJ'}:pairs.append((key,other))
batch('actual_rooted_sun_retainer_entry',pairs)
pairs=[]
for sign in(-1,1):
 for dy in(.5,1.):
  key='sun_axial_capture'+str(sign)+str(dy);sh[key]=sh['GArmPlateR'].copy();sh[key].translate(V(0,sign*dy,0));pairs.append((key,'GWSRetainerClip'if sign>0 else'PendulumFrame'))
for dz in(1.,1.2,1.4):
 key='sun_key_positive_capture'+str(dz);sh[key]=sh['GWSRetainerClip'].copy();sh[key].translate(V(0,0,dz));pairs.append((key,'PendulumFrame'))
batch('sun_and_key_positive_capture',pairs,positive=True)
# Real installed axial backstop at every swingpose; otherdirectionsheldbycase.
pairs=[]
for sign,axis in [('down',V(0,0,-.5)),('up',V(0,0,.5)),('left',V(-.5,0,0)),('right',V(.5,0,0)),('front',V(0,.5,0))]:
 key='motor_capture_'+sign;sh[key]=sh['WSMotor'].copy();sh[key].translate(axis);pairs.append((key,'BatteryCase'))
for angle in range(-90,91,5):
 key='installed_rear_capture'+str(angle);q=b.ry(sh['WSMotor'],angle);q.translate(V(0,-1.2,0));sh[key]=q;pairs.append((key,'PendulumFrame'))
batch('installed_motor_positive_capture',pairs,positive=True)
r['assembly_order']=['pinionintoemptycradlefrom−Z','baremotorfrom−YwithDflataligned','load32coinsandcovers','holdmotoraxiallywhilemountingloadedcradle+Yontostub','slidefixedsunfrom+Ythenfitreleasedretainerfrom+Z','fixedframebackstopretainsmotoraxiallythroughswing']
r['ready']=not r['unexpected']and all(q['complete']for q in r['batches'].values());write();print('WSASSEMBLY',r['ready'],[(k,len(q['hits']))for k,q in r['batches'].items()],flush=True)
