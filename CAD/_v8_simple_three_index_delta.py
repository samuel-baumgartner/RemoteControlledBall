"""Physical three-index completion: only unused rack teeth are subtracted."""
import os,sys,json,hashlib,ast,re
from pathlib import Path
import FreeCAD as A
import ballgen8_simple as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_simple_v8/candidate/Ball_v8.FCStd';prior=R/'revision_simple_v8/before_trim_index_limit/Ball_v8.FCStd';d=A.openDocument(str(src));old=A.openDocument(str(prior));p=bg.P(d.Params);phase=d.Params.balance_x.Value
ct={}
for node in ast.parse((R/'_v8_simple.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(node.value))
physical=ct['PRINTED']|ct['HARDWARE']
def shape(obj):
 s=obj.Shape.copy();s.Placement=obj.getGlobalPlacement().multiply(obj.Placement.inverse()).multiply(s.Placement);return s
ss={n:shape(d.getObject(n))for n in physical};previous={n:shape(old.getObject(n))for n in physical}
def normalized(s):
 def num(m):
  q=round(float(m.group()),10);return format(0. if q==0 else q,'.10f')
 return hashlib.sha256(re.sub(r'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?',num,s.exportBrepToString()).encode()).hexdigest()
r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':bg._GENERATOR_REVISION,'prior_sha256':hashlib.sha256(prior.read_bytes()).hexdigest(),'unchanged_bodies':{n:normalized(ss[n])==normalized(previous[n])for n in physical if n!='PendulumFrame'},'placements_unchanged':{n:str(d.getObject(n).getGlobalPlacement())==str(old.getObject(n).getGlobalPlacement())for n in physical},'expressions_unchanged':{n:d.getObject(n).ExpressionEngine==old.getObject(n).ExpressionEngine for n in physical},'kept_tooth_indexes':[-13,-12,-11,-10],'allowed_trim_indexes':[-1,0,1],'batches':{}}
assert all(r['unchanged_bodies'].values())and all(r['placements_unchanged'].values())and all(r['expressions_unchanged'].values())
removed=[];keep=[]
for i in range(-40,41):
 x=phase+i
 if -43.<x<-14.:
  q=bg.prism([(x-.5,12.5),(x,12.95),(x+.5,12.5)],'xy',31.5,33.5)
  (keep if i in r['kept_tooth_indexes']else removed).append(q)
rawtool=bg.sf_safe_union(removed)
# Tooth−14 partly lies inside the pre-existing left rigid end stop. Removing
# the tooth feature does not remove the stop: exclude that retained volume.
stop=bg.box(-44.1,-43.,4.5,15.5,27.5,36.5)
retained_overlap=rawtool.common(stop)
tool=rawtool.cut(stop);kept=bg.sf_safe_union(keep);frame=ss['PendulumFrame'];expected=previous['PendulumFrame'].cut(tool)
r['audit_witness_correction']={'raw_tool_volume':rawtool.Volume,'preserved_left_stop_overlap_mm3':retained_overlap.Volume,'reason':'The earlier full tooth cutter mistakenly removed an existing rigid end-stop corner. Only tooth material outside that unchanged stop is removed by the generator.'}
ab=frame.cut(expected).Volume;ba=expected.cut(frame).Volume
r['material_certificate']={'actual_valid':frame.isValid(),'actual_solids':len(frame.Solids),'expected_valid':expected.isValid(),'expected_solids':len(expected.Solids),'actual_volume':frame.Volume,'expected_volume':expected.Volume,'actual_minus_expected_mm3':ab,'expected_minus_actual_mm3':ba,'removed_tooth_count':len(removed),'tool_volume':tool.Volume,'kept_tooth_count':len(keep)}
r['initial_certificate_passed']=len(removed)==25 and len(keep)==4 and frame.isValid()and len(frame.Solids)==1 and expected.isValid()and len(expected.Solids)==1 and -.000001<=ab<=.001 and -.000001<=ba<=.001
(O/'three_index_delta.json').write_text(json.dumps(r,indent=2));print('INITIAL_CERTIFICATE',r['material_certificate'],flush=True)
actualrack=frame.common(kept);r['actual_rack_volume']=actualrack.Volume;assert abs(actualrack.Volume-1.8)<.001

def batch(label,shapes,pairs,mode='clear'):
 rr=check_pairs(shapes,pairs,workers=4);rows=[{'a':a,'b':b,'volume':x.volume}for(a,b),x in zip(pairs,rr)];passed=all(x['volume']<.001 for x in rows)if mode=='clear'else all(x['volume']>.02 for x in rows)
 r['batches'][label]={'passed':passed,'count':len(rows),'rows':rows};(O/'three_index_delta.json').write_text(json.dumps(r,indent=2))
# Real saved native, SAME frame, all stock plus resting winding envelopes.
fixed=physical-{'GBalancePod','GBalanceCover','GTrimCoins'};sh={n:ss[n]for n in fixed};pairs=[]
for name,(x,y0,y1,floor)in bg.sf_winder_specs(p).items():
 inner=3.25;outer=inner+2.+p.raceway_clearance;key='wire'+name;sh[key]=bg.sf_stadium(x,y0,y1,outer,floor+.2,floor+2.5).cut(bg.sf_stadium(x,y0,y1,inner,floor+.1,floor+2.6));fixed.add(key)
released=bg.simple_balance_pod(p,0.,pawl_release=.61)
assert released.isValid()and len(released.Solids)==1 and abs(released.Volume-ss['GBalancePod'].Volume)<.001
for dx in[-1+i*.25 for i in range(9)]:
 for name,original in [('pod',released),('cover',ss['GBalanceCover']),('coins',ss['GTrimCoins'])]:
  key=name+str(dx);q=original.copy();q.translate(V(dx,0,0));sh[key]=q;pairs +=[(key,n)for n in fixed]
batch('loaded_same_frame_minus1_to_plus1',sh,pairs)
sh={'rack':actualrack,'frame':frame};xpairs=[];zpairs=[]
for index in(-1,0,1):
 for direction in(-1,1):
  key=f'index{index}:x{direction}';q=ss['GBalancePod'].copy();q.translate(V(index+direction*.3,0,0));sh[key]=q;xpairs.append((key,'rack'))
 key='index'+str(index)+':z';q=released.copy();q.translate(V(index,0,.5));sh[key]=q;zpairs.append((key,'frame'))
batch('actual_four_teeth_lock_three_indexes_both_X_directions',sh,xpairs,'capture');batch('loaded_pod_vertical_capture_with_index_released',sh,zpairs,'capture')
r['ready']=r['initial_certificate_passed']and all(x['passed']for x in r['batches'].values());r['scope']='Four actual remaining teeth form exactly three approved valleys. Every other body, expression and placement unchanged; Frame equals previousFrame minus25unusedtoothprisms. Loaded ±1mm adjustment checked against sameFrame, stock and wires, with positive X locks from actual remaining teeth and vertical capture.'
(O/'three_index_delta.json').write_text(json.dumps(r,indent=2));print('THREE_INDEX_FINAL',r['ready'],flush=True)
