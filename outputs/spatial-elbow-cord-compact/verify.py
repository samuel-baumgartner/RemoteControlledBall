from build import *
from parallel_collision import check_pairs
import itertools,traceback
report={'model_sha256':hashlib.sha256((ROOT/'Ball_v8_spatial_elbows_compact.FCStd').read_bytes()).hexdigest(),'passed':False,'failures':[],'acceptance_failures':[],'intentional_contacts':[]}
def main():
 d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));m=d.Motion;k=json.loads((ROOT/'kinematics.json').read_text())
 for s in ['r','l']:
  for p in ['arm_angle','elbow_pitch','elbow_fold']:setattr(m,p+'_'+s,0)
 m.chassis_angle=0;d.recompute()
 for side in ['R','L']:
  g=k['groups'][side];g['shoulder']+=['GArm'+side,'Compact_pin1_'+side,'Compact_retainer1_'+side,'Compact_clamp_'+side]
  objs={n:(neutral(d.getObject(n)),fr) for fr,ls in g.items() for n in ls}
  for n,(z,fr) in objs.items():
   if not z.isValid() or len(z.Solids)!=1:report['acceptance_failures'].append(['invalid/disconnected',n,z.isValid(),len(z.Solids)])
  excluded={}
  def contact(a,b,why):
   if a in objs and b in objs:excluded[frozenset([a,b])]=why;report['intentional_contacts'].append({'pair':[a,b],'reason':why})
  contact('Compact_pin1_'+side,'Compact_retainer1_'+side,'nominal M3 thread envelope')
  contact('Compact_pin2_'+side,'Compact_clip2_'+side,'keeper cross-bore')
  for p in k['pulleys']:
   pre='Cord_'+p['name'];contact(pre+'_pin_'+side,pre+'_retainer_'+side,'DIN6799 nominal1.9 retaining clip in D1.9x0.54 groove; conservative full clip envelope')
  for p in k['pulleys']:
   pre='Cord_'+p['name'];contact(pre+'_wheel_'+side,pre+'_bearing_'+side,'0.02mm radial nominal outer-race press fit; qualify printed fit')
  for nm in ['Cord_shaft_cap_bolt__1_'+side,'Cord_shaft_cap_bolt_1_'+side]:contact('GArm'+side,nm,'M2x4 nominal housing thread engagement')
  for anchor in k['anchors']:
   n=anchor['name'];fr=anchor['frame']
   # Records include both sides' common-neutral source hardware. Deduplicate below.
   host=('GArmLink'+side if fr=='root' else 'Compact_fore_'+side if fr=='fore' else 'Cord_root_extension_'+side if fr=='drive_root' else 'Cord_fold_extension_'+side)
   pre='Cord_'+n
   contact(host,pre+'_screw_'+side,'nominal threaded screw engagement in clamp boss')
   contact(pre+'_shoe_'+side,pre+'_screw_'+side,'screw bears on captive smooth shoe')
   env=('Cord_root_'+n.split('_')[-1]+'_contact_'+side if fr=='root' else 'Cord_fold_contact_'+side if fr=='fore' else 'Cord_motor_root_'+n.split('_')[-1]+'_contact_'+side if fr=='drive_root' else 'Cord_motor_fold_contact_'+side)
   contact(env,pre+'_shoe_'+side,'0.01mm nominal braid compression beneath smooth clamp shoe')
  for sg in ['p','m']:
   contact('Cord_fold_'+sg+'_moving_'+side,'Cord_fold_contact_'+side,'same strand tangent/contact envelope junction')
   contact('Cord_fold_'+sg+'_incoming_'+side,'Cord_motor_fold_contact_'+side,'same strand source tangent/contact envelope junction')
   contact('Cord_root_'+sg+'_incoming_'+side,'Cord_root_'+sg+'_contact_'+side,'same strand driven tangent/contact envelope junction')
   contact('Cord_root_'+sg+'_incoming_'+side,'Cord_motor_root_'+sg+'_contact_'+side,'same strand source tangent/contact envelope junction')
  for joint in ['root','fold']:
   screw='Cord_'+joint+'_coupler_screw_'+side
   contact('Cord_'+joint+('_rear_coupler_' if joint=='root' else '_extension_')+side,screw,'nominal threaded coupler screw engagement')
   contact('Cord_'+joint+'_output_'+side,screw,'coupler set screw clamps original output stub')
  for pre,host in [('rear','root_rear_coupler'),('front','root_extension')]:
   screw='Cord_'+pre+'_shaft_screw_'+side
   contact('Cord_'+host+'_'+side,screw,'nominal M2 threaded shaft clamp engagement')
   contact('Cord_root_steel_shaft_'+side,screw,'steel shaft clamping contact')
  shapes={};pairs={};poses=[(q,f,0) for q in range(0,51,5) for f in range(-35,36,5)]+[(25,-20,60),(50,0,60),(50,35,60),(50,-35,60)]
  for q,f,b in poses:
   h=getattr(m,'Joint1Pivot'+side);j=getattr(m,'Joint2Pivot'+side);ax=getattr(m,'Joint1Axis'+side)
   B=rt(V(),X,b);P=B*rt(h,ax,q);F=P*rt(j,X,f)
   transforms={'shoulder':B,'root':P,'fore':F,'drive_root':rt(V(),X,b-RR/RM*q),'drive_fold':rt(V(),X,b+RF/MF*f)}
   for a,bn in itertools.combinations(objs,2):
    if frozenset([a,bn]) in excluded:continue
    fra=objs[a][1];frb=objs[bn][1]
    mode='mixed';ta=transforms[fra];tb=transforms[frb];qq=q if {fra,frb}&{'root','fore','drive_root'} else 0;ff=f if {fra,frb}&{'fore','drive_fold'} else 0
    # Every assembly frame contains common shoulder B; cancel it exactly.
    ta=rt(V(),X,-b)*ta;tb=rt(V(),X,-b)*tb
    if fra==frb:mode='same';ta=tb=A.Placement();qq=ff=0
    elif {fra,frb}=={'root','fore'}:
     mode='root_fore';ta=A.Placement() if fra=='root' else rt(j,X,f);tb=A.Placement() if frb=='root' else rt(j,X,f);qq=0
    la=a+str(tuple(round(v,12) for v in ta.toMatrix().A));lb=bn+str(tuple(round(v,12) for v in tb.toMatrix().A))
    if la not in shapes:za=objs[a][0].copy(False);za.Placement=ta;shapes[la]=za
    if lb not in shapes:zb=objs[bn][0].copy(False);zb.Placement=tb;shapes[lb]=zb
    pairs.setdefault((la,lb),(side,q,f,b,a,bn,mode))
  boxes={n:z.BoundBox for n,z in shapes.items()}
  active=[p for p in pairs if boxes[p[0]].intersect(boxes[p[1]])]
  print(side,'pairs',len(pairs),'active',len(active),flush=True)
  total_pairs=len(pairs);active_tags={p:pairs[p] for p in active};active_shapes={n:shapes[n] for p in active for n in p}
  del shapes,boxes,objs,pairs
  __import__('gc').collect()
  results=check_pairs(active_shapes,active,workers=8,pair_timeout=120,log=lambda s:print(s,flush=True))
  report['failures'] += [{'pose_pair':active_tags[p],'volume_mm3':r.volume} for p,r in zip(active,results) if r.volume>1e-5]
  report['checked_'+side]={'poses':len(poses),'pairs':total_pairs,'active':len(active)}
  (ROOT/'validation.json').write_text(json.dumps(report,indent=2))
 report['passed']=not report['failures'] and not report['acceptance_failures']
 (ROOT/'validation.json').write_text(json.dumps(report,indent=2))
try:main()
except Exception:
 report['exception']=traceback.format_exc();(ROOT/'validation.json').write_text(json.dumps(report,indent=2));raise
