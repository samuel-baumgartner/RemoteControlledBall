"""Promote the three independently checked simplified CAD/print packages.

All inputs are validated before backup/staging. No CAD recompute occurs here.
The parent supplies the merged, exact per-version independent GUI evidence.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2)+"\n")


def assembly_guide(models, gui):
    rows = {r["version"]: r for r in models}
    angles = {v: (abs(rows[v]["nominal_lean_extrema_deg"][0]) + abs(rows[v]["nominal_lean_extrema_deg"][1])) / 2
              for v in (7, 8)}
    return f'''# V7–V8 assembly and validation

The simplified screw-free models are published as `Ball_v7.FCStd` and
`Ball_v8.FCStd`. Use the matching `print_screwfree_vN`
folder/ZIP: {rows[7]['printed_stl_count']} and {rows[8]['printed_stl_count']} bed-oriented STL files respectively. Reuse the
two current V2 shell halves. Earlier native files and complete print kits are
preserved in the backup recorded in `functional_release.json`.

The separate cable-winder caps/straps have been removed. The winders again
have integral rounded coils and retaining lips, with open loading routes
for cables whose ends are already connected. The matching version guides
explain their cable entry and accessible supports. Remaining retainers use
larger grips; V7/V8 external arms have integral pinch heads instead of loose
little C keys. V8 cap catches are integral, and V8 coin-cover keys are linked
into two broad release bars. No added screws, nuts, grub screws, tapping or
shaft machining are required.

## Matching assembly guides

- [V7: fixed balance cassette, pinch heads and winding](revision_simple_v7/ASSEMBLY.md)
- [V8: larger retainers and direct stepper connection](revision_simple_v8/ASSEMBLY.md)
- [V8: upper fixed balance pod and integral cap catches](revision_simple_v8/ASSEMBLY.md)

Follow those numbered assembly orders before closing the shells. Clear all
supports before fitting hardware. Some large frames, shoulders and exposed
lips require supports; they are not described as support-free. The kits
include exact orientations and `SUPPORT_ACCESS_REVIEW.json`. Do not use old
`print_v7`, `print_v8` or `print_v8` meshes with the updated native models.

## Equal left and right lean

V7 and V8 retain full −90°…+90° weight-shift travel. Their fixed counterweights
compensate the main drive and the ring-gear shell's lateral mass offset.
Nominal whole-ball equilibrium estimates are about **±{angles[7]:.1f}° for V7** and
**±{angles[9]:.1f}° for V8**. Each model matches its own left/right maximum; these
numbers are not a powered or physical test.

V7's large sliding cassette takes **26 × 20 Rp coins**, with three retained
positions (−2, 0, +2 mm) and the nominal middle position selected. V8's upper
pod takes **38 × 10 Rp coins**, with only three retained indexes (−1, 0, +1 mm)
and a broad, exposed adjustment/release.
The existing **32 moving 10 Rp coins** remain in the two lower banks in each
model. The V8 upper pod stays fixed on the frame; it does not rotate with
the weight-shift arm or cancel that arm's lower coin torque.

Both actual saved shell COMs are included using the existing V2 slicer masses
(right ring-gear half 202.12 g, left half 165.66 g). Printed densities, hardware
COMs and wire allowances are estimates. Calibrate the physical cassette after
all hardware, wiring and shells are fitted: compare steady tilt at the two
weight-shift end positions and adjust the fixed cassette toward the weaker
side. Use the version guide's retained positions and fine-trim instructions.
Coin dimensions/masses follow the [SNB specification](https://www.snb.ch/en/the-snb/mandates-goals/cash/coins).

## Preserved interfaces

Keep the user's current V2 shells, 24 × 5 mm printed pole seats and selected
8 × 22 × 7.5 mm modeled bearings (axial faces ±86.5 and ±94 mm). All motor
shafts remain 23.5 mm. V8's cradle fits directly on the stock 5 mm D shaft.
Side reductions are 75:15 for V7, 60:12 for V8 and 105:15 for V8; the main
drive is 60:20. Weight shift is 51:15 in V7/V8 and direct 1:1 in V8. Firmware
is unchanged; configure the matching ratios before powered operation.

## Colors and working motion

Restart FreeCAD once after updating the installed BallGen add-on. The local
`Mod/BallGen` links to this repository's `CAD/generator`; another profile can
use `python3 CAD/tools/install_generators.py`. Open a model and run
`CAD/macros/v7_v8_motion.FCMacro` through **Macro → Macros**. **Apply** moves
the actual coupled parts, **Neutral** restores zero angles, and **Cancel**
restores the starting pose. The moving coin banks follow the cradle, while
the fixed counterweight stays on the frame. Saved component colors remain
visible through the transparent shells.

If an older running session reports a blocked BallGen import, the motion
macro restores missing proxies from the installed add-on before opening its
controls. Alternatively run `CAD/macros/restore_ball_proxies.FCMacro` once.
The repair restores saved JSON state without replacing geometry, recomputing
or saving the document. Do not disable FreeCAD's document import protection.
Restarting also loads the installed generators normally.

## Evidence and rebuilding

Exact native/source hashes, guides, print kits, preserved predecessors and
per-version validation packets are recorded in `functional_release.json`.
The independent fresh-startup, visible motion-panel, color, camera and
whole-ball balance evidence is `{gui}`. Each release packet identifies
complete signed collision/path results, positive captures, actual rooted
release states, mesh/layer checks and support extraction routes. Failed
prototypes remain explicitly marked as diagnostic history.

Use the shared AWS runner for expensive rebuilds; each entry restores its
preserved predecessor only inside that job's private workspace:

```sh
remote-work --project /home/cybersaemi/projects/RemoteControlledBall cad-gui CAD/_v7_simple_rebuild.py
remote-work --project /home/cybersaemi/projects/RemoteControlledBall cad-gui CAD/_v8_simple_rebuild.py
remote-work --project /home/cybersaemi/projects/RemoteControlledBall cad-gui CAD/_v8_simple_rebuild.py
remote-work --job JOB_ID results
```

`python3 CAD/tools/verify_release_package.py` checks the published native and
source hashes, exact STL set, guides and ZIP bytes without a CAD recompute.
Printed fit, clip force/fatigue, strength, final weight calibration and
powered operation still require a physical prototype.
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gui-evidence", required=True, help="CAD-relative merged evidence folder")
    args = parser.parse_args()
    gui = ROOT / args.gui_evidence
    assert json.loads((gui / "parent_integrity.json").read_text())["ready"]
    motion = {r["version"]: r for r in json.loads((gui / "motion_panel_report.json").read_text())}
    startup = {r["version"]: r for r in json.loads((gui / "addon_startup_report.json").read_text())["models"]}
    balance = {r["version"]: r for r in json.loads((gui / "parent_balance_report.json").read_text())["models"]}
    spec = json.loads((ROOT / "revision_simple_candidates.json").read_text())["models"]
    assert {r["version"] for r in spec} == {7, 8}
    previous = json.loads((ROOT / "functional_release.json").read_text())
    before = {r["version"]: r for r in previous["models"]}
    packages = []
    # Validate every native, source, typed print target, STL and guide before
    # replacing a single published file. Incomplete child checks cannot pass.
    for row in sorted(spec, key=lambda r: r["version"]):
        v = row["version"]
        folder = ROOT / ("revision_simple_v%d" % v)
        packet = json.loads((folder / "release.json").read_text())
        assert packet["ready"] and packet["candidate_sha256"] == row["model_sha256"]
        assert packet["generator_sha256"] == row["generator_sha256"]
        if "gates" in packet:
            assert packet["gates"] and all(packet["gates"].values())
        assert sha(ROOT / row["candidate"]) == row["model_sha256"]
        assert sha(ROOT / "generator" / (row["module"]+".py")) == row["generator_sha256"]
        assert (motion[v]["model_sha256"], motion[v]["generator_module"], motion[v]["generator_sha256"]) == (
            row["model_sha256"], row["module"], row["generator_sha256"])
        assert motion[v]["colors_preserved"] and motion[v]["motion_panel_visible"]
        assert startup[v]["proxy_module"] == row["module"]
        if v in (7, 8):
            assert balance[v]["candidate_sha256"] == row["model_sha256"]
            assert balance[v]["extrema_difference_deg"] <= .25
        kit = folder / packet.get("kit", "print_kit")
        assert all(p.is_file() for p in kit.iterdir()), "Print kit must be flat"
        manifest = json.loads((kit / "manifest.json").read_text())
        assert manifest["model_sha256"] == row["model_sha256"]
        assert manifest["generator_sha256"] == row["generator_sha256"]
        printed = None
        for node in ast.parse((ROOT / ("_v%d_simple.py" % v)).read_text()).body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PRINTED" for t in node.targets):
                printed = set(ast.literal_eval(node.value))
        assert printed and {p["part"] for p in manifest["parts"]} == printed - {"ShellRightJ", "ShellLeftJ"}
        assert {p.name for p in kit.glob("*.stl")} == {p["file"] for p in manifest["parts"]}
        for part in manifest["parts"]:
            assert Path(part["file"]).name == part["file"] and sha(kit / part["file"]) == part["sha256"]
        guide = folder / packet.get("assembly_guide", "ASSEMBLY.md")
        assert guide.read_bytes() == (kit / "ASSEMBLY.md").read_bytes()
        assert sha(ROOT / before[v]["file"]) == before[v]["sha256"]
        packages.append((row, folder, packet, kit, printed, guide))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    backup = ROOT / "backups" / ("before_simple_"+stamp)
    backup.mkdir()
    shutil.copy2(ROOT / "functional_release.json", backup / "functional_release.json")
    for name in ("ASSEMBLY_V7_V8.md", "revision_simple_candidates.json"):
        shutil.copy2(ROOT / name, backup / name)
    models = []
    for row, folder, packet, source_kit, printed, guide in packages:
        v = row["version"]
        native = ROOT / ("Ball_v%d.FCStd" % v)
        kit = ROOT / ("print_screwfree_v%d" % v)
        archive = ROOT / ("print_screwfree_v%d.zip" % v)
        shutil.copy2(native, backup / native.name)
        shutil.copytree(kit, backup / kit.name)
        shutil.copy2(archive, backup / archive.name)
        staged = ROOT / (".print_screwfree_v%d.simple-next" % v)
        assert not staged.exists()
        shutil.copytree(source_kit, staged)
        zip_stage = ROOT / (".print_screwfree_v%d.simple-next.zip" % v)
        with zipfile.ZipFile(zip_stage, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for p in sorted(staged.iterdir()):
                if p.is_file():
                    z.write(p, p.name)
        with zipfile.ZipFile(zip_stage) as z:
            assert z.testzip() is None
        next_native = ROOT / (".Ball_v%d.simple-next.FCStd" % v)
        shutil.copy2(ROOT / row["candidate"], next_native)
        assert sha(next_native) == row["model_sha256"]
        # Original files have already been preserved; each new native/archive
        # is promoted by atomic rename. The manifest is written last.
        next_native.replace(native)
        shutil.rmtree(kit)
        staged.replace(kit)
        zip_stage.replace(archive)
        result = {"version": v, "file": native.name, "print_kit": kit.name,
                  "print_archive": archive.name,
                  "original_backup": before[v].get("original_backup"),
                  "original_sha256": before[v].get("original_sha256"),
                  "previous_screwfree_evidence": before[v]}
        result.update(status="promoted_screwfree", revision="simple", sha256=row["model_sha256"],
            generator="generator/"+row["module"]+".py", generator_sha256=row["generator_sha256"],
            builder_entry="_v%d_simple.py" % v, rebuild_entry="_v%d_simple_rebuild.py" % v,
            previous_release_sha256=before[v]["sha256"],
            previous_release_backup=str((backup / native.name).relative_to(ROOT)),
            previous_print_kit_backup=str((backup / kit.name).relative_to(ROOT)),
            independent_gui_evidence=args.gui_evidence, restored_python_proxies=startup[v]["restored_proxies"],
            mechanical_evidence=str((folder / "release.json").relative_to(ROOT)),
            mesh_and_layer_evidence=str((folder / "release.json").relative_to(ROOT)),
            support_access_review=str((folder / packet.get("support_access_review", "SUPPORT_ACCESS_REVIEW.json")).relative_to(ROOT)),
            assembly_guide=str(guide.relative_to(ROOT)), printed_parts=len(printed),
            printed_stl_count=len(printed)-2, print_archive_sha256=sha(archive))
        result["validated_swing_range_deg"] = packet.get("validated_swing_range_deg", [-90, 90])
        result["weight_shift_drive"] = "51:15 geared swing"
        if v in (7, 8):
            result["whole_ball_balance_evidence"] = args.gui_evidence+"/parent_balance_report.json"
            result["nominal_lean_extrema_deg"] = [balance[v]["negative_max"]["lean_deg"], balance[v]["positive_max"]["lean_deg"]]
        if v == 8:
            import xml.etree.ElementTree as ET
            with zipfile.ZipFile(native) as z:
                params = ET.fromstring(z.read("Document.xml")).find("./ObjectData/Object[@name='Params']")
            value = params.find("./Properties/Property[@name='balance_x']/Float").get("value")
            result["rebuild_environment"] = {"V8_BALANCE_X": value}
        models.append(result)
    previous.update(status="released_simple_screwfree_all_three", models=models,
                    recorded_at_utc=datetime.now(timezone.utc).isoformat(),
                    final_integrated_gui_evidence=args.gui_evidence,
                    pinned_candidate_verifier="tools/verify_simple_candidates.py",
                    proxy_repair_evidence="validation_common/proxy_repair_20261101T221454/proxy_repair_report.json",
                    before_simple_backup=str(backup.relative_to(ROOT)))
    write(ROOT / ".functional_release.simple-next.json", previous)
    (ROOT / ".functional_release.simple-next.json").replace(ROOT / "functional_release.json")
    next_guide = ROOT / ".ASSEMBLY_V7_V8.simple-next.md"
    next_guide.write_text(assembly_guide(models, args.gui_evidence))
    next_guide.replace(ROOT / "ASSEMBLY_V7_V8.md")
    print("Published all three simplified models and kits. Backup:", backup)


if __name__ == "__main__":
    main()
