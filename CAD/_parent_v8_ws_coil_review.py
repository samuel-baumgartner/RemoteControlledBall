"""Independent narrow±90-degree WS connector/coil proof; no V8-owned writes."""
import os,sys,json,math,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();src=R/'revision_practical_v8/direct_frame_proof/preflight_inputs.FCStd';ref=R/'validation_common/v8_ws_coil_review/reference_winders_report.json';old=json.loads(ref.read_text());checker=R/'tools/parallel_collision.py';assert sha(checker)=='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15';assert sha(src)==old['candidate_sha256'];assert sha(b.__file__)==old['generator_sha256'];d=A.openDocument(str(src));p=b.P(d.Params)
r={'ready':False,'preflight_review_only':True,'scope':'Only the six WSMotor rear-band full360-envelope contacts against four side wraps and two upper working spool bodies. Excludes other Case/coin contacts, actual roots/Frame and the separate0.223mm3 fixed-band intrusion.','geometry_changed':False,'input_native_sha256':sha(src),'generator_sha256':sha(b.__file__),'helper_sha256':sha(__file__),'reference_report_sha256':sha(ref),'collision_checker_sha256':sha(checker),'required_travel_deg':[-90.,90.],'expression_pose_checks':[]}
def write():(O/'v8_ws_coil_review.json').write_text(json.dumps(r,indent=2))
def fail(t,e,tb):r['exception']=str(e);write();sys.__excepthook__(t,e,tb)
sys.excepthook=fail;write()
def bounds(q):
 bb=q.BoundBox;return [bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax]
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
motor=world('WSMotor');native_conn=d.WSMotorConn.Shape.copy();conn=native_conn.copy();conn.Placement=d.WSMotor.getGlobalPlacement()*conn.Placement
r['actual_geometry']={'WSMotor_bounds':bounds(motor),'actual_conn_bounds':bounds(conn),'actual_conn_volume_mm3':conn.Volume,'connector_outside_saved_motor_mm3':conn.cut(motor).Volume};assert r['actual_geometry']['connector_outside_saved_motor_mm3']<1e-6
motor_expr=next(str(e)for a,e in d.WSMotor.ExpressionEngine if str(a).endswith('Placement'));gear_expr=next(str(e)for a,e in d.WSGearProfile.ExpressionEngine if str(a).endswith('Placement'))
r['native_expression_chain']={n:[[str(a),str(e)]for a,e in d.getObject(n).ExpressionEngine]for n in('WSMotor','WSMotorConn','WSGearProfile','WSGearTeeth','WSGearBody','WSGearPrint')};assert 'rotation(vector(0;1;0);-<<Motion>>.swing)'in motor_expr.replace(' ','');assert 'Params.ws_gear_phase-<<Motion>>.swing*Params.ws_sun_teeth/Params.ws_gear_teeth'in gear_expr.replace(' ','');ratio=p.ws_sun_teeth/p.ws_gear_teeth;assert abs(ratio-51/15)<1e-12
# Evaluate the exact saved expressions in an ordinary small FreeCAD document.
# This preserves expression semantics without recomputing unrelated giant Frame
# booleans. Zero-pose placement must equal the original frozen native exactly.
test=A.newDocument('ParentV9WSCoilKinematics');pm=test.addObject('App::FeaturePython','Params');mo=test.addObject('App::FeaturePython','Motion');mo.addProperty('App::PropertyAngle','swing')
for name,typ in [('ws_depth','App::PropertyLength'),('ws_gear_y','App::PropertyLength'),('ws_gear_phase','App::PropertyAngle'),('ws_sun_teeth','App::PropertyInteger'),('ws_gear_teeth','App::PropertyInteger')]:pm.addProperty(typ,name);setattr(pm,name,getattr(p,name))
mm=test.addObject('Part::Feature','WSMotor');local=d.WSMotor.Shape.copy();local.Placement=d.WSMotor.Placement.inverse()*local.Placement;mm.Shape=local;mm.setExpression('Placement',motor_expr)
gp=test.addObject('Part::Feature','WSGearProfile');gp.Shape=Part.makeBox(.1,.1,.1);gp.setExpression('Placement',gear_expr)
def placement_error(a,bb):return max((a.multVec(v)-bb.multVec(v)).Length for v in(V(),V(1,0,0),V(0,1,0),V(0,0,1)))
for angle in(-90.,-45.,0.,45.,90.):
 mo.swing=angle;test.recompute();orbit=A.Placement(V(),A.Rotation(V(0,1,0),-angle));expected_motor=orbit*d.WSMotor.Placement;expected_profile=orbit*A.Placement(V(0,p.ws_gear_y,-p.ws_depth),A.Rotation(V(0,1,0),p.ws_gear_phase-angle*ratio)*A.Rotation(V(1,0,0),-90))
 actual_conn=native_conn.copy();actual_conn.Placement=mm.Placement*actual_conn.Placement;expected_conn=b.ry(conn,angle);minus=actual_conn.cut(expected_conn).Volume;plus=expected_conn.cut(actual_conn).Volume;row={'swing_deg':angle,'native_expression_motor_placement_error_mm':placement_error(mm.Placement,expected_motor),'native_expression_profile_placement_error_mm':placement_error(gp.Placement,expected_profile),'connector_native_minus_rigid_mm3':minus,'connector_rigid_minus_native_mm3':plus,'connector_bounds':bounds(actual_conn)};r['expression_pose_checks'].append(row);write();assert row['native_expression_motor_placement_error_mm']<1e-8 and row['native_expression_profile_placement_error_mm']<1e-8 and abs(minus)<1e-6 and abs(plus)<1e-6,row
# For±90deg, cos(theta)>=0. Every point begins atz<=0, so
# z(theta)=x*sin(theta)+z*cos(theta)<=max|x|, continuously, including endpoints.
mb=motor.BoundBox;cb=conn.BoundBox;assert mb.ZMax<0 and cb.ZMax<0
whole_zmax=max(abs(mb.XMin),abs(mb.XMax));conn_zmax=max(abs(cb.XMin),abs(cb.XMax));r['continuous_height_proof']={'formula':'z(theta)=x*sin(theta)+z*cos(theta); for−90<=theta<=90, cos(theta)>=0 and nativez<=0, so z(theta)<=max|x|','whole_actual_motor_upper_z_mm':whole_zmax,'actual_connector_upper_z_mm':conn_zmax,'entire_actual_motor_initial_z_max_mm':mb.ZMax,'entire_actual_connector_initial_z_max_mm':cb.ZMax}
# Independently prove the existing restricted convex hull contains every
# rotated actual connector bounding box, for the entire closed angle interval.
hull=dict(b.sf_planar_swing_envelopes(p))['connector'];tool=dict(b.sf_simple_swing_tools(p))['connector'];points=sorted(set((round(v.Point.x,10),round(v.Point.z,10))for v in hull.Vertexes));cx=sum(x for x,z in points)/len(points);cz=sum(z for x,z in points)/len(points);points.sort(key=lambda q:math.atan2(q[1]-cz,q[0]-cx));area=sum(points[i][0]*points[(i+1)%len(points)][1]-points[(i+1)%len(points)][0]*points[i][1]for i in range(len(points)));assert area>0
corners=[(x,z)for x in(cb.XMin,cb.XMax)for z in(cb.ZMin,cb.ZMax)]
def trig_max(aa,bb):
 angles=[-math.pi/2,math.pi/2];phase=math.atan2(bb,aa)
 for k in range(-2,3):
  t=phase+k*2*math.pi
  if -math.pi/2<=t<=math.pi/2:angles.append(t)
 return max((aa*math.cos(t)+bb*math.sin(t),math.degrees(t))for t in angles)
halfspaces=[]
for i,(x,z)in enumerate(points):
 xx,zz=points[(i+1)%len(points)];dx,dz=xx-x,zz-z;length=math.hypot(dx,dz);nx,nz=dz/length,-dx/length;constant=nx*x+nz*z;assert min(constant-nx*a-nz*c for a,c in points)>-1e-7
 maximum,theta=max(trig_max(nx*a+nz*c,-nx*c+nz*a)for a,c in corners);halfspaces.append({'outward_unit_normal_xz':[nx,nz],'constant_mm':constant,'continuous_actual_box_support_max_mm':maximum,'worst_angle_deg':theta,'containment_margin_mm':constant-maximum})
r['restricted_connector_hull_proof']={'hull_bounds':bounds(hull),'hull_y_contains_actual':hull.BoundBox.YMin<=cb.YMin and hull.BoundBox.YMax>=cb.YMax,'initial_connector_outside_padded_tool_mm3':conn.cut(tool).Volume,'initial_connector_outside_restricted_hull_mm3':conn.cut(hull).Volume,'method':'Every native hull edge verified convex; exact extrema ofA*cos(theta)+B*sin(theta) over closed±90 interval at endpoints and analytical stationary angles for all4actualBBoxcorners. Convexity then covers every actual BREP point at every angle.','minimum_halfspace_margin_mm':min(q['containment_margin_mm']for q in halfspaces),'halfspaces':halfspaces};assert r['restricted_connector_hull_proof']['hull_y_contains_actual']and r['restricted_connector_hull_proof']['minimum_halfspace_margin_mm']>-1e-7 and conn.cut(tool).Volume<1e-6
# Reproduce the exact reported wire envelopes and upper working bodies.
def wrap(x,y0,y1,z):
 radius=4.3;P=V(x+radius,y0,z);path=Part.Wire([Part.makeLine(P,V(x+radius,y1,z)),Part.Arc(V(x+radius,y1,z),V(x,y1+radius,z),V(x-radius,y1,z)).toShape(),Part.makeLine(V(x-radius,y1,z),V(x-radius,y0,z)),Part.Arc(V(x-radius,y0,z),V(x,y0-radius,z),P).toShape()]);return path.makePipeShell([Part.Wire([Part.makeCircle(1.1,P,V(0,1,0))])],True,False)
sh={'restrictedHull':hull};targets=[];body_parts=dict(zip(('R','L','Main'),b.simple_winder_parts(p)))
for name,(x,y0,y1,floor)in b.sf_winder_specs(p).items():
 for level in(1.3,3.7):
  key='actualWireWrap'+name+str(level);sh[key]=wrap(x,y0,y1,floor+level);targets.append(key)
 key='actualCompleteWorkingSpool'+name;sh[key]=body_parts[name].common(b.box(x-11,x+11,y0-11,y1+11,floor-1.001,floor+14.));targets.append(key)
r['target_bounds']={n:bounds(sh[n])for n in targets};r['continuous_whole_motor_target_z_gaps_mm']={n:sh[n].BoundBox.ZMin-whole_zmax for n in targets};r['continuous_restricted_hull_target_z_gaps_mm']={n:sh[n].BoundBox.ZMin-hull.BoundBox.ZMax for n in targets};assert min(r['continuous_whole_motor_target_z_gaps_mm'].values())>0
pairs=[('restrictedHull',n)for n in targets];rr=check_pairs(sh,pairs,workers=2);r['limited_hull_overlap_rows']=[{'a':a,'b':bb,'volume':v.volume}for(a,bb),v in zip(pairs,rr)];assert len(rr)==len(pairs)and all(q['volume']<1e-6 for q in r['limited_hull_overlap_rows'])
# Illustrative true connector witnesses outside the allowed travel, not a
# substitute for the continuous bounded proof above.
pairs=[]
for angle in(-135.,135.):
 key='outside_required_connector'+str(angle);sh[key]=b.ry(conn,angle);pairs.extend((key,n)for n in targets if not n.endswith('Main')and 'Main'not in n)
rr=check_pairs(sh,pairs,workers=2);r['outside_required_pose_rows']=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];r['outside_required_witnesses']=[q for q in r['outside_required_pose_rows']if q['volume']>.001];r['referenced_six_contacts']=old['batches']['full_continuous_WS_all_full_working_spools_and_six_actual_2mm_wraps']['hits'];assert len(r['referenced_six_contacts'])==6
r.update(ready=True,conclusion='The six reported full360-degree rear-band contacts cannot occur anywhere in required native±90-degree travel. Whole actual motor has strict continuousZseparation from every reproduced upper working body and actual wrap. Existing restricted connector hull contains the entire actual connector continuously and also clears all targets. Any outside±90 witnesses are outside required travel. Other V8 path/Frame/coin and fixed-band issues remain for the owning agent.');write();print('PARENT_V8_WS_COIL_REVIEW',r['ready'],r['continuous_height_proof'],r['restricted_connector_hull_proof']['minimum_halfspace_margin_mm'],r['continuous_whole_motor_target_z_gaps_mm'],'outside_witnesses',r['outside_required_witnesses'],flush=True)
