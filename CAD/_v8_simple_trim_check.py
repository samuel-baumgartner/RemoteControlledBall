"""Loaded physical trim moves against the SAME saved finalFrame/stock/wires."""
import os,sys,json,hashlib,ast
from pathlib import Path
import FreeCAD as A
import ballgen8_simple as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_simple_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=bg.P(d.Params)
ct={}
for n in ast.parse((R/'_v8_simple.py').read_text()).body:
 if isinstance(n,ast.Assign):
  for t in n.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(n.value))
physical=ct['PRINTED']|ct['HARDWARE']
def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
ss={n:shape(d.getObject(n))for n in physical};fixed=physical-{'GBalancePod','GBalanceCover','GTrimCoins'};sh={n:ss[n]for n in fixed}
for name,(x,y0,y1,floor)in bg.sf_winder_specs(p).items():
 inner=3.25;outer=inner+2.+p.raceway_clearance;key='wire'+name;sh[key]=bg.sf_stadium(x,y0,y1,outer,floor+.2,floor+2.5).cut(bg.sf_stadium(x,y0,y1,inner,floor+.1,floor+2.6));fixed.add(key)
# Rear linked pad0.5mm atZ32 => maximumfree-leaf0.61mm. Front hooks stayclosed.
released=bg.simple_balance_pod(p,0.,pawl_release=.61)
r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':bg._GENERATOR_REVISION,'frame_sha256':hashlib.sha256(ss['PendulumFrame'].exportBrepToString().encode()).hexdigest(),'same_saved_frame_no_recompute':True,'reference_x_mm':d.Params.balance_x.Value,'integer_indexes':[-1,0,1,2,3],'sample_offsets_mm':[-1+i*.25 for i in range(17)],'rear_leaf_tip_release_mm':.61,'rear_pad_midheight_travel_mm':.61*11.5/14.,'released_pod_valid':released.isValid(),'released_pod_solids':len(released.Solids),'release_volume_delta_mm3':released.Volume-ss['GBalancePod'].Volume,'rows':[]}
pairs=[]
for dx in r['sample_offsets_mm']:
 for name,original in [('pod',released),('cover',ss['GBalanceCover']),('coins',ss['GTrimCoins'])]:
  key=name+str(dx);q=original.copy();q.translate(V(dx,0,0));sh[key]=q;pairs +=[(key,n)for n in sorted(fixed)]
rr=check_pairs(sh,pairs,workers=4);r['rows']=[{'a':a,'b':b,'volume':v.volume}for(a,b),v in zip(pairs,rr)];r['hits']=[x for x in r['rows']if x['volume']>.001];r['count']=len(rr)
# Captured on theTrail at everyallowedintegerindex, even withindexpawlreleased.
cap=[]
for dx in r['integer_indexes']:
 key='lifted'+str(dx);q=released.copy();q.translate(V(dx,0,.5));sh[key]=q;cap.append((key,'PendulumFrame'))
rr=check_pairs(sh,cap,workers=4);r['vertical_captures']=[{'index':i,'volume':v.volume}for i,v in zip(r['integer_indexes'],rr)]
cap=[]
for dx in(-2,4):
 key='beyond'+str(dx);q=released.copy();q.translate(V(dx,0,0));sh[key]=q;cap.append((key,'PendulumFrame'))
rr=check_pairs(sh,cap,workers=2);r['end_stop_captures']=[{'index':i,'volume':v.volume}for i,v in zip((-2,4),rr)]
r['ready']=not r['hits']and r['released_pod_valid']and r['released_pod_solids']==1 and abs(r['release_volume_delta_mm3'])<.001 and all(x['volume']>.02 for x in r['vertical_captures']+r['end_stop_captures'])
(O/'trim_check.json').write_text(json.dumps(r,indent=2));print('LOADED_TRIM',r['ready'],'hits',r['hits'],flush=True)
