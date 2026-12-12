"""Read-only input audit: all booleans operate on copies; never saveDocument."""
import FreeCAD as A, Part, json, hashlib, sys, platform, subprocess, traceback
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
V=A.Vector
INPUTS=[('connected','outputs/cnc-shield-spacing/Ball_v8_spatial_elbows_connected.FCStd','54c6eec01c210cba824bfaed16b64d21c25bb55a2c025c98b276513f9278cdb7'),('compact','outputs/spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd','2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b'),('powered','outputs/spatial-elbow-cord/Ball_v8_spatial_elbows.FCStd','98461adc73ad4b3c4d96def1e0e856d584cb8aa9faa17cb5aaab95cdc033624f')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mat(p):return list(p.toMatrix().A)
def bbox(s):
 b=s.BoundBox
 return [b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]
def desc(s):return dict(volume_mm3=s.Volume,bounds_mm=bbox(s),solids=len(s.Solids),faces=len(s.Faces),valid=s.isValid(),surface_types=sorted(set(type(f.Surface).__name__ for f in s.Faces)))
def tx(s,p):
 s=s.copy();s.Placement=p*s.Placement;return s
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
def helper(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement();return s
def parents(o):
 ret=[];p=o
 while p:
  ret.append(p.Name)
  p=p.getParentGeoFeatureGroup()
 return ret
def meta(o):
 r=dict(name=o.Name,label=o.Label,type=o.TypeId,parents=parents(o),inlist=[x.Name for x in o.InList],outlist=[x.Name for x in o.OutList],expressions=[(str(a),str(b)) for a,b in o.ExpressionEngine] if hasattr(o,'ExpressionEngine') else [],object_matrix=mat(o.Placement) if hasattr(o,'Placement') else None,global_matrix=mat(o.getGlobalPlacement()) if hasattr(o,'getGlobalPlacement') else None)
 if hasattr(o,'Shape'):
  r.update(shape_matrix=mat(o.Shape.Placement),shape=desc(o.Shape),shape_equals_object_placement=o.Shape.Placement.isSame(o.Placement,1e-9))
 try:r['visibility']=o.ViewObject.Visibility
 except:r['visibility']=None
 r['proxy']=str(getattr(o,'Proxy',None));r['linked_object']=str(getattr(o,'LinkedObject',None))
 r['custom_properties']={p:str(getattr(o,p)) for p in o.PropertiesList if p not in ['Shape'] and any(t in p.lower() for t in ['role','export','drive','source'])}
 return r
def identify(d):
 # Body identity from volume and core bounds, not a fixed subshape ordinal.
 candidates=[]
 for i,s in enumerate(d.GElbowR.Shape.Solids):
  b=s.BoundBox
  if 58000<s.Volume<62000 and abs(b.YMax+6)<.01 and abs(b.ZMin)<.01 and abs(b.ZMax-42)<.01 and abs(b.XMin-26)<.01:candidates.append(i)
 assert len(candidates)==1,candidates
 return candidates[0]
def probe(d,i,core):
 a=world(d.GElbowR).Solids[i];b=world(d.MainGear);c=tx(core,d.Pendulum.getGlobalPlacement())
 return a,b,c,a.common(b),c.common(b)
R=dict(classification='REAL_PHYSICAL_BODY_INTERFERENCE',runtime=dict(host=platform.node(),FreeCAD=A.Version(),python=sys.version),inputs=[],source_hashes={})
for tag,rel,expected in INPUTS:
 path=ROOT/rel;before=sha(path);assert before==expected,(tag,before)
 print('OPEN',tag,before,flush=True)
 d=A.openDocument(str(path));item=dict(input=rel,sha256_before=before,sha256_expected=expected)
 i=identify(d);item['identified_hand_motor_solid_index']=i
 core=Part.makeBox(34,42,42,V(26,-48,0))
 item['stored_pose']={p:str(getattr(d.Motion,p)) for p in d.Motion.PropertiesList if 'angle' in p or 'pitch' in p or 'fold' in p}
 item['objects']={n:meta(d.getObject(n)) for n in ['GElbowR','MainGear','MainGearBody','MainMotor','Pendulum','Motion'] if d.getObject(n)}
 item['ancestor_objects']={n:meta(d.getObject(n)) for n in set(parents(d.GElbowR)+parents(d.MainGear))}
 a,b,c,ab,cb=probe(d,i,core)
 item['as_loaded']={'whole_motor':desc(a),'MainGear':desc(b),'MainMotor':desc(world(d.MainMotor)),'whole_motor_gear_common':desc(ab),'core_gear_common':desc(cb)}
 item['helper_comparison']={}
 for n in ['GElbowR','MainGear','MainMotor']:
  o=d.getObject(n);w=world(o);h=helper(o)
  item['helper_comparison'][n]={'placement_matrix_max_difference':max(abs(x-y) for x,y in zip(mat(w.Placement),mat(h.Placement))),'symmetric_difference_volume_mm3':w.cut(h).Volume+h.cut(w).Volume}
 # Normalize through shared ancestor inverse, including every native object transform once.
 inv=d.Pendulum.getGlobalPlacement().inverse()
 la,lb=tx(a,inv),tx(b,inv)
 item['same_parent_coordinates']={'motor':desc(la),'gear':desc(lb),'whole_common':desc(la.common(lb)),'core_common':desc(core.common(lb)),'core_missing_from_motor_mm3':core.cut(la).Volume,'hand_vs_MainMotor_common_mm3':a.common(world(d.MainMotor)).Volume}
 item['all_elbow_solids']=[dict(index=j,**desc(s)) for j,s in enumerate(d.GElbowR.Shape.Solids)]
 for name,s in [('hand-motor',a),('MainGear',b),('MainMotor',world(d.MainMotor)),('intersection',ab),('body-core',c),('core-intersection',cb)]:s.exportBrep(str(OUT/(tag+'-'+name+'.brep')))
 # Explicit neutral and nonzero expression-driven pose, only in memory.
 item['poses']=[]
 for angle in [0,23]:
  d.Motion.chassis_angle=angle;d.recompute()
  aa,bb,cc,hit,chit=probe(d,i,core)
  gp=d.Pendulum.getGlobalPlacement();local_a=tx(aa,gp.inverse());local_b=tx(bb,gp.inverse())
  row=dict(chassis_angle_deg=angle,ancestor_global_matrix=mat(gp),motor_global_matrix=mat(d.GElbowR.getGlobalPlacement()),gear_global_matrix=mat(d.MainGear.getGlobalPlacement()),world_common=desc(hit),world_core_common=desc(chit),parent_local_common=desc(local_a.common(local_b)),parent_local_core_common=desc(core.common(local_b)),world_motor_bounds=bbox(aa),world_gear_bounds=bbox(bb))
  item['poses'].append(row)
  print(tag,angle,'whole',hit.Volume,'core',chit.Volume,flush=True)
 item['coupled_chassis_only_gear_phase_volume_change_mm3']=abs(item['poses'][0]['world_common']['volume_mm3']-item['poses'][1]['world_common']['volume_mm3'])
 A.closeDocument(d.Name)
 item['sha256_after']=sha(path);item['input_unchanged']=item['sha256_after']==before
 assert item['input_unchanged']
 R['inputs'].append(item)
 (OUT/'audit.json').write_text(json.dumps(R,indent=2))
for rel in ['outputs/motor-clip-mounts/attested-input-blockers.json','outputs/motor-clip-mounts/source_blockers.py','outputs/motor-clip-mounts/compact_blockers.py','outputs/motor-clip-mounts/compound-motor-inventory.json','outputs/motor-clip-mounts/inventory.json','outputs/motor-clip-mounts/apply_motors.py','outputs/spatial-elbow-cord-compact/environment.py','outputs/spatial-elbow-cord-compact/apply_compact.py','outputs/newton-bootstrap/incoming/outputs/arm-face-8mm/add_hand_dof.py','outputs/newton-bootstrap/incoming/outputs/arm-face-8mm/save_simple_elbow.py','CAD/_v9_practical.py']:
 p=ROOT/rel
 if p.exists():R['source_hashes'][rel]=sha(p)
R['scope_correction']='environment.py generates changed/new vs environment only; GElbowR and MainGear are both unchanged environment. Pair omitted entirely, not filtered by rotor intentional-contact exclusion. Prior checks remain valid within their stated generated scope; no whole-assembly clearance claim.'
R['recommendation']='Coordinator design decision needed: relocate internal hand motor and reroute inboard belt to same coaxial output, preserve compact external joint and MainMotor/MainGear interfaces. No fix attempted. Expand physical-pair inventory to eight motors, main gear, bodies, full new mount/service paths.'
(OUT/'audit.json').write_text(json.dumps(R,indent=2))
(OUT/'sourcehashes.json').write_text(json.dumps(R['source_hashes'],indent=2))
print('COMPLETE',flush=True)
