"""Independently compare saved retained geometry after ordinary recomputation.

Run only in a shared FreeCAD job. No document is changed or saved here.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import FreeCAD as A

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0, str(ROOT/'tools'))
from verify_practical_native_contract import contract, read_brep_payloads, brep_roundoff_only
from verify_layout_native_contract import read_native

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
versions = {int(v) for v in os.environ['CAD_VERIFY_VERSIONS'].split(',')}
spec = {r['version']: r for r in json.loads((ROOT/'revision_practical_candidates.json').read_text())['models']}
results = []


def world(obj):
    s = obj.Shape.copy()
    s.Placement = obj.getGlobalPlacement()*obj.Placement.inverse()*s.Placement
    return s


def bounds(s):
    b = s.BoundBox
    return [b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax]


def center(s):
    return sum((q.CenterOfMass*q.Volume for q in s.Solids), A.Vector())/sum(q.Volume for q in s.Solids)


for v in sorted(versions):
    baseline, candidate = OUT/f'baseline_v{v}.FCStd', ROOT/f'Ball_v{v}.FCStd'
    expected = spec[v]
    assert sha(candidate) == expected['model_sha256']
    old_nodes, old_hashes = read_native(baseline)
    nodes, hashes = read_native(candidate)
    old_bytes, new_bytes = read_brep_payloads(baseline, old_nodes), read_brep_payloads(candidate, nodes)
    typed = contract(ROOT/f'_v{v}_practical.py')
    physical = typed['PRINTED'] | typed['HARDWARE']
    intended = {'PendulumFrame', 'Battery', 'GXT60', 'BatteryCase', 'GArmPlateR', 'CapR', 'CapL', 'GArmLidR', 'GArmLidL'}
    # Byte-identical and strict tokenwise roundoff proofs require no Boolean.
    names = sorted(n for n in physical-intended if old_hashes[n] != hashes[n]
                   and brep_roundoff_only(old_bytes[n], new_bytes[n]) is None)
    before = A.openDocument(str(baseline))
    after = A.openDocument(str(candidate))
    parts = {}
    for name in names:
        a, b = world(before.getObject(name)), world(after.getObject(name))
        assert a.isValid() and b.isValid() and len(a.Solids) == len(b.Solids) > 0
        # Explicit tiny fuzzy tolerance avoids ill-conditioned coincident face
        # comparisons after an ordinary expression recomputation. Shapes are
        # never modified; this tolerance is far below the measured fit scale.
        fuzzy = 1e-8
        removed, added = a.cut(b, fuzzy).Volume, b.cut(a, fuzzy).Volume
        bbox = max(abs(x-y) for x, y in zip(bounds(a), bounds(b)))
        com = (center(a)-center(b)).Length
        assert all(math.isfinite(x) for x in (removed, added, bbox, com))
        assert -1e-6 <= removed <= 1e-5 and -1e-6 <= added <= 1e-5, (name, removed, added)
        assert bbox <= 1e-7 and com <= 1e-7, (name, bbox, com)
        parts[name] = {'ready': True, 'baseline_brep_sha256': old_hashes[name], 'candidate_brep_sha256': hashes[name],
                       'removed_volume_mm3': removed, 'added_volume_mm3': added,
                       'max_bound_delta_mm': bbox, 'COM_delta_mm': com, 'valid': True,
                       'boolean_fuzzy_tolerance_mm': fuzzy,
                       'baseline_solids': len(a.Solids), 'candidate_solids': len(b.Solids)}
        print('RETAINED_GEOMETRY', v, name, removed, added, bbox, com, flush=True)
    A.closeDocument(after.Name);A.closeDocument(before.Name)
    results.append({'ready': True, 'version': v, 'baseline_sha256': sha(baseline), 'candidate_sha256': sha(candidate),
                    'parts': parts, 'intentionally_changed_parts_not_certified_equal': sorted(intended)})
(OUT/'native_geometry_equivalence.json').write_text(json.dumps({'ready': True, 'models': results,
    'verifier_sha256': sha(Path(__file__)), 'scope': 'Fresh read-only exact-saved geometry comparisons; bidirectional signed Boolean volumes, valid solid counts, full bounds and volume COM. Byte-identical or strict numeric-token equality is checked separately.'}, indent=2)+'\n')
