"""Exact cap-window/datum completion on the frozen final V8 native."""
import os,sys,json,hashlib,math,re,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_simple as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_simple_v8/candidate/Ball_v8.FCStd';oldsrc=R/'revision_simple_v8/before_cap_window/Ball_v8.FCStd';meta=json.loads(src.with_name('simple_build.json').read_text())
assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['candidate_sha256'];assert bg._GENERATOR_REVISION==meta['generator_sha256']
a=A.openDocument(str(oldsrc));d=A.openDocument(str(src));p=bg.P(d.Params)
ct={}
for n in ast.parse((R/'_v8_simple.py').read_text()).body:
 if isinstance(n,ast.Assign):
  for t in n.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(n.value))
physical=ct['PRINTED']|ct['HARDWARE']
def shape(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
old={n:shape(a.getObject(n))for n in physical};new={n:shape(d.getObject(n))for n in physical}
def normalized(s):
 def num(m):
  v=round(float(m.group()),10);return format(0. if v==0 else v,'.10f')
 return hashlib.sha256(re.sub(r'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?',num,s.exportBrepToString()).encode()).hexdigest()
report={'ready':False,'candidate_sha256':meta['candidate_sha256'],'generator_sha256':bg._GENERATOR_REVISION,'old_candidate_sha256':hashlib.sha256(oldsrc.read_bytes()).hexdigest(),'unchanged_parts':{n:normalized(old[n])==normalized(new[n])for n in physical if n!='PendulumFrame'},'batches':{}}
report['placements_unchanged']={n:str(a.getObject(n).getGlobalPlacement())==str(d.getObject(n).getGlobalPlacement())for n in physical}
report['expressions_unchanged']={n:a.getObject(n).ExpressionEngine==d.getObject(n).ExpressionEngine for n in physical}
assert all(report['unchanged_parts'].values())and all(report['placements_unchanged'].values())and all(report['expressions_unchanged'].values())
he=bg.holder_end(p);parts=[]
for angle in bg.CAP_MOUNT_ANGLES:parts.append(bg.rx(bg.sf_safe_union([bg.box(he+1.2,he+2.2,46.7,51.5,-3.8,3.8),bg.box(he-7.95,he-7.7,50.2,51.5,-3.8,3.8)]),angle))
q=bg.sf_safe_union(parts);addition=bg.sf_safe_union([q,bg._mx(q,-1)]);tool=bg.simple_cap_window_tools(p)
expected=old['PendulumFrame'].cut(tool).fuse(addition);actual=new['PendulumFrame'];ab=actual.cut(expected).Volume;ba=expected.cut(actual).Volume
report['material_certificate']={'actual_valid':actual.isValid(),'actual_solids':len(actual.Solids),'expected_valid':expected.isValid(),'expected_solids':len(expected.Solids),'actual_volume':actual.Volume,'expected_volume':expected.Volume,'actual_minus_expected_mm3':ab,'expected_minus_actual_mm3':ba,'addition_volume_mm3':addition.Volume,'tool_volume_mm3':tool.Volume}
assert expected.isValid()and len(expected.Solids)==1 and actual.isValid()and len(actual.Solids)==1 and -.000001<=ab<=.001 and -.000001<=ba<=.001

def batch(label,shapes,pairs,mode='clear'):
 rr=check_pairs(shapes,pairs,workers=4);rows=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}for(a,b),v in zip(pairs,rr)]
 passed=all(v['volume']<.001 for v in rows)if mode=='clear'else all(v['volume']>.02 for v in rows)
 report['batches'][label]={'passed':passed,'count':len(rows),'rows':rows};(O/'final_delta.json').write_text(json.dumps(report,indent=2));return passed
batch('added_lands_stock_clearance',{'lands':addition,**new},[('lands',n)for n in sorted(physical-{'PendulumFrame'})])
# Clip patches occupy Y±3.8: all weight-shift shapes preserve Y when rotating.
ws=('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper')
report['ws_added_material_y_separation']={'land_y_range':[addition.BoundBox.YMin,addition.BoundBox.YMax],'moving_min_y':min(new[n].BoundBox.YMin for n in ws)}
assert min(new[n].BoundBox.YMin for n in ws)>addition.BoundBox.YMax+.1

def cap_released(side,release):
 sg=1 if side=='R'else-1;whole=new['Cap'+side].copy()
 if sg<0:whole=whole.mirror(V(),V(1,0,0))
 root=he+2.6;fixed=whole;pieces=[]
 for angle in bg.CAP_MOUNT_ANGLES:
  cutter=bg.rx(bg.box(he-10.1,root,50.,55.,-4.2,4.2),angle);leaf=whole.common(cutter);fixed=fixed.cut(cutter);leaf=bg.rx(leaf,-angle)
  if release:
   m=A.Matrix();m.A21=-release/12.4;m.A24=release*root/12.4;leaf=leaf.transformGeometry(m)
  pieces.append(bg.rx(leaf,angle))
 q=fixed
 for leaf in pieces:q=q.fuse(leaf)
 return q if sg>0 else q.mirror(V(),V(1,0,0))
sh={'frame':actual};pairs=[];caps=[]
for side,sg in [('R',1),('L',-1)]:
 sh['neutral'+side]=new['Cap'+side];pairs.append(('neutral'+side,'frame'))
 neutral=new['Cap'+side].Volume
 for release in(0.,.35,.7,1.05,1.4):
  q=cap_released(side,release);caps.append({'side':side,'release':release,'valid':q.isValid(),'solids':len(q.Solids),'delta_volume_mm3':q.Volume-neutral})
 for dist in(0.,.2,.5,1.,2.,5.,10.,20.):
  key=side+str(dist);q=cap_released(side,1.4);q.translate(V(sg*dist,0,0));sh[key]=q;pairs.append((key,'frame'))
batch('actual_cap_neutral_and_service',sh,pairs)
report['rooted_release_states']=caps;assert all(x['valid']and x['solids']==1 and abs(x['delta_volume_mm3'])<.001 for x in caps)
sh={'frame':actual};pairs=[]
for side,sg in [('R',1),('L',-1)]:
 for dist in(.3,.7,-.4):
  key=side+str(dist);q=new['Cap'+side].copy();q.translate(V(sg*dist,0,0));sh[key]=q;pairs.append((key,'frame'))
batch('positive_cap_axial_capture',sh,pairs,'capture')
# Prior exact audit failures were only the now-replaced cap/frame rows.
prior=json.loads((R/'revision_simple_v8/probe/bfa_audit_cap_findings.json').read_text());allowed={'affected_static','cap_service'}
assert all(x['batch']in allowed and ((x.get('a')in('CapR','CapL')and x.get('b')=='PendulumFrame')or(x['batch']=='cap_service'and x.get('b')=='frame'))for x in prior['unexpected'])
report['inherited_clear_batches']={k:v['count']for k,v in prior['checks'].items()if k not in('affected_static','cap_service','cap_capture')}
report['superseded_original_findings']=prior['unexpected']
report['inherited_scope']='All47nonFrame bodies/placements/expressions unchanged. Frame equals old minus named exterior window plus named isolated cap lands. New lands clear installed stock and are separated in Y from every WS pose; named positive captures rechecked. Prior clear noncap observations remain prior observations.'
report['ready']=all(x['passed']for x in report['batches'].values());(O/'final_delta.json').write_text(json.dumps(report,indent=2));print('FINAL_DELTA',report['ready'],flush=True)
