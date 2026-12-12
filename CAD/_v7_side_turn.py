"""Dense complete-turn proof of the corrected side screws and pinions."""
import os,sys,json,hashlib,itertools
from pathlib import Path
import FreeCAD as App
import ballgen7_functional as bg
ROOT=Path(__file__).resolve().parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(ROOT/'tools'))
from parallel_collision import check_pairs
source=json.loads((ROOT/'_v7_source_report.json').read_text());physical=set(source['checks']['parts'])
d=App.openDocument(str(ROOT/'_v7_functional_candidate.FCStd'));m=d.getObject('Motion');p=d.getObject('Params')
for side in ('R','L'):
 for stem in ('GArmPinion','GArmGrub'):
  o=d.getObject(stem+side);o.Proxy=bg.Gen.__new__(bg.Gen);o.touch()
d.recompute();shapes={n:d.getObject(n).Shape.copy() for n in physical};pairs=[];metal_pairs=[];gaps={}
angles=sorted(set(list(range(0,361,15))+[70,75,77,80,85,160,165,167,170,175,250,255,257,260,265,340,345,347,350,355]))
for side in ('R','L'):
 for pinion_angle in angles:
  output=-pinion_angle*float(p.arm_pinion_teeth)/float(p.arm_gear_teeth);setattr(m,'arm_angle_'+side.lower(),output);d.recompute();tag=side+'pinion'+str(pinion_angle)
  moving=('GArmGrub'+side,'GArmPinion'+side)
  pose_parts={'GArmGear'+side,'GSideExt'+side,'GArm'+side,'GArmRetainer'+side,'GArmSpacer'+side,'SideMotor'+side}|set(moving)
  for n in pose_parts:
   key=tag+n;shapes[key]=d.getObject(n).Shape.copy()
  for n in moving:
   for obstacle in physical-set(moving):pairs.append((tag+n,tag+obstacle if obstacle in pose_parts else obstacle))
  pairs.append((tag+moving[0],tag+moving[1]))
  motor=d.getObject('SideMotor'+side);shaft=d.getObject('SideMotor'+side+'ShaftD');steel=shaft.Shape.copy();steel.Placement=motor.getGlobalPlacement().multiply(shaft.Placement)
  shapes[tag+'steel']=steel;pair=(tag+'steel',tag+moving[0]);pairs.append(pair);metal_pairs.append(pair);gaps[pair]=steel.distToShape(shapes[pair[1]])[0]
 setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
rs=check_pairs(shapes,pairs,workers=4);hits=[];threads=[];contacts=[]
for (a,b),v in zip(pairs,rs):
 if (a,b) in gaps:contacts.append({'pose':a,'gap':gaps[(a,b)],'volume':v.volume})
 if v.volume>.05:
  row={'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}
  if 'GArmGrub' in a and 'GArmPinion' in b and 9<v.volume<11:threads.append(row)
  else:hits.append(row)
# Save/reopen with new code's source fingerprint, or an explicitly empty cache.
d.saveAs(str(OUT/'Ball_v7.FCStd'));App.closeDocument(d.Name);d=App.openDocument(str(OUT/'Ball_v7.FCStd'))
states={}
for o in d.Objects:
 if hasattr(o,'Kind'):
  state=o.Proxy.dumps();states[o.Name]={'revision_matches':state['revision']==bg._GENERATOR_REVISION,'cache_empty':state.get('geometry_signature') is None,'proxy_module':type(o.Proxy).__module__}
r={'ready':not hits and len(contacts)==2*len(angles) and all(x['gap']<.05 and x['volume']<.01 for x in contacts) and all(x['revision_matches'] and x['proxy_module']=='ballgen7_functional' for x in states.values()),'generator_sha256':bg._GENERATOR_REVISION,'pinion_angles_deg':angles,'pair_count':len(pairs),'unexpected_hits':hits,'bounded_threads':threads,'actual_side_steel_contacts':contacts,'saved_proxy_caches':states}
(OUT/'v7_side_turn.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
