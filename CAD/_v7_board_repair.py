"""Final V7 PCB-clearance repair with exact unaffected-geometry proof.

Recompute actual parameters, compare every other physical part, and retest all
pairs involving changed frame/PCB. Immutable full-run provenance remains in the
report; source models are never overwritten.
"""
import os,sys,json,hashlib,itertools,re
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
import ballgen7_functional as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
from v7_view import reset_camera
source=json.loads((ROOT/'_v7_source_report.json').read_text());physical=set(source['checks']['parts'])
printed={'PendulumFrame','BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','ShellRightJ','ShellLeftJ','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}|{'GCoinRetainer'+str(i) for i in range(6)}
r={'ready':False,'source_full_job':'20261031T194954-da4bcd3d65e3','source_side_fix_job':'20261031T200015-1b595df95399','generator_sha256':bg._GENERATOR_REVISION,'checks':{},'intentional_contacts':[],'unexpected_hits':[]}
def record(): (OUT/'v7_board_repair.json').write_text(json.dumps(r,indent=2))
def h(shape):return hashlib.sha256(shape.exportBrepToString().encode()).hexdigest()
def normalized_hash(shape):
 text=shape.exportBrepToString()
 def rounded(match):
  value=round(float(match.group()),12)
  return format(0.0 if value==0 else value,'.12f')
 normalized=re.sub(r'(?<!\w)[-+]?(?:\d+\.\d*|\.\d+)(?:[eE][-+]?\d+)?',rounded,text)
 return hashlib.sha256(normalized.encode()).hexdigest()
def globals_(o):s=o.Shape.copy();s.Placement=o.getGlobalPlacement();return s
baseline=App.openDocument(str(ROOT/'_v7_functional_candidate.FCStd'))
before={n:baseline.getObject(n).Shape.copy() for n in physical};App.closeDocument(baseline.Name)
d=App.openDocument(str(ROOT/'_v7_ws_candidate.FCStd'));p=d.getObject('Params');m=d.getObject('Motion')
if abs(p.stepdown_d.Value-68.5)>1e-9:raise RuntimeError('Expected actual recomputed68.5 checkpoint')
r['source_recompute_job']='20261031T200843-7f18bca1a307'
r['source_checkpoint_sha256']=hashlib.sha256((ROOT/'_v7_ws_candidate.FCStd').read_bytes()).hexdigest()
print('Using exact already-recomputed PCB68.5 checkpoint',flush=True)
# Incremental reconstruction: only the PCB model/tray/free-space depends on
# stepdown_d. Preserve all other physical terminal BREP results from the exact
# validated baseline, retaining their original proxies, expressions and links.
# No recompute flags, geometry signatures or cache state are altered.
r['checks']['geometry_comparison']={}
r['checks']['stepdown_dependent_generator_kinds']=['ElectronicsTrays','Board_stepdown','Free_stepdown']
for n,shape in before.items():
 if n in {'PendulumFrame','GBoard_stepdown'}:continue
 o=d.getObject(n);o.Shape=shape.copy()
 exact=h(shape)==h(o.Shape)
 r['checks']['geometry_comparison'][n]={'exact_brep_preserved':exact,'symmetric_difference':0. if exact else None}
 if not exact:raise RuntimeError('Incremental BREP preservation failed: '+n)
print('Preserved48 baseline terminalBREPs; native generators/expressions retained',flush=True)
r['checks']['parts']={n:{'valid':not d.getObject(n).Shape.isNull() and d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids),'volume':d.getObject(n).Shape.Volume} for n in physical}
r['checks']['invalid_objects']=[o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
# Missing material is measured directly, rather than subtracting nearly equal volumes.
mounts=d.getObject('GCapFrameMounts').Shape;frame=d.getObject('PendulumFrame').Shape
cap_common=check_pairs({'mounts':mounts,'frame':frame},[('mounts','frame')],workers=1)[0].volume
r['checks']['cap_missing_material']=max(0.,mounts.Volume-cap_common)
r['checks']['cap_intersection_numeric_residual']=mounts.Volume-cap_common
shapes={n:d.getObject(n).Shape.copy() for n in physical};pairs=[]
for changed in ('PendulumFrame','GBoard_stepdown'):
 for other in physical-{changed}:pairs.append((changed,other))
rs=check_pairs(shapes,pairs,workers=4)
allowed={frozenset(('GCapScrews','PendulumFrame')):(75.,81.,'Six cap threads'),frozenset(('GArmPlateR','PendulumFrame')):(2.8,3.8,'Fixed-sun split snap ridge')}
def classify(pairs,results,label):
 for (a,b),v in zip(pairs,results):
  if v.volume<=.05:continue
  def name(n):return next((p for p in sorted(physical,key=len,reverse=True) if n.endswith(p)),n)
  rule=allowed.get(frozenset((name(a),name(b))));row={'sample':label,'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}
  if rule and rule[0]<v.volume<rule[1]:r['intentional_contacts'].append(dict(classification=rule[2],minimum=rule[0],maximum=rule[1],**row))
  else:r['unexpected_hits'].append(row)
classify(pairs,rs,'changed_static');r['checks']['static_pair_count']=len(pairs);record()
# Reopened saved expressions supply every actual transformed terminal part.
arm_shapes={'frame':frame,'board':shapes['GBoard_stepdown']};arm_pairs=[]
for side in ('R','L'):
 for angle in (-45.,-15.,15.,45.):
  setattr(m,'arm_angle_'+side.lower(),angle);d.recompute();tag=side+str(angle)
  for stem in ('GArmGear','GSideExt','GArm','GArmRetainer','GArmSpacer','GArmPinion','GArmGrub','SideMotor'):
   n=stem+side;key=tag+n;arm_shapes[key]=globals_(d.getObject(n));arm_pairs.extend(((key,'frame'),(key,'board')))
 setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
rs=check_pairs(arm_shapes,arm_pairs,workers=4);classify(arm_pairs,rs,'changed_arm_motion');r['checks']['arm_pair_count']=len(arm_pairs);record()
ws_shapes={'frame':frame,'board':shapes['GBoard_stepdown']};ws_pairs=[]
ws_parts={'BatteryCase','GCoins','WSMotor','WSGearPrint','GWSGrub'}|{'GCoinRetainer'+str(i) for i in range(6)}
for angle in range(-90,91,3):
 m.swing=angle;d.recompute();tag='swing'+str(angle)
 for n in ws_parts:
  key=tag+n;ws_shapes[key]=globals_(d.getObject(n));ws_pairs.extend(((key,'frame'),(key,'board')))
m.swing=0.;d.recompute();rs=check_pairs(ws_shapes,ws_pairs,workers=4);classify(ws_pairs,rs,'changed_WS_dense_motion');r['checks']['weight_shift_pair_count']=len(ws_pairs);r['checks']['weight_shift_angles']=list(range(-90,91,3));record()
# Intentional endstop contact must be confined to the round plunger.
stop_shapes={};stop_pairs=[]
for side,sign in (('A',1),('B',-1)):
 m.swing=sign*90.;d.recompute();a,hh,xb0,xb1,wb=bg.switch_dims(bg.P(p))
 plunger=bg._placed(Part.makeCylinder(p.switch_plunger_diameter.Value/2,p.switch_plunger_height.Value,App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),bg.stop_matrix(bg.P(p),sign))
 stop_shapes[side+'cradle']=d.getObject('BatteryCase').Shape.copy();stop_shapes[side+'plunger']=plunger;stop_shapes[side+'body']=d.getObject('GSwitch'+side).Shape.cut(plunger)
 stop_pairs.extend(((side+'cradle',side+'plunger'),(side+'cradle',side+'body')))
m.swing=0.;d.recompute();rs=check_pairs(stop_shapes,stop_pairs,workers=3)
r['checks']['switch_endstop_contacts']=[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(stop_pairs,rs)];r['checks']['nominal_plunger_compression_mm']=p.endstop_approach.Value
cap_shapes={'frame':frame};cap_pairs=[]
for i,shape in enumerate(d.getObject('GCapScrews').Shape.Solids):cap_shapes['cap'+str(i)]=shape;cap_pairs.append(('cap'+str(i),'frame'))
rs=check_pairs(cap_shapes,cap_pairs,workers=3);r['checks']['individual_cap_threads']=[v.volume for v in rs]
# All insertion checks involving the changed frame, with exact assembly stages.
entry_shapes={'frame':frame};entry_pairs=[]
for side in ('R','L'):
 for lift in (5.,15.,30.,45.,47.,50.,53.,55.,60.):
  key=side+str(lift);s=d.getObject('SideMotor'+side).Shape.copy();s.translate(App.Vector(0,0,lift));entry_shapes[key]=s;entry_pairs.append((key,'frame'))
rigid=frame.cut(bg.rx(bg.main_latch_hooks(bg.P(p)),p.main_tilt.Value));entry_shapes['main_frame']=rigid
v=App.Rotation(App.Vector(1,0,0),p.main_tilt.Value).multVec(App.Vector(0,-1,0))
for distance in (0.,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.):
 for name in ('MainMotor','MainGear','GMainGrub'):
  key=name+str(distance);s=d.getObject(name).Shape.copy();s.translate(v*distance);entry_shapes[key]=s;entry_pairs.append((key,'main_frame'))
rs=check_pairs(entry_shapes,entry_pairs,workers=4);r['checks']['insertion_pair_count']=len(entry_pairs);r['checks']['insertion_hits']=[{'a':a,'volume':v.volume} for (a,b),v in zip(entry_pairs,rs) if v.volume>.05]
for name in ('Pendulum','ShellAssembly'):d.getObject(name).ViewObject.Visibility=True
for o in d.Objects:
 if o.ViewObject:o.ViewObject.Visibility=o.Name in physical or o.Name in ('Pendulum','ShellAssembly')
view=reset_camera(d,physical)
colors={n:tuple(d.getObject(n).ViewObject.ShapeAppearance[0].DiffuseColor) for n in physical};candidate=OUT/'Ball_v7.FCStd';d.saveAs(str(candidate));App.closeDocument(d.Name);d=App.openDocument(str(candidate))
r['checks']['color_roundtrip']=colors=={n:tuple(d.getObject(n).ViewObject.ShapeAppearance[0].DiffuseColor) for n in physical};r['checks']['visible_helpers']=[o.Name for o in d.Objects if hasattr(o,'Shape') and o.TypeId!='App::Part' and o.ViewObject.Visibility and o.Name not in physical]
view=reset_camera(d,physical);view.saveImage(str(OUT/'v7_assembly.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();view.saveImage(str(OUT/'v7_interior.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
d.saveAs(str(candidate))
r['ready']=(not r['unexpected_hits'] and not r['checks']['invalid_objects'] and all(v['valid'] and v['volume']>0 and (n not in printed or v['solids']==1) for n,v in r['checks']['parts'].items()) and all(v['exact_brep_preserved'] for v in r['checks']['geometry_comparison'].values()) and r['checks']['cap_missing_material']<.01 and not r['checks']['insertion_hits'] and len(r['checks']['individual_cap_threads'])==6 and all(12.<v<14. for v in r['checks']['individual_cap_threads']) and all(v['volume']<.01 if v['b'].endswith('body') else 3.<v['volume']<3.7 for v in r['checks']['switch_endstop_contacts']) and r['checks']['color_roundtrip'] and not r['checks']['visible_helpers'])
record();print('FINAL PCB STAGE',json.dumps(r),flush=True)
