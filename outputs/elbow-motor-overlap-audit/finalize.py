"""Lightweight reporting and final SHA attestation; no CAD operations."""
import json,hashlib,math
from pathlib import Path
O=Path(__file__).resolve().parent;ROOT=O.parents[1]
r=json.loads((O/'audit.json').read_text())
for i in r['inputs']:
 if 'pose_invariance_error_mm3' in i:i['coupled_chassis_only_gear_phase_volume_change_mm3']=i.pop('pose_invariance_error_mm3')
 i['plain_analytic_bodybox_gear_common_mm3']=i['as_loaded']['core_gear_common']['volume_mm3']
 i['actual_existing_motor_material_bodybox_gear_common_mm3']=i['actual_motor_body_core']['gear_common_mm3']
 i['bounds_reporting_note']='bounds_mm fields are OCC BRep BoundBox values, potentially conservative for trimmed curved surfaces; not tight spatial limits. Core operands and output file correspondence checked. core_topology_details reports independent vertex extents, not a substitute tight bounding box: x26..60 and z0..42 for the body core, x26..60 and z3.763271..42 for its gear common. No field mix was found. Positive actual material volume is the diagnostic proof.'
 gear=next(c for c in i['gear_cylinders_world'] if abs(c['radius']-2.65)<1e-6)
 shaft=next(c for c in i['MainMotor_cylinders_world'] if abs(c['radius']-2.5)<1e-6)
 i['physical_axis_evidence']={'gear_bore_radius_mm':gear['radius'],'main_motor_shaft_radius_mm':shaft['radius'],'gear_axis_yz_mm':gear['center'][1:],'MainMotor_axis_yz_mm':shaft['center'][1:],'axis_direction':gear['axis'],'nominal_hand_motor_axis_yz_mm':[-27,21],'parallel_axis_separation_to_hand_mm':math.hypot(gear['center'][1]+27,gear['center'][2]-21),'interpretation':'MainGear bore coaxial with separate MainMotor shaft; not hand shaft nominal capture.'}
 p=ROOT/i['input'];i['sha256_final']=hashlib.sha256(p.read_bytes()).hexdigest();assert i['sha256_final']==i['sha256_before'];i['input_unchanged']=True
r['environment_scope_evidence']=json.loads((O/'environment-scope.json').read_text())
r['source_history_limits']=['Supplied add_hand_dof.py verified at provided path; hand core and MainGear omission confirmed.','save_simple_elbow.py was not available at supplied incoming path; its asserted keep-drive history was not independently verified. Final CAD in all three inputs directly confirms identical collision/body geometry.']
r['classification']='REAL_PHYSICAL_BODY_INTERFERENCE'
r['no_design_changes']=True
r['whole_assembly_clearance_certified']=False
for rel in ['CAD/generator/ballgen9_integral.py','outputs/spatial-elbow-cord-compact/input/visible.json','outputs/spatial-elbow-cord-compact/kinematics.json']:
 r['source_hashes'][rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
(O/'sourcehashes.json').write_text(json.dumps(r['source_hashes'],indent=2))
(O/'audit.json').write_text(json.dumps(r,indent=2))
files=sorted(p for p in O.iterdir() if p.is_file() and p.name not in ['SHA256SUMS','finalize.log'])
(O/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in files))
print('Final SHA verified, three inputs unchanged. All outputs confined to',O)
