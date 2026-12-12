"""Read-only native preservation against the preceding released layout."""
import ast
import math
from pathlib import Path
import re
import zipfile
from verify_layout_native_contract import read_native, values, sha

ROOT = Path(__file__).resolve().parents[1]
REMOVED = {7: {'GWSRetainerClip'}, 9: {'GWSRetainerClip'}}
NUMBER = re.compile(rb'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?(?![A-Za-z_])')


def brep_roundoff_only(before, after):
    """Require identical topology/text and absolute numerical changes <=1e-9.

    Normal expression reevaluation can serialize zero matrix entries as
    2.22e-16. This admits only that scale of roundoff, without rewriting the
    saved geometry or allowing a topology change.
    """
    if NUMBER.split(before) != NUMBER.split(after):
        return None
    a, b = NUMBER.findall(before), NUMBER.findall(after)
    if len(a) != len(b):
        return None
    errors = []
    for old, new in zip(a, b):
        x, y = float(old), float(new)
        if not math.isfinite(x) or not math.isfinite(y):
            return None
        errors.append(abs(x-y))
    error = max(errors, default=0.)
    if error > 1e-9:
        return None
    return {'numeric_tokens': len(a), 'max_absolute_numeric_error': error,
            'absolute_tolerance': 1e-9, 'identical_nonnumeric_structure': True}


def read_brep_payloads(path, nodes):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(prop.get('file')) for n, obj in nodes.items()
                if (prop := obj.find("./Properties/Property[@name='Shape']/Part")) is not None and prop.get('file')}


def placement_equal(before, after):
    def read(node):
        p = node.find("./Properties/Property[@name='Placement']/PropertyPlacement")
        return None if p is None else ([float(p.get(n)) for n in ('Px', 'Py', 'Pz')],
                                     [float(p.get(n)) for n in ('Q0', 'Q1', 'Q2', 'Q3')])
    a, b = read(before), read(after)
    if a is None or b is None:
        return a == b
    assert all(math.isfinite(x) for values in (*a, *b) for x in values)
    translation = max(abs(x-y) for x, y in zip(a[0], b[0]))
    rotation = min(max(abs(x-y) for x, y in zip(a[1], b[1])),
                   max(abs(x+y) for x, y in zip(a[1], b[1])))
    return max(translation, rotation) <= 1e-9


def contract(path):
    result = {}
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ('PRINTED', 'HARDWARE'):
                    result[target.id] = set(ast.literal_eval(node.value))
    assert result.get('PRINTED') and result.get('HARDWARE')
    assert not result['PRINTED'] & result['HARDWARE']
    return result


def verify(version, candidate, geometry_proof=None):
    assert version in (7, 8)
    baseline = ROOT/f'Ball_v{version}.FCStd'
    old, old_breps = read_native(baseline)
    nodes, breps = read_native(candidate)
    prior = contract(ROOT/f'_v{version}_integral.py')
    current = contract(ROOT/f'_v{version}_practical.py')
    assert current['HARDWARE'] == prior['HARDWARE']
    assert current['PRINTED'] == prior['PRINTED'] - REMOVED[version]
    physical = current['PRINTED'] | current['HARDWARE']
    assert not REMOVED[version] & nodes.keys(), 'Removed loose parts remain in the model'
    serialized_changes = {n for n in physical if breps[n] != old_breps[n]}
    before_payloads = read_brep_payloads(baseline, old)
    after_payloads = read_brep_payloads(candidate, nodes)
    roundoff = {}
    for n in serialized_changes:
        proof = brep_roundoff_only(before_payloads[n], after_payloads[n])
        if proof is not None:
            roundoff[n] = proof
    geometric = {}
    if geometry_proof is not None:
        assert geometry_proof['ready'] and geometry_proof['version'] == version
        assert geometry_proof['baseline_sha256'] == sha(baseline.read_bytes())
        assert geometry_proof['candidate_sha256'] == sha(candidate.read_bytes())
        for n, proof in geometry_proof['parts'].items():
            assert proof['ready'] and proof['valid'] and proof['baseline_solids'] == proof['candidate_solids'] > 0
            assert (proof['baseline_brep_sha256'], proof['candidate_brep_sha256']) == (old_breps[n], breps[n])
            numbers = [proof[k] for k in ('removed_volume_mm3', 'added_volume_mm3', 'max_bound_delta_mm', 'COM_delta_mm')]
            assert all(math.isfinite(x) for x in numbers)
            fuzzy = proof.get('boolean_fuzzy_tolerance_mm', 0.)
            assert math.isfinite(fuzzy) and 0 <= fuzzy <= 1e-8
            assert all(-1e-6 <= x <= 1e-5 for x in numbers[:2])
            assert all(0 <= x <= 1e-7 for x in numbers[2:])
            geometric[n] = proof
    changed = serialized_changes-roundoff.keys()-geometric.keys()
    allowed = {'PendulumFrame', 'Battery', 'GXT60', 'BatteryCase', 'GArmPlateR', 'CapR', 'CapL', 'GArmLidR', 'GArmLidL'}
    if version == 9:
        allowed.add('BatteryCase')
    assert changed <= allowed, 'Unexpected retained geometry change: '+str(changed-allowed)
    assert not {'MainGear', 'WSGearPrint', 'GArmPinionR', 'GArmPinionL'} & changed, 'User-tested stepper pinion geometry changed'
    protected = ('ShellRightJ', 'ShellLeftJ', 'PoleBearingR', 'PoleBearingL', 'GCoins')
    assert not set(protected) & changed
    parents = {}
    for title, objects in (('before', old), ('after', nodes)):
        parents[title] = {n: set() for n in physical}
        for group, node in objects.items():
            for link in node.findall("./Properties/Property[@name='Group']/LinkList/Link"):
                if link.get('value') in physical:
                    parents[title][link.get('value')].add(group)
    assert parents['before'] == parents['after'], 'Physical assembly parents changed'
    stable_poses = physical-{'Battery', 'GXT60'}
    groups = set().union(*parents['before'].values())
    for n in stable_poses | groups:
        assert placement_equal(old[n], nodes[n]), 'Unexpected placement change: '+n
        assert values(old[n]).get('ExpressionEngine') == values(nodes[n]).get('ExpressionEngine'), 'Motion expressions changed: '+n
    old_values, new_values = values(old['Params']), values(nodes['Params'])
    differences = {n for n in old_values.keys() | new_values.keys() if old_values.get(n) != new_values.get(n)}
    assert all(n in {'battery_x', 'side_winder_x', 'side_winder_length', 'side_winder_height', 'main_winder_x', 'main_winder_y0', 'main_winder_y1', 'main_winder_height', 'ExpressionEngine'} or n.startswith('practical_') for n in differences), 'Unexpected dimension changes: '+str(differences)
    for name in ('MainMotorShaft', 'WSMotorShaft', 'SideMotorRShaft', 'SideMotorLShaft'):
        prop = nodes[name].find("./Properties/Property[@name='Height']/Float")
        assert prop is not None and abs(float(prop.get('value'))-23.5) < 1e-8
    return {'ready': True, 'version': version, 'candidate_sha256': sha(candidate.read_bytes()),
            'baseline_sha256': sha(baseline.read_bytes()), 'removed_loose_parts': sorted(REMOVED[version]),
            'changed_retained_breps': sorted(changed),
            'byte_identical_retained_breps': sorted(physical-serialized_changes),
            'strict_roundoff_equivalent_breps': roundoff, 'changed_params': sorted(differences),
            'saved_geometry_equivalent_breps': geometric,
            'retained_motion_expressions_and_assembly_parents_preserved': True,
            'user_tested_main_pinion_unchanged': True,
            'stock_shafts_V2_shells_bearings_and_moving_coins_unchanged': True,
            'scope': 'Native preservation only; changed geometry and flexible catches require their separate assembly, collision and printing proofs.'}
