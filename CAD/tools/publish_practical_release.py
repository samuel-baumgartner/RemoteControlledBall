"""Publish only verified V7/V8 practical-retention packages; preserve V8 exactly."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
from verify_practical_native_contract import contract, verify

ROOT = Path(__file__).resolve().parents[1]
CHECKER = 'd6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def overview(rows, evidence):
    by = {r['version']: r for r in rows}
    return f'''# V7–V8 assembly and validation

V7 and V8 use the user's tested stepper-shaft press fits to retain their main,
side and WS pinions. Their integral thrust forks and separate pinion keys are
removed. The tested bores, teeth and stock shafts are preserved. The main
pinion seats with a 3 mm gap between the motor's flat front face and hub rear.
See [design notes](DESIGN_NOTES.md) for the press-fit decision.

The fixed sun gear runs on a printed D journal rather than a stepper shaft.
Its snap retainer is now built into that gear; no loose finger-loop sun key
is printed. Cap catches have broad roots and thicker, longer simple leaves.
The cable spools again have smooth continuous oval flanges and the original
broad flared profile, with open winding access for preconnected cables.
XT60 retention remains integral to its holder; V8's WS motor retains its
integral lower saddle and top-access latch tongues. Release that motor on
the bench with the whole module off the journal.

Use the matching full kit and numbered assembly/service guide:

- [V7 guide](revision_practical_v7/ASSEMBLY.md): {by[7]['printed_stl_count']} supplied STLs.
- [V8 guide](revision_practical_v8/ASSEMBLY.md): {by[8]['printed_stl_count']} supplied STLs.

The canonical files are `Ball_v7.FCStd` and `Ball_v8.FCStd`;
matching complete kits are `print_screwfree_vN/` and `print_screwfree_vN.zip`.
Reuse the two existing V2 shell halves and selected 8 × 22 × 7.5 mm bearings.
All motor shafts remain 23.5 mm. The tested pinion and stock shaft geometry
are preserved. No screws, nuts, grub screws, adhesive or machined shafts are
required. Follow the version guide before closing the shell; supports must be
cleared while the motor bays, board faces and connector holders are accessible.

V7/V8 balance uses the existing motor, battery and electronics mass. No fixed
balance coins or cassette are added. Their 32 moving 10 Rp coins and full
−90°…+90° weight-shift range remain. Updated independent whole-ball estimates
include the removed/combined part masses and both saved V2 shell centers. Each
model's nominal left/right maximum lean differs by no more than 0.25°; real
printed masses and wiring require physical calibration. The user confirmed
enough battery lead length for the checked routes. CAD geometry checks do not measure snap
force, fatigue, strength, motor torque or powered operation.

For a session started before the add-on update, run
`CAD/macros/restore_ball_proxies.FCMacro` once, or fully quit and restart
FreeCAD before reopening the native file. The repair refreshes the trusted
installed modules and cached helper without changing geometry or colors.
The motion macro also performs that refresh. The local `Mod/BallGen` links to `CAD/generator`.
Other profiles can run `python3 CAD/tools/install_generators.py`. The macro
`CAD/macros/v7_v8_motion.FCMacro` provides actual coupled Apply/Neutral/Cancel
motion and preserves saved part colors. No import-security setting needs to
be disabled.

Exact native/source/kit/evidence hashes and backups are recorded in
`functional_release.json`. Independent GUI and nominal balance proof:
`{evidence}`. Verify the installed kits with
`python3 CAD/tools/verify_release_package.py`. Before rebuilding, read the current
`~/.agents/remote-work/POLICY.md` and use its T3 linked host. Transfer the exact
inputs into a private writable project copy. Set `CAD_ISOLATED_WORKSPACE` to that
copy and `REMOTE_OUTPUT_DIR` to its private output folder, then run
`CAD/_v7_practical_rebuild.py` or `CAD/_v8_practical_rebuild.py` under FreeCAD
on an isolated display. Retrieve only that run's outputs. New AWS workloads
are prohibited by the current policy.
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
    assert geo['ready'] and geo['verifier_sha256'] == sha(ROOT/'tools/verify_practical_geometry.py')
    geometry = {r['version']: r for r in geo['models']}
    assert set(motion) == set(startup) == {7, 8} and set(balance) == {7, 8}
    previous = json.loads((ROOT/'functional_release.json').read_text())
    before = {r['version']: r for r in previous['models']}
    spec = json.loads((ROOT/'revision_practical_candidates.json').read_text())['models']
    assert {r['version'] for r in spec} == {7, 8} and len(spec) == 2
    assert sha(ROOT/'tools/parallel_collision.py') == CHECKER
    for v, row in before.items():
        assert sha(ROOT/row['file']) == row['sha256']
        assert sha(ROOT/row['generator']) == row['generator_sha256']
    packages, native_proofs = [], []
    for row in sorted(spec, key=lambda r: r['version']):
        v = row['version'];folder = ROOT/f'revision_practical_v{v}'
        packet = json.loads((folder/'release.json').read_text())
        assert packet['ready'] and packet['gates'] and all(x is True for x in packet['gates'].values())
        assert packet['candidate_sha256'] == row['model_sha256'] == sha(ROOT/row['candidate'])
        assert row['module'] == f'ballgen{v}_practical'
        assert packet['generator_sha256'] == row['generator_sha256'] == sha(ROOT/'generator'/(row['module']+'.py'))
        assert packet['builder_sha256'] == sha(ROOT/f'_v{v}_practical.py')
        if packet.get('post_export_entry'):
            helper = (ROOT/packet['post_export_entry']).resolve()
            assert ROOT in helper.parents and helper.is_file()
            assert sha(helper) == packet['post_export_sha256']
        assert packet['evidence']
        for name, digest in packet['evidence'].items():
            assert sha(folder/name) == digest, 'Stale evidence: '+name
        parts = contract(ROOT/f'_v{v}_practical.py')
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
        assert b['candidate_sha256'] == row['model_sha256'] and b['revision'] == 'practical' and b['extrema_difference_deg'] <= .25
        native_proofs.append(verify(v, ROOT/row['candidate'], geometry.get(v)))
        packages.append((row, folder, packet, parts, kit, guide))
    stages = []
    for row, folder, packet, parts, kit, guide in packages:
        v = row['version'];native = ROOT/f'.Ball_v{v}.practical-next.FCStd'
        staged = ROOT/f'.print_screwfree_v{v}.practical-next';archive = ROOT/f'.print_screwfree_v{v}.practical-next.zip'
        assert not any(p.exists() for p in (native, staged, archive))
        shutil.copy2(ROOT/row['candidate'], native);shutil.copytree(kit, staged)
        shutil.copy2(folder/packet['archive'], archive)
        stages.append((native, staged, archive))
    backup = ROOT/'backups'/('before_practical_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S'))
    backup.mkdir()
    for name in ('functional_release.json', 'ASSEMBLY_V7_V8.md', 'revision_practical_candidates.json'):
        shutil.copy2(ROOT/name, backup/name)
    write(gui/'native_interface_preservation.json', {'ready': True, 'models': native_proofs})
    for (row, folder, packet, parts, kit, guide), (native, staged, archive) in zip(packages, stages):
        v = row['version'];old = before[v]
        for name in (old['file'], old['print_archive']):
            shutil.copy2(ROOT/name, backup/Path(name).name)
        shutil.copytree(ROOT/old['print_kit'], backup/Path(old['print_kit']).name)
        native.replace(ROOT/old['file']);shutil.rmtree(ROOT/old['print_kit']);staged.replace(ROOT/old['print_kit']);archive.replace(ROOT/old['print_archive'])
        b = balance[v];result = dict(old)
        result.update(revision='practical', sha256=row['model_sha256'],
            generator='generator/'+row['module']+'.py', generator_sha256=row['generator_sha256'],
            builder_entry=f'_v{v}_practical.py', builder_sha256=packet['builder_sha256'], rebuild_entry=f'_v{v}_practical_rebuild.py',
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
            stepper_pinion_axial_retention='Main, side and WS pinions use unchanged user-tested stepper press fits; no thrust forks or separate axial keys',
            previous_screwfree_evidence=old)
        result.pop('rebuild_environment', None)
        if packet.get('post_export_entry'):
            result.update(post_export_entry=packet['post_export_entry'],
                          post_export_sha256=packet['post_export_sha256'])
        before[v] = result
    previous.update(status='released_practical_retention_v7_v8', models=[before[v] for v in (7, 8)],
        recorded_at_utc=datetime.now(timezone.utc).isoformat(), final_integrated_gui_evidence=a.gui_evidence,
        pinned_candidate_verifier='tools/verify_practical_candidates.py', before_practical_backup=str(backup.relative_to(ROOT)),
        native_interface_preservation_evidence=a.gui_evidence+'/native_interface_preservation.json')
    write(ROOT/'.functional_release.practical-next.json', previous)
    (ROOT/'.functional_release.practical-next.json').replace(ROOT/'functional_release.json')
    (ROOT/'ASSEMBLY_V7_V8.md').write_text(overview(previous['models'], a.gui_evidence))
    print('Published V7/V8 practical retention. Backup:', backup)


if __name__ == '__main__':
    main()
