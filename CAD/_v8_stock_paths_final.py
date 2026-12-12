"""Read-only independent stock path probes on exact V8."""
from pathlib import Path
exec(compile(open(str(Path(__file__).with_name('_v8_existing_mounts_readonly.py'))).read().split('released={}')[0],__file__,'exec'))
r['batches']={};r['errors']={}
def batch(label,shapes,pairs):
 rows=check_pairs(shapes,pairs,workers=2);raw=[{'a':a,'b':b,'volume':x.volume,'bounds':x.bounds}for(a,b),x in zip(pairs,rows)];r['batches'][label]={'pairs':len(raw),'complete':True,'hits':[x for x in raw if x['volume']>.001],'pair_volumes':raw};record();print(label,'HITS',r['batches'][label]['hits'],flush=True)
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GArmRetainerR','GArmRetainerL','GOutputSpacerR','GOutputSpacerL'}
try:
 states=[]
 for amount in(0.,.3,.6,.9,1.2):
  shape,info=release_existing('Battery',amount);states.append({'amount':amount,'valid':shape.isValid(),'solids':len(shape.Solids),'volume_delta':shape.Volume-frame.Volume,'detail':info})
 r['release_states']['Battery']=states;record();sh=dict(ss);sh['releasedFrame']=shape;pairs=[]
 for distance in(0.,.2,.5,1.,2.,4.,8.,16.,32.,48.,64.,80.,100.):
  key='battery_down'+str(distance);s=ss['Battery'].copy();s.translate(V(0,0,-distance));sh[key]=s
  for other in physical-external-{'Battery','PendulumFrame'}:pairs.append((key,other))
  pairs.append((key,'releasedFrame'))
 batch('Battery',sh,pairs)
except Exception as e:r['errors']['Battery']=str(e);record();print('Battery ERROR',e,flush=True)
try:
 b=bg.board(p,'steck');rotation=bg.rot(b['th']);uc,hw,ve0,ve1,e0,e1=bg.esp_geom(p);pivot=rotation.multVec(V(uc,ve0-.5,e1));sh=dict(ss);pairs=[]
 poses=[('tilt'+str(a),a,0.,0.)for a in(0.,.5,1.,2.,3.,4.,5.)]+[('lift'+str(v),5.,v,0.)for v in(.1,.2,.3,.5,.75,1.,1.5,2.,2.5,3.)]+[('normal'+str(v),5.,3.,v)for v in(.1,.2,.5,1.,2.,4.,8.,16.,24.,40.,60.)]
 for key,a,lift,normal in poses:
  s=ss['GBoard_steck'].copy();s.rotate(pivot,V(1,0,0),a);s.translate(rotation.Rotation.multVec(V(0,lift,normal)));sh[key]=s
  for other in physical-external-{'GBoard_cnc','GBoard_stepdown','GBoard_steck'}:pairs.append((key,other))
 batch('ESP_nominalFrame_hinge5_lift3_normal60',sh,pairs)
 r['protocols']['ESP']={'pre_remove':sorted(external|{'GBoard_cnc','GBoard_stepdown'}),'pivot_world':list(pivot),'tilt_worldX_deg':5.,'lift_localV_mm':3.,'withdraw_localnormal_mm':60.,'release':'Actual saved undeformed Frame. Bottom-lip angular assembly; no fake leaf deformation or removed material.'}
except Exception as e:r['errors']['ESP']=str(e);record();print('ESP ERROR',e,flush=True)
try:
 B=bg.bay_geom(p);root=B['zo0']+p.battery_tongue_length;ym=(B['y0']+B['y1'])/2;tw=p.battery_tongue_width/2
 region=bg.box(B['xb']-p.battery_snap-.2,B['xo']+.1,ym-tw-.001,ym+tw+.001,B['zo0']-.1,root);background=frame.cut(region);leaf=frame.common(region)
 # A pick enters the open bottom obliquely, below the real pack, to push the underside ramp +X.
 sh=dict(ss);sh['stationaryFrame']=background;sh['leaf']=leaf;sh['releasedFrame']=shape;pairs=[]
 for shift in(0.,.3,.6,.9,1.2):
  end=V(B['xb']-.4+shift,ym,B['z0']-1.0);start=V(5.+shift,ym,B['zo0']-20);axis=end-start
  key='batteryPick'+str(shift);sh[key]=Part.makeCylinder(.65,axis.Length,start,axis.normalize())
  for other in physical-external-{'PendulumFrame'}:pairs.append((key,other))
  pairs.append((key,'stationaryFrame'))
 batch('Battery_actual_bottom_pick_access',sh,pairs)
 # Capture the real leaf tip so the route is not a decorative ray which misses its target.
 rows=check_pairs(sh,[('batteryPick0.0','leaf')],workers=1);r['battery_pick_target_volume']=rows[0].volume;r['battery_pick_target_bounds']=rows[0].bounds
 r['protocols']['Battery']={'pre_remove':sorted(external),'electrical_precondition':'ReleaseXTgate and unplug before removing pack; housings conservatively remain geometric blockers','release':'actual+x-wall tongue outward+X1.2mm, rootZ=zo0+15mm fixed','withdrawal_world_mm':[0,0,-100],'pick_diameter_mm':1.3,'strain_screen_only':.0128,'reverse_for_assembly':True}
except Exception as e:r['errors']['Battery_tool']=str(e);record();print('Battery tool ERROR',e,flush=True)
r['order_edges']=[['external_arm_retainers','arms'],['arms','output_spacers'],['output_spacers','shells_with_bearings_adapters'],['shells_with_bearings_adapters','CNC'],['CNC','Stepdown'],['Stepdown','ESP'],['shells_with_bearings_adapters','XT60gate'],['XT60gate','unplug_XT60'],['unplug_XT60','Battery']]
r['input_unchanged']=sha(SRC)==MODEL and sha(bg.__file__)==GEN;r['ready']=r['input_unchanged'] and not r['errors'] and len(r['batches'])==3 and all(not a['hits'] for a in r['batches'].values()) and r.get('battery_pick_target_volume',0)>.001;r['status']='passed'if r['ready']else'failed';record()
