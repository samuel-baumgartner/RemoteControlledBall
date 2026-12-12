"""Rebuild the published V7/V8 practical retention from its pinned predecessor."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import sys


def rebuild(version):
    assert version in (7, 8)
    root = Path(__file__).resolve().parents[1]
    out = Path(os.environ.get('REMOTE_OUTPUT_DIR', '/nonexistent')).resolve()
    workspace = os.environ.get('CAD_ISOLATED_WORKSPACE')
    if not workspace or Path(workspace).resolve() != root.parent or not out.is_dir():
        raise RuntimeError('Use the T3 linked host required by the current execution policy, '
                           'a private writable project copy, CAD_ISOLATED_WORKSPACE set to '
                           'that copy, and an existing private REMOTE_OUTPUT_DIR.')
    row = next(r for r in json.loads((root/'functional_release.json').read_text())['models'] if r['version'] == version)
    assert row['revision'] == 'practical'
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    old = root/row['previous_release_backup']
    assert sha(old) == row['previous_release_sha256']
    assert sha(root/row['generator']) == row['generator_sha256']
    assert sha(root/row['builder_entry']) == row['builder_sha256']
    post_export = row.get('post_export_entry')
    if post_export:
        assert root in (root/post_export).resolve().parents
        assert sha(root/post_export) == row['post_export_sha256']
    shutil.copy2(old, root/f'Ball_v{version}.FCStd')
    shutil.copy2(root/row['previous_print_kit_backup']/'manifest.json', root/row['print_kit']/'manifest.json')
    runpy.run_path(str(root/row['builder_entry']), run_name='__main__')
    if post_export:
        previous_argv = sys.argv
        try:
            sys.argv = [str(root/post_export)]
            runpy.run_path(str(root/post_export), run_name='__main__')
        finally:
            sys.argv = previous_argv
