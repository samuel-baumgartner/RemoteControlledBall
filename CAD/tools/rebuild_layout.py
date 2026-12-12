"""Rebuild a published mass layout from its pinned predecessor in a private job."""
import hashlib
import json
import math
import os
from pathlib import Path
import runpy
import shutil


def rebuild(version):
    if version not in (7, 8):raise ValueError('Choose V7 or V8')
    out=Path(os.environ.get('REMOTE_OUTPUT_DIR','/nonexistent'))
    launcher=Path('/home/ubuntu/.local/lib/remote-work/jobs')/out.name/'freecad_run.py'
    suffix='layout'
    if not launcher.is_file():raise RuntimeError(f'Use remote-work cad-gui CAD/_v{version}_{suffix}_rebuild.py')
    root=Path(__file__).resolve().parents[1]
    release=json.loads((root/'functional_release.json').read_text())
    row=next(r for r in release['models'] if r['version']==version)
    assert row['revision']=='layout', 'The mass layout has not been published'
    baseline=root/row['previous_release_backup']
    assert hashlib.sha256(baseline.read_bytes()).hexdigest()==row['previous_release_sha256']
    assert hashlib.sha256((root/row['generator']).read_bytes()).hexdigest()==row['generator_sha256']
    if row.get('builder_sha256'):
        assert hashlib.sha256((root/row['builder_entry']).read_bytes()).hexdigest()==row['builder_sha256']
    shutil.copy2(baseline,root/f'Ball_v{version}.FCStd')
    manifest=root/row['previous_print_kit_backup']/'manifest.json'
    shutil.copy2(manifest,root/row['print_kit']/'manifest.json')
    for name,value in row.get('rebuild_environment',{}).items():
        assert name in {f'V{version}_BATTERY_X',f'V{version}_STECK_X'}, 'Unknown layout rebuild parameter'
        assert math.isfinite(float(value))
        os.environ[name]=str(value)
    runpy.run_path(str(root/row['builder_entry']),run_name='__main__')
