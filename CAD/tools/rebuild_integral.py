"""Rebuild the published V7/V8 integral retention from its pinned predecessor."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil


def rebuild(version):
    assert version in (7, 8)
    root = Path(__file__).resolve().parents[1]
    out = Path(os.environ.get('REMOTE_OUTPUT_DIR', '/nonexistent'))
    launcher = Path('/home/ubuntu/.local/lib/remote-work/jobs')/out.name/'freecad_run.py'
    if not launcher.is_file():
        raise RuntimeError(f'Use remote-work cad-gui CAD/_v{version}_integral_rebuild.py')
    row = next(r for r in json.loads((root/'functional_release.json').read_text())['models'] if r['version'] == version)
    assert row['revision'] == 'integral'
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    old = root/row['previous_release_backup']
    assert sha(old) == row['previous_release_sha256']
    assert sha(root/row['generator']) == row['generator_sha256']
    assert sha(root/row['builder_entry']) == row['builder_sha256']
    shutil.copy2(old, root/f'Ball_v{version}.FCStd')
    shutil.copy2(root/row['previous_print_kit_backup']/'manifest.json', root/row['print_kit']/'manifest.json')
    runpy.run_path(str(root/row['builder_entry']), run_name='__main__')
