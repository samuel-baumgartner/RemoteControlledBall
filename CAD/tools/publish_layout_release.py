"""Publish checked V7/V8 mass layouts and stronger V8 attachments.

No geometry is computed here. Every candidate, source, typed part list, kit,
evidence hash and independent GUI/BOM result is checked before staging.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import zipfile
from verify_layout_native_contract import verify as verify_native_contract

ROOT = Path(__file__).resolve().parents[1]
CHECKER = 'd6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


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


def revision(version):
    return "layout"


def overview(rows, evidence):
    by_version = {r['version']: r for r in rows}
    lean = {v: sum(abs(a) for a in by_version[v]['nominal_lean_extrema_deg'])/2 for v in (7, 8)}
    return f'''# V7–V8 assembly and validation

V7 and V8 use their existing motor, battery and electronics mass for lateral
balance. Their main motors are centered on X=0, with longer keyed printed
main-gear hubs reaching the unchanged V2 shell ring. The stock motor shafts
remain 23.5 mm. No fixed balance coins, cassette or upper pod are required.
The existing 32 moving 10 Rp coins remain in the lower banks of each model.

Use the matching complete kit and assembly order:

- [V7 guide](revision_layout_v7/ASSEMBLY.md): {by_version[7]['printed_stl_count']} bed-oriented STLs.
- [V8 guide](revision_layout_v8/ASSEMBLY.md): {by_version[8]['printed_stl_count']} bed-oriented STLs.

The canonical models are `Ball_v7.FCStd` and `Ball_v8.FCStd`;
complete kits are `print_screwfree_vN/` and `print_screwfree_vN.zip`.
Reuse the user's current two V2 shell halves and selected 8 × 22 × 7.5 mm
bearings. Follow the version guide's support removal and hardware installation
order before closing the shell. Open integral cable winders, larger releases,
visible part colors and screw-free connections are retained.

Both V7 and V8 retain −90°…+90° swing travel. The independent whole-ball mass
model predicts approximately ±{lean[7]:.1f}° lean for V7 and ±{lean[8]:.1f}° for V8,
with each model's left/right maxima within 0.25°. These are nominal estimates:
actual printed masses, wiring and clip fit require a physical prototype check.
Both saved shell centers of mass and existing sliced shell masses are included.

Restart FreeCAD once after the installed BallGen source update. The local
`Mod/BallGen` links to `CAD/generator`; other profiles can use
`python3 CAD/tools/install_generators.py`. Run
`CAD/macros/v7_v8_motion.FCMacro` for the actual coupled Apply/Neutral/Cancel
controls. The macro can also restore missing installed proxies in an older
running session, without disabling FreeCAD's import protection.

Exact source/native/kit/evidence hashes and preserved predecessors are in
`functional_release.json`. Independent fresh startup, visible motion panel,
colors, camera and whole-ball balance evidence: `{evidence}`.
Rebuild V7/V8 through the shared runner using `CAD/_v7_layout_rebuild.py` or
`CAD/_v8_layout_rebuild.py` with `cad-gui`; fetch the printed job ID with
`remote-work --job JOB_ID results`. V8 uses `CAD/_v8_stable_rebuild.py` for its reinforced attachment revision.
`python3 CAD/tools/verify_release_package.py` verifies the installed packages.
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gui-evidence', required=True)
    args = parser.parse_args()
    gui = ROOT / args.gui_evidence
    assert json.loads((gui/'parent_integrity.json').read_text())['ready']
    motion = {r['version']:r for r in json.loads((gui/'motion_panel_report.json').read_text())}
    startup = {r['version']:r for r in json.loads((gui/'addon_startup_report.json').read_text())['models']}
    balance = {r['version']:r for r in json.loads((gui/'parent_balance_report.json').read_text())['models']}
    spec = json.loads((ROOT/'revision_layout_candidates.json').read_text())['models']
    assert {r['version'] for r in spec} == {7, 8} and len(spec)==2
    previous = json.loads((ROOT/'functional_release.json').read_text())
    before = {r['version']:r for r in previous['models']}
    assert sha(ROOT/'tools/parallel_collision.py') == CHECKER
    assert set(motion)==set(startup)=={7, 8}
    for v,row in before.items():
        assert sha(ROOT/row['file'])==row['sha256']
        assert sha(ROOT/row['generator'])==row['generator_sha256']
    packages=[]
    native_contracts=[]
    for row in sorted(spec,key=lambda r:r['version']):
        v=row['version']; folder=ROOT/f'revision_{revision(v)}_v{v}'
        packet=json.loads((folder/'release.json').read_text())
        assert packet['ready'] and packet['gates'] and all(x is True for x in packet['gates'].values())
        assert packet['candidate_sha256']==row['model_sha256']==sha(ROOT/row['candidate'])
        assert row['module']==f'ballgen{v}_{revision(v)}'
        assert packet['generator_sha256']==row['generator_sha256']==sha(ROOT/'generator'/(row['module']+'.py'))
        if packet.get('builder_sha256'):
            assert packet['builder_sha256']==sha(ROOT/f'_v{v}_{revision(v)}.py')
        for name,value in packet.get('rebuild_environment',{}).items():
            assert name in {f'V{v}_BATTERY_X',f'V{v}_STECK_X'} and math.isfinite(float(value))
        evidence=packet['evidence'];assert evidence
        for name,digest in evidence.items():
            assert sha(folder/name)==digest, 'Stale evidence: '+name
        parts=contract(ROOT/f'_v{v}_{revision(v)}.py')
        assert not (parts['PRINTED']|parts['HARDWARE']) & {'GBallast','GTrimCoins','GTrimCassette','GTrimCover','GBalancePod','GBalanceCover'}
        kit=folder/packet['kit']; assert all(p.is_file() for p in kit.iterdir())
        manifest=json.loads((kit/'manifest.json').read_text())
        assert (manifest['model_sha256'],manifest['generator_sha256'])==(row['model_sha256'],row['generator_sha256'])
        assert {p['part'] for p in manifest['parts']}==parts['PRINTED']-{'ShellRightJ','ShellLeftJ'}
        assert len(manifest['parts'])==len(parts['PRINTED'])-2
        assert {p.name for p in kit.glob('*.stl')}=={p['file'] for p in manifest['parts']}
        for part in manifest['parts']:
            assert Path(part['file']).name==part['file'] and sha(kit/part['file'])==part['sha256']
        guide=folder/packet['assembly_guide']; assert guide.read_bytes()==(kit/'ASSEMBLY.md').read_bytes()
        g=motion[v];s=startup[v]
        assert (g['model_sha256'],g['generator_module'],g['generator_sha256'])==(row['model_sha256'],row['module'],row['generator_sha256'])
        assert g['colors_preserved'] and g['motion_panel_visible'] and s['proxy_module']==row['module']
        if v in (7, 8):
            b=balance[v]
            assert b['candidate_sha256']==row['model_sha256'] and b['extrema_difference_deg']<=.25
            assert b['revision']=='layout'
        native_contracts.append(verify_native_contract(v,ROOT/row['candidate']))
        packages.append((row,folder,packet,kit,parts,guide))
    # Stage complete packages before touching any published artifact.
    stages=[]
    for row,folder,packet,kit,parts,guide in packages:
        v=row['version']; staged=ROOT/f'.print_screwfree_v{v}.layout-next'; assert not staged.exists()
        shutil.copytree(kit,staged)
        archive=ROOT/f'.print_screwfree_v{v}.layout-next.zip'
        assert not archive.exists()
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in sorted(staged.iterdir()):z.write(p,p.name)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            assert all(z.read(p.name)==p.read_bytes() for p in staged.iterdir())
        native=ROOT/f'.Ball_v{v}.layout-next.FCStd';assert not native.exists()
        shutil.copy2(ROOT/row['candidate'],native)
        stages.append((native,staged,archive))
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
    backup=ROOT/'backups'/('before_layout_'+stamp);backup.mkdir()
    for name in ('functional_release.json','ASSEMBLY_V7_V8.md','revision_layout_candidates.json'):
        shutil.copy2(ROOT/name,backup/name)
    write(gui/'native_interface_preservation.json',{'ready':True,'models':native_contracts})
    models=[]
    for (row,folder,packet,kit,parts,guide),(native_stage,kit_stage,archive_stage) in zip(packages,stages):
        v=row['version'];native=ROOT/f'Ball_v{v}.FCStd';target=ROOT/f'print_screwfree_v{v}';archive=ROOT/f'print_screwfree_v{v}.zip'
        shutil.copy2(native,backup/native.name);shutil.copytree(target,backup/target.name);shutil.copy2(archive,backup/archive.name)
        native_stage.replace(native);shutil.rmtree(target);kit_stage.replace(target);archive_stage.replace(archive)
        result=dict(before[v])
        result.update(revision=revision(v),status='promoted_screwfree',sha256=row['model_sha256'],generator='generator/'+row['module']+'.py',generator_sha256=row['generator_sha256'],builder_entry=f'_v{v}_{revision(v)}.py',rebuild_entry=f'_v{v}_{revision(v)}_rebuild.py',previous_release_sha256=before[v]['sha256'],previous_release_backup=str((backup/native.name).relative_to(ROOT)),previous_print_kit_backup=str((backup/target.name).relative_to(ROOT)),independent_gui_evidence=args.gui_evidence,restored_python_proxies=startup[v]['restored_proxies'],mechanical_evidence=str((folder/'release.json').relative_to(ROOT)),mesh_and_layer_evidence=str((folder/'release.json').relative_to(ROOT)),support_access_review=str((folder/packet['support_access_review']).relative_to(ROOT)),assembly_guide=str(guide.relative_to(ROOT)),printed_parts=len(parts['PRINTED']),printed_stl_count=len(parts['PRINTED'])-2,print_archive_sha256=sha(archive),fixed_ballast_coins=0,validated_swing_range_deg=[-90,90])
        if v in (7, 8):
            result.update(whole_ball_balance_evidence=args.gui_evidence+'/parent_balance_report.json',nominal_lean_extrema_deg=[balance[v]['negative_max']['lean_deg'],balance[v]['positive_max']['lean_deg']])
        result.pop('rebuild_environment',None)
        result['builder_sha256']=sha(ROOT/f'_v{v}_{revision(v)}.py')
        if packet.get('rebuild_environment'):result['rebuild_environment']=packet['rebuild_environment']
        result['previous_screwfree_evidence']=before[v]
        models.append(result)
    previous.update(status='released_existing_mass_layouts',models=sorted(models,key=lambda r:r['version']),recorded_at_utc=datetime.now(timezone.utc).isoformat(),final_integrated_gui_evidence=args.gui_evidence,pinned_candidate_verifier='tools/verify_layout_candidates.py',before_layout_backup=str(backup.relative_to(ROOT)),native_interface_preservation_evidence=args.gui_evidence+'/native_interface_preservation.json')
    write(ROOT/'.functional_release.layout-next.json',previous)
    (ROOT/'.functional_release.layout-next.json').replace(ROOT/'functional_release.json')
    (ROOT/'ASSEMBLY_V7_V8.md').write_text(overview(previous['models'],args.gui_evidence))
    print('Published V7/V8 existing-mass layouts and stronger V8 attachments. Backup:',backup)


if __name__=='__main__':main()
