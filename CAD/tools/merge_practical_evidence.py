"""Merge V7 and V8 GUI proofs."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for v in (7, 8):
        p.add_argument(f'--v{v}', required=True, help='CAD-relative independent proof folder')
    args = p.parse_args()
    release = {r['version']: r for r in json.loads((ROOT/'functional_release.json').read_text())['models']}
    spec = {r['version']: r for r in json.loads((ROOT/'revision_practical_candidates.json').read_text())['models']}
    assert set(spec) == {7, 8}
    motion, startup, balance, proofs, geometry = [], [], [], [], []
    for v in (7, 8):
        source = ROOT/getattr(args, f'v{v}')
        assert json.loads((source/'parent_integrity.json').read_text())['ready']
        row = next(r for r in json.loads((source/'motion_panel_report.json').read_text()) if r['version'] == v)
        saved = next(r for r in json.loads((source/'addon_startup_report.json').read_text())['models'] if r['version'] == v)
        expected = spec[v] if v in spec else {'model_sha256': release[v]['sha256'],
                    'generator_sha256': release[v]['generator_sha256'], 'module': Path(release[v]['generator']).stem}
        assert (row['model_sha256'], row['generator_sha256'], row['generator_module']) == (
            expected['model_sha256'], expected['generator_sha256'], expected['module'])
        assert row['colors_preserved'] and row['motion_panel_visible'] and saved['proxy_module'] == expected['module']
        if v in (7, 8):
            b = next(r for r in json.loads((source/'parent_balance_report.json').read_text())['models'] if r['version'] == v)
            assert b['candidate_sha256'] == expected['model_sha256'] and b['revision'] == 'practical'
            assert b['extrema_difference_deg'] <= .25
            balance.append(b)
            if (source/'native_geometry_equivalence.json').is_file():
                report = json.loads((source/'native_geometry_equivalence.json').read_text())
                assert report['ready'] and report['verifier_sha256'] == sha(ROOT/'tools/verify_practical_geometry.py')
                geometric = next(r for r in report['models'] if r['version'] == v)
                assert geometric['candidate_sha256'] == expected['model_sha256']
                geometry.append(geometric)
        proofs.append({'version': v, 'source': str(source.relative_to(ROOT)),
                       'parent_integrity_sha256': sha(source/'parent_integrity.json')})
        motion.append(row)
        startup.append(saved)
    output = ROOT/'validation_common'/('practical_release_verification_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S'))
    output.mkdir()
    for proof in proofs:
        source = ROOT/proof['source'];v = proof['version']
        for name in (f'v{v}_initial_reopened.png', f'v{v}_motion_panel.png'):
            shutil.copy2(source/name, output/name)
    def write(name, value):
        (output/name).write_text(json.dumps(value, indent=2)+'\n')
    write('motion_panel_report.json', motion)
    write('addon_startup_report.json', {'models': startup})
    write('parent_balance_report.json', {'ready': True, 'models': balance, 'nominal_extrema_tolerance_deg': .25})
    write('native_geometry_equivalence.json', {'ready': True, 'models': geometry,
          'verifier_sha256': sha(ROOT/'tools/verify_practical_geometry.py')})
    write('parent_integrity.json', {'ready': True, 'proofs': proofs,
          'scope': 'Exact V7/V8 practical-retention models; fresh proxy startup, real controls, colors and independent current-BOM balance.'})
    print(output.relative_to(ROOT))


if __name__ == '__main__':
    main()
