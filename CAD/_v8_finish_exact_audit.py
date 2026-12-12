"""Finish unchanged V8's interrupted mount audit and verify service prerequisites.

The completed operating prefix stays immutable, including its four failed
counterfactual service paths. Actual service removes an exposed switch keeper
before the main key, and the right side winding flange before the main flange.
No document or generator is changed or saved by this audit.
"""
import ast, hashlib, itertools, json, math, os, sys
from pathlib import Path
import FreeCAD as App, FreeCADGui as Gui
import ballgen8_functional
import ballgen8_screwfree as bg

R = Path(__file__).parent
O = Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path[:0] = [str(R), str(R / 'tools')]
from parallel_collision import check_pairs
from _v8_screwfree_mount_audit import run as mount_audit

H = 'd5b5b6dc0bdd3b51e34b472148edf17a8ca64df94bf7f5e676377501a43d8227'
G = 'bc042baaa6d7acc2ec31e956ea6e5f32ba4359c632bbde0d14fee22fa2f24033'
C = 'd6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
source = R / 'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'
prefix = R / 'screwfree_v8/audit_core_prefix_024519/screwfree_audit.json'
assert sha(source) == H and sha(R / 'generator/ballgen8_screwfree.py') == G
assert sha(R / 'tools/parallel_collision.py') == C
report = json.loads(prefix.read_text())
assert report['input_sha256'] == H and report['generator_sha256'] == G
assert report['helper_sha256'] == C and len(report['batches']) == 308
original_issues = report['unresolved']
assert len(original_issues) == 4
for issue in original_issues:
    assert (issue['batch'] in {'main_key_service_16','main_key_service_32','main_key_service_64'}
            and set(issue['pair']) == {'key','GSwitchKeeperA'}) or (
            issue['batch'] == 'winder_keeper_overhead_Main1_6'
            and set(issue['pair']) == {'key','GWinderKeeperR0'})
for b in report['batches']:
    assert len(b['results']) == b['pairs']
    assert all(math.isfinite(x['volume_mm3']) and x['volume_mm3'] >= -1e-6 for x in b['results'])
names = {b['name'] for b in report['batches']}
angles = list(range(-90,91,3)) + [-88.5,-73.5,-58.5,-28.5,-1.5,1.5,28.5,58.5,73.5,88.5]
assert {'ws_'+str(a) for a in angles}.issubset(names)
assert 'cnc_released_entry_80' in names and 'static' in names
assert all('winder_keeper_overhead_R0_'+str(x) in names for x in (0,.3,.5,1,2,4,6,10))
assert all(not b['hits'] for b in report['batches'] if b['name'].startswith('winder_keeper_overhead_R0_'))

def replaced(name):
    return name.startswith(('main_key_service_', 'winder_keeper_overhead_Main1_', 'cnc_released_entry_'))
report['rejected_service_orders'] = [b for b in report['batches'] if b['name'].startswith(('main_key_service_', 'winder_keeper_overhead_Main1_'))]
report['restarted_partial_mount_batches'] = [b['name'] for b in report['batches'] if b['name'].startswith('cnc_released_entry_')]
report['batches'] = [b for b in report['batches'] if not replaced(b['name'])]
report['original_service_issues'] = original_issues
report['unresolved'] = []
report['ready'] = False
report['status'] = 'finishing_mount_and_ordered_service_checks'
report['core_prefix_provenance'] = {'job':'20261101T024519-3b175f756cef','file_sha256':sha(prefix),
    'original_audit_sha256':report['audit_sha256'], 'completed_raw_pairs':32940,
    'interruption':'Unit mismatch in mount checker; completed operating batches preserved.'}
report['completion_audit_sha256'] = sha(Path(__file__))
report['mount_audit_sha256'] = sha(R / '_v8_screwfree_mount_audit.py')

contract = {}
for node in ast.parse((R / '_v8_screwfree.py').read_text()).body:
    if isinstance(node,ast.Assign):
        for target in node.targets:
            if isinstance(target,ast.Name) and target.id in {'PRINTED','HARDWARE'}:
                contract[target.id] = set(ast.literal_eval(node.value))
printed = contract['PRINTED']; physical = printed | contract['HARDWARE']
d = App.openDocument(str(source)); p = bg.P(d.Params)
assert all(abs(float(getattr(d.Motion,n))) < 1e-9 for n in ('swing','arm_angle_r','arm_angle_l','chassis_angle','shell_angle'))
def world(obj):
    s=obj.Shape.copy();s.Placement=obj.getGlobalPlacement()*obj.Placement.inverse()*s.Placement;return s
neutral = {n:world(d.getObject(n)) for n in physical}
def save():
    (O / 'v8_finished_exact_audit.json').write_text(json.dumps(report,indent=2))
def batch(name,shapes,pairs,allow=None):
    assert name not in {b['name'] for b in report['batches']}
    rows = check_pairs(shapes,pairs,workers=3)
    assert len(rows) == len(pairs)
    hits=[]
    for pair,row in zip(pairs,rows):
        assert math.isfinite(row.volume) and row.volume >= -1e-6
        if row.volume > .001:
            hit={'pair':list(pair),'volume':row.volume,'bounds':row.bounds,'accepted':False}
            hits.append(hit);report['unresolved'].append({'batch':name,**hit})
    report['batches'].append({'name':name,'pairs':len(pairs),'hits':hits,'results':[
        {'pair':list(pair),'volume_mm3':row.volume,'bounds':row.bounds} for pair,row in zip(pairs,rows)]})
    save();print('FINISH_BATCH',name,len(pairs),'hits',len(hits),flush=True)
    return rows
save()
mount_audit(d,bg,physical,neutral,report,batch,check_pairs)
for distance in (0,.3,1,2,4,8,16,32,64):
    key=bg.sf_main_fork(p,.9);key.translate(App.Vector(0,distance,0))
    blockers=physical-{'ShellRightJ','ShellLeftJ','GMainPinionFork','GSwitchKeeperA'}
    shapes={'key':key,**{n:neutral[n] for n in blockers}}
    batch('main_key_after_switch_keeper_A_'+str(distance),shapes,[('key',n) for n in blockers])
for lift in (0,.3,.5,1,2,4,6,10):
    key=bg.sf_winder_service(p,'Main',1,lift)
    blockers=physical-{'ShellRightJ','ShellLeftJ','GWinderKeeperMain1','GWinderKeeperR0'}
    shapes={'key':key,**{n:neutral[n] for n in blockers}}
    batch('main_winder_after_right_flange_'+str(lift),shapes,[('key',n) for n in blockers])
report['service_order_resolutions'] = [
    {'remove_first':'GSwitchKeeperA','then':'GMainPinionFork',
     'prerequisite_proof':'switch_keeper_release_A and switch_keeper_tool_A with main key installed',
     'installation':'Main key before switch keeper; boards removed for keeper release access.'},
    {'remove_first':'GWinderKeeperR0','then':'GWinderKeeperMain1',
     'prerequisite_proof':'Completed prefix winder_keeper_overhead_R0_* with main flange installed',
     'installation':'Main winding flanges before side flanges; remove side flanges first for coil service.'}]
report['final_topology']={n:{'valid':s.isValid(),'solids':len(s.Solids),'volume_mm3':s.Volume} for n,s in neutral.items()}
report['colors']={n:{'visible':d.getObject(n).ViewObject.Visibility,'diffuse':list(d.getObject(n).ViewObject.ShapeAppearance[0].DiffuseColor[:3])} for n in physical}
report['input_file_unchanged'] = sha(source) == H
report['gates'] = {
    'completed_operating_prefix_preserved':True,
    'all_new_batches_complete':all(len(b['results'])==b['pairs'] for b in report['batches']),
    'actual_ordered_paths_clear':not report['unresolved'],
    'fixed_hardware_54_capture_directions':len(report['fixed_hardware_restraint'])==54 and all(x['total_common_mm3']>.001 for x in report['fixed_hardware_restraint']),
    'cnc_leaf_connected_all5_release_states':len(report['cnc_leaf_release'])==5 and all(x['valid'] and x['solids']==1 for x in report['cnc_leaf_release']),
    'all57physical_valid':len(neutral)==57 and all(x['valid'] and x['volume_mm3']>0 and (n not in printed or x['solids']==1) for n,x in report['final_topology'].items()),
    'colors_visible':all(x['visible'] for x in report['colors'].values()),
    'all_source_proxies_current':all(o.Proxy.dumps().get('revision')==G for o in d.Objects if hasattr(o,'Kind')),
    'input_unchanged':report['input_file_unchanged']}
report['ready']=all(report['gates'].values())
report['status']='passed' if report['ready'] else 'failed'
save();print('FINISHED_EXACT_V8',report['ready'],report['unresolved'],flush=True)
if not report['ready']:raise RuntimeError('V8 unfinished or failed gates')
