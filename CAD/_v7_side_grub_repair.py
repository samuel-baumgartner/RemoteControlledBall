"""Targeted repair of four parts after the full V7 collision run.

Only side pinion radial pilots and their grub screws move0.5mm axially. Every
other physical BREP must remain byte-identical, and only named thread/snap
engagements within measured bounds are allowed. No original CAD is overwritten.
"""
import os,json,sys,hashlib,itertools,math
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
import ballgen7_functional as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
source=json.loads((ROOT/'_v7_source_report.json').read_text());physical=set(source['checks']['parts'])
r={'ready':False,'source_full_job':'20261031T194954-da4bcd3d65e3','generator_sha256':hashlib.sha256(Path(bg.__file__).read_bytes()).hexdigest(),'checks':{},'intentional_contacts':[],'unresolved':[]}
def record(): (OUT/'v7_side_grub_report.json').write_text(json.dumps(r,indent=2))
d=App.openDocument(str(ROOT/'_v7_functional_candidate.FCStd'));p=d.getObject('Params');m=d.getObject('Motion');changed={'GArmPinionR','GArmPinionL','GArmGrubR','GArmGrubL'}
def brep_hash(o):return hashlib.sha256(o.Shape.exportBrepToString().encode()).hexdigest()
before={n:brep_hash(d.getObject(n)) for n in physical}
for n in changed:
 obj=d.getObject(n);obj.Proxy=bg.Gen.__new__(bg.Gen);obj.touch()
d.recompute()
r['checks']['unaffected_breps_unchanged']={n:brep_hash(d.getObject(n))==v for n,v in before.items() if n not in changed}
r['checks']['changed_parts']={n:{'valid':d.getObject(n).Shape.isValid(),'solids':len(d.getObject(n).Shape.Solids)} for n in changed}
# All original measured contacts remain raw; only these bounded pairs are fits.
allowed={frozenset(('GArmGrub'+s,'GArmPinion'+s)):(9.,11.,'M3x5 pinion thread') for s in ('R','L')}
allowed.update({frozenset(('GArmRetainer'+s,'GSideExt'+s)):(19.,21.,'M3x10 extension thread') for s in ('R','L')})
allowed.update({frozenset(('GCapScrews','PendulumFrame')):(75.,81.,'Six cap threads; each measured separately'),frozenset(('GMainGrub','MainGear')):(12.,13.,'M3x6 main thread'),frozenset(('GWSGrub','WSGearPrint')):(7.5,8.7,'M3x4 WS thread'),frozenset(('GArmPlateR','PendulumFrame')):(2.8,3.8,'Positive fixed-sun split snap ridge')})
def classify(rows,label):
 for row in rows:
  a,b=row['a'],row['b'];pair=frozenset((a,b));rule=allowed.get(pair)
  if rule and rule[0]<=row['volume']<=rule[1]:r['intentional_contacts'].append(dict(sample=label,classification=rule[2],minimum=rule[0],maximum=rule[1],**row))
  else:r['unresolved'].append(dict(sample=label,**row))
# Old side-grub/steel contacts are replaced by explicit corrected checks below.
for label in ('static_overlaps','arm_motion_overlaps','weight_shift_overlaps'):
 rows=[]
 for row in source['checks'].get(label,[]):
  def normalize(name):
   return next((n for n in sorted(physical,key=len,reverse=True) if name.endswith(n)),name)
  q=dict(row,a=normalize(row['a']),b=normalize(row['b']))
  if q['a'] in changed or q['b'] in changed:continue
  rows.append(q)
 classify(rows,label)
shapes={n:d.getObject(n).Shape.copy() for n in physical};pairs=[];gaps={};contacts=[]
for side in ('R','L'):
 for angle in (-45.,-15.,0.,15.,45.):
  setattr(m,'arm_angle_'+side.lower(),angle);d.recompute();tag=side+str(angle)
  for name in ('GArmPinion'+side,'GArmGrub'+side):
   key=tag+name;shapes[key]=d.getObject(name).Shape.copy()
   for other in physical:
    if other not in changed:
     other_key=tag+other
     shapes[other_key]=d.getObject(other).Shape.copy();pairs.append((key,other_key))
  motor=d.getObject('SideMotor'+side);shaft=d.getObject('SideMotor'+side+'ShaftD')
  steel=shaft.Shape.copy();steel.Placement=motor.getGlobalPlacement().multiply(shaft.Placement)
  sk=tag+'steel';gk=tag+'GArmGrub'+side;shapes[sk]=steel;pair=(sk,gk);pairs.append(pair);gaps[pair]=steel.distToShape(shapes[gk])[0];contacts.append(pair)
  pairs.append((tag+'GArmGrub'+side,tag+'GArmPinion'+side))
 setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
pairs.extend(itertools.combinations(sorted(changed),2))
rs=check_pairs(shapes,pairs,workers=4)
rows=[];steel_rows=[]
for (a,b),v in zip(pairs,rs):
 if (a,b) in gaps:steel_rows.append({'pose':a,'gap':gaps[(a,b)],'volume':v.volume})
 if v.volume>.05:
  def name(n):return next((p for p in sorted(physical,key=len,reverse=True) if n.endswith(p)),n)
  rows.append({'a':name(a),'b':name(b),'volume':v.volume,'bounds':v.bounds,'pose':a})
classify(rows,'corrected_side_motion')
r['checks']['corrected_pair_count']=len(pairs);r['checks']['side_steel_contacts']=steel_rows
# A six-screw aggregate cannot hide an absent or decorative screw.
cap=d.getObject('GCapScrews').Shape.Solids;cap_shapes={'frame':d.getObject('PendulumFrame').Shape};cap_pairs=[]
for i,s in enumerate(cap):cap_shapes['cap'+str(i)]=s;cap_pairs.append(('cap'+str(i),'frame'))
rs=check_pairs(cap_shapes,cap_pairs,workers=3)
r['checks']['individual_cap_threads']=[{'screw':a,'volume':v.volume,'valid':cap_shapes[a].isValid(),'bounds':[cap_shapes[a].BoundBox.XMin,cap_shapes[a].BoundBox.XMax,cap_shapes[a].BoundBox.YMin,cap_shapes[a].BoundBox.YMax,cap_shapes[a].BoundBox.ZMin,cap_shapes[a].BoundBox.ZMax]} for (a,b),v in zip(cap_pairs,rs)]
# Corrected side screw approaches with shell halves and lids removed.
tool_shapes={n:d.getObject(n).Shape.copy() for n in physical};tool_pairs=[]
for side,sign in (('R',1),('L',-1)):
 g=bg.arm_gear_geom(bg.P(p));key='tool'+side;tool_shapes[key]=Part.makeCylinder(1.,30,App.Vector(sign*(g['xg0']-1.5),g['y'],g['z']+2.5-p.shaft_flat_depth.Value+5.5),App.Vector(0,0,1))
 for other in physical-{'ShellRightJ','ShellLeftJ','GArmLidR','GArmLidL','GArmGrubR','GArmGrubL'}:tool_pairs.append((key,other))
rs=check_pairs(tool_shapes,tool_pairs,workers=3);r['checks']['corrected_tool_hits']=[{'tool':a,'part':b,'volume':v.volume} for (a,b),v in zip(tool_pairs,rs) if v.volume>.05]
for name in ('Pendulum','ShellAssembly'):d.getObject(name).ViewObject.Visibility=True
for obj in d.Objects:
 if obj.ViewObject:obj.ViewObject.Visibility=obj.Name in physical or obj.Name in ('Pendulum','ShellAssembly')
view=Gui.activeDocument().activeView();view.setCameraType('Orthographic');view.viewAxonometric();view.fitAll();Gui.updateGui();view.saveImage(str(OUT/'v7_assembly.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=False
Gui.updateGui();view.saveImage(str(OUT/'v7_interior.png'),1600,1200,'White')
for n in ('ShellRightJ','ShellLeftJ'):d.getObject(n).ViewObject.Visibility=True
r['checks']['invalid_objects']=[o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
r['ready']=(not r['unresolved'] and not r['checks']['invalid_objects'] and all(r['checks']['unaffected_breps_unchanged'].values()) and all(v['valid'] and v['solids']==1 for v in r['checks']['changed_parts'].values()) and len(steel_rows)==10 and all(v['gap']<.05 and v['volume']<.01 for v in steel_rows) and len(cap)==6 and all(12.<v['volume']<14. for v in r['checks']['individual_cap_threads']) and not r['checks']['corrected_tool_hits'])
d.saveAs(str(OUT/'Ball_v7.FCStd'));record();print(json.dumps(r),flush=True)
