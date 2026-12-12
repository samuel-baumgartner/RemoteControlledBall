"""Publish only verified V7/V8 integral-retention packages; preserve V8 exactly."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
from verify_integral_native_contract import contract, verify

ROOT = Path(__file__).resolve().parents[1]
CHECKER = 'd6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def overview(rows, evidence):
    by = {r['version']: r for r in rows}
    return f'''# V7–V8 assembly and validation

V7 and V8 now use the user's physically tested main-pinion press fit, with no
separate main-pinion thrust key. Their XT60 connector retention is integral
with the larger holder instead of a separate lower gate. V8's WS motor is
retained by exposed latches on the cradle, replacing its separate motor keeper.

Use the matching full kit and numbered assembly/service guide:

- [V7 guide](revision_integral_v7/ASSEMBLY.md): {by[7]['printed_stl_count']} supplied STLs.
- [V8 guide](revision_integral_v8/ASSEMBLY.md): {by[8]['printed_stl_count']} supplied STLs.

The canonical files are `Ball_v7.FCStd` and `Ball_v8.FCStd`;
matching complete kits are `print_screwfree_vN/` and `print_screwfree_vN.zip`.
Reuse the two existing V2 shell halves and selected 8 × 22 × 7.5 mm bearings.
All motor shafts remain 23.5 mm. The tested main pinion and stock shaft geometry
are preserved. No screws, nuts, grub screws, adhesive or machined shafts are
required. Follow the version guide before closing the shell; supports must be
cleared while the motor bays, board faces and connector holders are accessible.

V7/V8 balance uses the existing motor, battery and electronics mass. No fixed
balance coins or cassette are added. Their 32 moving 10 Rp coins and full
−90°…+90° weight-shift range remain. Updated independent whole-ball estimates
include the removed/combined part masses and both saved V2 shell centers. Each
model's nominal left/right maximum lean differs by no more than 0.25°; real
printed masses and wiring require physical calibration. Actual battery lead
length remains unmeasured: use the explicit route and length assumptions in
the matching guide before printing. CAD geometry checks do not measure snap
force, fatigue, strength, motor torque or powered operation.

Restart FreeCAD once for the updated installed BallGen modules, then reopen
the matching native file. The local `Mod/BallGen` links to `CAD/generator`.
Other profiles can run `python3 CAD/tools/install_generators.py`. The macro
`CAD/macros/v7_v8_motion.FCMacro` provides actual coupled Apply/Neutral/Cancel
motion and preserves saved part colors. No import-security setting needs to
be disabled.

Exact native/source/kit/evidence hashes and backups are recorded in
`functional_release.json`. Independent GUI and nominal balance proof:
`{evidence}`. Verify the installed kits with
`python3 CAD/tools/verify_release_package.py`. Rebuild only in an isolated
shared runner job, using `cad-gui CAD/_v7_integral_rebuild.py` or
`cad-gui CAD/_v8_integral_rebuild.py`; fetch that exact printed job ID.
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gui-evidence', required=True)
    a = parser.parse_args()
    gui = ROOT/a.gui_evidence
    assert json.loads((gui/'parent_integrity.json').read_text())['ready']
    motion = {r['version']: r for r in json.loads((gui/'motion_panel_report.json').read_text())}
    startup = {r['version']: r for r in json.loads((gui/'addon_startup_report.json').read_text())['models']}
    balance = {r['version']: r for r in json.loads((gui/'parent_balance_report.json').read_text())['models']}
    geo = json.loads((gui/'native_geometry_equivalence.json').read_text())
    assert geo['ready'] and geo['verifier_sha256'] == sha(ROOT/'tools/verify_integral_geometry.py')
    geometry = {r['version']: r for r in geo['models']}
    assert set(motion) == set(startup) == {7, 8} and set(balance) == {7, 8}
    previous = json.loads((ROOT/'functional_release.json').read_text())
    before = {r['version']: r for r in previous['models']}
    spec = json.loads((ROOT/'revision_integral_candidates.json').read_text())['models']
    assert {r['version'] for r in spec} == {7, 8} and len(spec) == 2
    assert sha(ROOT/'tools/parallel_collision.py') == CHECKER
    for v, row in before.items():
        assert sha(ROOT/row['file']) == row['sha256']
        assert sha(ROOT/row['generator']) == row['generator_sha256']
    packages, native_proofs = [], []
    for row in sorted(spec, key=lambda r: r['version']):
        v = row['version'];folder = ROOT/f'revision_integral_v{v}'
        packet = json.loads((folder/'release.json').read_text())
        assert packet['ready'] and packet['gates'] and all(x is True for x in packet['gates'].values())
        assert packet['candidate_sha256'] == row['model_sha256'] == sha(ROOT/row['candidate'])
        assert row['module'] == f'ballgen{v}_integral'
        assert packet['generator_sha256'] == row['generator_sha256'] == sha(ROOT/'generator'/(row['module']+'.py'))
        assert packet['builder_sha256'] == sha(ROOT/f'_v{v}_integral.py')
        assert packet['evidence']
        for name, digest in packet['evidence'].items():
            assert sha(folder/name) == digest, 'Stale evidence: '+name
        parts = contract(ROOT/f'_v{v}_integral.py')
        kit = folder/packet['kit'];guide = folder/packet['assembly_guide']
        assert all(f.is_file() for f in kit.iterdir())
        manifest = json.loads((kit/'manifest.json').read_text())
        assert (manifest['model_sha256'], manifest['generator_sha256']) == (row['model_sha256'], row['generator_sha256'])
        assert {p['part'] for p in manifest['parts']} == parts['PRINTED']-{'ShellRightJ', 'ShellLeftJ'}
        assert {f.name for f in kit.glob('*.stl')} == {p['file'] for p in manifest['parts']}
        for part in manifest['parts']:
            assert Path(part['file']).name == part['file'] and sha(kit/part['file']) == part['sha256']
        assert guide.read_bytes() == (kit/'ASSEMBLY.md').read_bytes()
        archive = folder/packet['archive']
        assert sha(archive) == packet['archive_sha256']
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None and set(z.namelist()) == {f.name for f in kit.iterdir()}
            assert all(z.read(f.name) == f.read_bytes() for f in kit.iterdir())
        g, s, b = motion[v], startup[v], balance[v]
        assert (g['model_sha256'], g['generator_module'], g['generator_sha256']) == (row['model_sha256'], row['module'], row['generator_sha256'])
        assert g['colors_preserved'] and g['motion_panel_visible'] and s['proxy_module'] == row['module']
        assert b['candidate_sha256'] == row['model_sha256'] and b['revision'] == 'integral' and b['extrema_difference_deg'] <= .25
        native_proofs.append(verify(v, ROOT/row['candidate'], geometry.get(v)))
        packages.append((row, folder, packet, parts, kit, guide))
    stages = []
    for row, folder, packet, parts, kit, guide in packages:
        v = row['version'];native = ROOT/f'.Ball_v{v}.integral-next.FCStd'
        staged = ROOT/f'.print_screwfree_v{v}.integral-next';archive = ROOT/f'.print_screwfree_v{v}.integral-next.zip'
        assert not any(p.exists() for p in (native, staged, archive))
        shutil.copy2(ROOT/row['candidate'], native);shutil.copytree(kit, staged)
        shutil.copy2(folder/packet['archive'], archive)
        stages.append((native, staged, archive))
    backup = ROOT/'backups'/('before_integral_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S'))
    backup.mkdir()
    for name in ('functional_release.json', 'ASSEMBLY_V7_V8.md', 'revision_integral_candidates.json'):
        shutil.copy2(ROOT/name, backup/name)
    write(gui/'native_interface_preservation.json', {'ready': True, 'models': native_proofs})
    for (row, folder, packet, parts, kit, guide), (native, staged, archive) in zip(packages, stages):
        v = row['version'];old = before[v]
        for name in (old['file'], old['print_archive']):
            shutil.copy2(ROOT/name, backup/Path(name).name)
        shutil.copytree(ROOT/old['print_kit'], backup/Path(old['print_kit']).name)
        native.replace(ROOT/old['file']);shutil.rmtree(ROOT/old['print_kit']);staged.replace(ROOT/old['print_kit']);archive.replace(ROOT/old['print_archive'])
        b = balance[v];result = dict(old)
        result.update(revision='integral', sha256=row['model_sha256'],
            generator='generator/'+row['module']+'.py', generator_sha256=row['generator_sha256'],
            builder_entry=f'_v{v}_integral.py', builder_sha256=packet['builder_sha256'], rebuild_entry=f'_v{v}_integral_rebuild.py',
            previous_release_sha256=old['sha256'], previous_release_backup=str((backup/Path(old['file']).name).relative_to(ROOT)),
            previous_print_kit_backup=str((backup/Path(old['print_kit']).name).relative_to(ROOT)),
            independent_gui_evidence=a.gui_evidence, restored_python_proxies=startup[v]['restored_proxies'],
            mechanical_evidence=str((folder/'release.json').relative_to(ROOT)), mesh_and_layer_evidence=str((folder/'release.json').relative_to(ROOT)),
            support_access_review=str((folder/packet['support_access_review']).relative_to(ROOT)), assembly_guide=str(guide.relative_to(ROOT)),
            printed_parts=len(parts['PRINTED']), printed_stl_count=len(parts['PRINTED'])-2,
            print_archive_sha256=sha(ROOT/old['print_archive']), fixed_ballast_coins=0,
            whole_ball_balance_evidence=a.gui_evidence+'/parent_balance_report.json',
            nominal_lean_extrema_deg=[b['negative_max']['lean_deg'], b['positive_max']['lean_deg']],
            main_pinion_axial_retention='Unchanged press fit physically tested by user; no separate thrust key',
            previous_screwfree_evidence=old)
        result.pop('rebuild_environment', None)
        before[v] = result
    previous.update(status='released_integral_retention_v7_v8', models=[before[v] for v in (7, 8)],
        recorded_at_utc=datetime.now(timezone.utc).isoformat(), final_integrated_gui_evidence=a.gui_evidence,
        pinned_candidate_verifier='tools/verify_integral_candidates.py', before_integral_backup=str(backup.relative_to(ROOT)),
        native_interface_preservation_evidence=a.gui_evidence+'/native_interface_preservation.json')
    write(ROOT/'.functional_release.integral-next.json', previous)
    (ROOT/'.functional_release.integral-next.json').replace(ROOT/'functional_release.json')
    (ROOT/'ASSEMBLY_V7_V8.md').write_text(overview(previous['models'], a.gui_evidence))
    print('Published V7/V8 integral retention. Backup:', backup)


if __name__ == '__main__':
    main()
