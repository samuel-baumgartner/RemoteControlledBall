"""Read-only independent stock path probes on exact V8."""
exec(compile(open(__file__.replace('_stock_paths_probe','_existing_mounts_readonly')).read().split('released={}')[0],__file__,'exec'))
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
 b=bg.board(p,'steck');rotation=bg.rot(b['th']);uc,hw,ve0,ve1,e0,e1=bg.esp_geom(p);pivot=rotation.multVec(V(uc,ve0-.5,e1));sh={'Frame':frame};pairs=[]
 for lateral in(0.,-.2,.2,-.29,.29):
  for dist in(0.,lateral/2,lateral):
   key='ESPshift'+str((lateral,dist));s=ss['GBoard_steck'].copy();s.translate(V(dist,0,0));sh[key]=s;pairs.append((key,'Frame'))
  poses=[('tilt'+str(a),a,0.,0.)for a in(0.,1.,2.,5.,8.,12.,15.)]+[('lift'+str(v),15.,v,0.)for v in(.2,.5,1.,1.5,2.,3.)]+[('normal'+str(v),15.,3.,v)for v in(.2,.5,1.,2.,4.,8.,16.,24.,40.,60.)]
  for key,a,lift,normal in poses:
   s=ss['GBoard_steck'].copy();s.rotate(pivot,V(1,0,0),a);s.translate(rotation.Rotation.multVec(V(lateral,lift,normal)));key='ESP'+str(lateral)+key;sh[key]=s;pairs.append((key,'Frame'))
 batch('ESP_nominal_frame_angular_candidates',sh,pairs)
except Exception as e:r['errors']['ESP']=str(e);record();print('ESP ERROR',e,flush=True)
r['status']='probe_complete';r['input_unchanged']=sha(SRC)==MODEL and sha(bg.__file__)==GEN;record()
