"""Fresh installed startup, real motion panel and balance for V7/V8 candidates."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ['REMOTE_OUTPUT_DIR'])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
requested = {int(v) for v in os.environ.get('CAD_VERIFY_VERSIONS', '7,8').split(',')}
assert requested and requested <= {7, 8}
rows = [r for r in json.loads((ROOT/'revision_practical_candidates.json').read_text())['models']
        if r['version'] in requested]
assert {r['version'] for r in rows} == requested and len(rows) == len(requested)
for row in rows:
    v = row['version']
    assert row['module'] == f'ballgen{v}_practical'
    assert sha(ROOT/row['candidate']) == row['model_sha256']
    assert sha(ROOT/'generator'/(row['module']+'.py')) == row['generator_sha256']
    previous = next(r for r in json.loads((ROOT/'functional_release.json').read_text())['models'] if r['version'] == v)
    assert sha(ROOT/f'Ball_v{v}.FCStd') == previous['sha256']
    shutil.copy2(ROOT/f'Ball_v{v}.FCStd', OUT/f'baseline_v{v}.FCStd')
    shutil.copy2(ROOT/row['candidate'], ROOT/f'Ball_v{v}.FCStd')
os.environ.pop('CAD_EXPECT_GENERATOR_MODULE', None)
os.environ.update(CAD_VERIFY_VERSIONS=','.join(map(str, sorted(requested))), CAD_REQUIRE_SCREWFREE_PROXY='1')
runpy.run_path(str(ROOT/'tools/verify_final_assemblies.py'), run_name='__main__')
for name in ('freecad-python.log', 'run_script.FCMacro'):
    shutil.copy2(OUT/name, OUT/('gui-'+name))
launcher = Path('/home/ubuntu/.local/lib/remote-work/jobs')/OUT.name/'freecad_run.py'
assert launcher.is_file(), 'Use the shared runner private job'
subprocess.run([sys.executable, str(launcher), '--console', str(ROOT/'tools/verify_practical_geometry.py')], check=True)
shutil.copy2(OUT/'freecad-python.log', OUT/'geometry-freecad-python.log')
assert json.loads((OUT/'native_geometry_equivalence.json').read_text())['ready']
subprocess.run([sys.executable, str(launcher), '--console', str(ROOT/'tools/verify_simple_balance.py')], check=True)
shutil.copy2(OUT/'freecad-python.log', OUT/'balance-freecad-python.log')
assert json.loads((OUT/'parent_balance_report.json').read_text())['ready']
motion = json.loads((OUT/'motion_panel_report.json').read_text())
startup = json.loads((OUT/'addon_startup_report.json').read_text())
for row in rows:
    gui = next(r for r in motion if r['version'] == row['version'])
    saved = next(r for r in startup['models'] if r['version'] == row['version'])
    assert (gui['model_sha256'], gui['generator_module'], gui['generator_sha256']) == (
        row['model_sha256'], row['module'], row['generator_sha256'])
    assert gui['colors_preserved'] and gui['motion_panel_visible'] and saved['proxy_module'] == row['module']
(OUT/'parent_integrity.json').write_text(json.dumps({
    'ready': True, 'expected': rows, 'startup': startup['models'],
    'scope': 'Exact V7/V8 practical-retention candidates; normal proxy restoration, coupled Apply/Cancel, saved colors/camera and independent current-BOM lean.'
}, indent=2)+'\n')
