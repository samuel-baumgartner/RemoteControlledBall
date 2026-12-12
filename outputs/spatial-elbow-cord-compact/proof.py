from build import *
def angle(a,b,ax,sign):
 v=math.atan2(sign*ax.dot(a.cross(b)),a.dot(b))
 return v if v>=0 else v+2*math.pi
k=json.loads((ROOT/'kinematics.json').read_text());paths={p['name']:p for p in k['paths']};anchors={a['name']:a for a in k['anchors']}
r={'passed':False,'junction_max_error_mm':0.,'circle_max_error_mm':0.,'strand_proof':[],'commands':{'root':'shoulder - 9.4/8.4 * root','fold':'shoulder + 8.4/12 * fold'},'tail_mm_after_shoe':{'distal_fold':1.5,'source_fold':2.5,'root_each_end':4},'contact_envelopes':'Whole circles conservatively cover the following exact oriented wrapped arcs; no full loop is an actual strand.'}
for sg in [-1,1]:
 tag='p' if sg>0 else 'm'
 for joint in ['root','fold']:
  path=paths[joint+'_'+tag+'_incoming'];M=V(*path['ends'][0]);center=V(129+sg*2.4,0,0) if joint=='root' else V(116,0,0)
  radm=(M-center);radm.normalize();am=V(*anchors['motor_'+joint+'_'+tag]['radial']);ad=V(*anchors[joint+'_'+tag]['radial'])
  contact=(V(*paths['root_'+tag+'_incoming']['ends'][1])-(H+sg*3*S))/RR if joint=='root' else (V(*paths['fold_'+tag+'_moving']['ends'][1])-J)/RF
  vals=[];wm=[];wd=[];errors=[]
  for q in range(0,51,5):
   for f in range(-35,36,5):
    source_angle=-RR/RM*q if joint=='root' else RF/MF*f
    joint_angle=q if joint=='root' else f
    radius=RR if joint=='root' else RF;motorradius=RM if joint=='root' else MF;axis=S if joint=='root' else X;sign=sg if joint=='root' else -sg
    wdr=angle(contact,A.Rotation(axis,joint_angle).multVec(ad),axis,sign)
    wmr=angle(A.Rotation(X,source_angle).multVec(am),radm,X,-sg if joint=='root' else sign)
    length=path['length']+radius*wdr+motorradius*wmr+(paths['fold_'+tag+'_moving']['length'] if joint=='fold' else 0)
    vals.append(length);wm.append(wmr);wd.append(wdr)
  assert max(vals)-min(vals)<1e-8,(joint,sg,max(vals)-min(vals))
  reserve=min(min(wd)*(RR if joint=='root' else RF),min(wm)*(RM if joint=='root' else MF))-.8
  assert reserve>.5,(joint,sg,reserve)
  r['strand_proof'].append({'joint':joint,'strand':tag,'source_wrap_deg':[math.degrees(min(wm)),math.degrees(max(wm))],'driven_wrap_deg':[math.degrees(min(wd)),math.degrees(max(wd))],'minimum_loaded_wrap_after_shoe_mm':reserve,'total_route_length_mm':sum(vals)/len(vals),'route_length_variation_mm':max(vals)-min(vals)})
for side in ['R','L']:
 reflect=lambda p: p if side=='R' else V(-p.x,p.y,p.z)
 h=reflect(H);j=reflect(J);s=S if side=='R' else -S
 for b in [0,60]:
  B=rt(V(),X,b)
  for q in range(0,51,5):
   P=B*rt(h,s,q)
   for f in range(-35,36,5):
    F=P*rt(j,X,f)
    for sg in [-1,1]:
     junction=reflect(H+sg*26*S);err=(P.multVec(junction)-B.multVec(junction)).Length
     tangent=reflect(-sg*S);err=max(err,(P.Rotation.multVec(tangent)-B.Rotation.multVec(tangent)).Length)
     r['junction_max_error_mm']=max(r['junction_max_error_mm'],err)
     T=reflect(V(*paths['fold_'+('p' if sg>0 else 'm')+'_moving']['ends'][1]));v=F.inverse().multVec(P.multVec(T))-j
     r['circle_max_error_mm']=max(r['circle_max_error_mm'],abs(v.x),abs(v.Length-RF))
assert r['junction_max_error_mm']<1e-7 and r['circle_max_error_mm']<1e-7
r['distal_tail_gap_mm']=2*RF*math.sin(math.radians(20)-(1.5+.8)/RF)-.5
r['source_fold_tail_gap_mm']=2*MF*math.sin(math.radians(20)-(2.5+.8)/MF)-.5
assert min(r['distal_tail_gap_mm'],r['source_fold_tail_gap_mm'])>0
r['minimum_rigid_path_self_clearance_mm']=min(p['minimum_nonadjacent_centerline_distance_mm']-.5 for p in k['paths'])
assert r['minimum_rigid_path_self_clearance_mm']>.05
r['supported_arc_sweeps_deg']=[]
for path in k['paths']:
 for edge in path['edge_checks']:
  chord=(V(*edge['end'])-V(*edge['start'])).Length
  if edge['length']-chord>1e-7:
   sweep=math.degrees(edge['length']/5)
   assert sweep<180,(path['name'],sweep)
   r['supported_arc_sweeps_deg'].append({'path':path['name'],'pitch_radius_mm':5,'sweep_deg':sweep})
r['takeup_mm']={'root_0_to_50_per_strand':RR*math.radians(50),'fold_full_minus35_to35_per_strand':RF*math.radians(70)}
maxpos=maxtan=0.
for path in k['paths']:
 for a,b in zip(path['edge_checks'],path['edge_checks'][1:]):
  maxpos=max(maxpos,(V(*a['end'])-V(*b['start'])).Length)
  maxtan=max(maxtan,(V(*a['end_tangent'])-V(*b['start_tangent'])).Length)
r['rigid_path_internal_junction_position_error_mm']=maxpos;r['rigid_path_internal_junction_tangent_error']=maxtan
assert maxpos<1e-7 and maxtan<1e-7
r['root_free_tail_self_gap_mm']=[]
for entry in r['strand_proof']:
 if entry['joint']!='root':continue
 for label,radius in [('source',RM),('driven',RR)]:
  total=math.radians(entry[label+'_wrap_deg'][1])+(4+.8)/radius
  assert total<2*math.pi
  gap=2*radius*math.sin((2*math.pi-total)/2)-2*CW
  assert gap>.1
  r['root_free_tail_self_gap_mm'].append({'strand':entry['strand'],'end':label,'maximum_wrap_plus_shoe_and_tail_deg':math.degrees(total),'surface_gap_mm':gap})
r['passed']=True;(ROOT/'routing-proof.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
