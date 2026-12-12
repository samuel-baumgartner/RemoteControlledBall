"""Complete remaining motion gates, retaining passed exact assembly evidence."""
import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
source=(R/'_v8_integral_audit.py').read_text()
prefix=R/'revision_integral_v8/evidence/assembly_prefix/integral_audit.json'
saved=json.loads(prefix.read_text())
required={'all_current_physical_static','exposed_release_tool_approaches','actual_WS_motor_rear_bench_entry_top_released','actual_WS_pinion_first_into_empty_fork','loaded_WS_module_onto_journal_before_sun','fixed_sun_entry_after_loaded_module','WS_six_axis_torque_and_XT_six_axis_capture','whole_mated_XT60_open_track_service','female_unplug_after_integral_jaw_release'}
assert set(saved['batches'])==required and all(q['passed']for q in saved['batches'].values())and not saved['unresolved']
namespace={'__file__':str(R/'_v8_integral_audit.py'),'__name__':'__main__'}
setup=source[:source.index("batch('all_current_physical_static'")]
exec(compile(setup,str(R/'_v8_integral_audit.py'),'exec'),namespace)
assert namespace['r']['candidate_sha256']==saved['candidate_sha256']and namespace['r']['generator_sha256']==saved['generator_sha256']
saved.pop('exception',None);saved.update(assembly_prefix_sha256=hashlib.sha256(prefix.read_bytes()).hexdigest(),motion_completion_audit_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),protocol_fix='The old motion harness assumed Compound.CenterOfMass; explicit volume-weighted solid COM fixes that test-only error. No native/source geometry changed. Motor/pinion internal51:15 self rotation uses full conservative shaft/pinion envelopes, checked to contain actual document poses, while rigid parts use exact carrier transforms.')
namespace['r']=saved;namespace['ws']={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL'}
tail=source[source.index('# New geometry is posed analytically'):]
exec(compile(tail,str(R/'_v8_integral_audit.py'),'exec'),namespace)
