"""Refresh the numbered V8 print kit without running CAD or asserting readiness."""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

CAD = Path(__file__).resolve().parents[1]
REVISION = CAD / "revision_practical_v8"
SOURCE = REVISION / "candidate/print_checks"
GROUPS = [
    ("01_frame", ["PendulumFrame"]),
    ("02_cradle_and_coin_covers", ["BatteryCase", "GCoinRetainerL", "GCoinRetainerR"]),
    ("03_sun_and_caps", ["GArmPlateR", "CapL", "CapR"]),
    ("04_side_parts_that_need_support", ["GSideExtL", "GSideExtR", "GArmGearL", "GArmGearR", "GArmLidL", "GArmLidR", "GSwitchKeeperA", "GSwitchKeeperB"]),
    ("05_gears_pinions_arms", ["MainGear", "WSGearPrint", "GArmPinionL", "GArmPinionR", "GArmL", "GArmR"]),
    ("06_adapters_and_spacers", ["GPoleAdapterL", "GPoleAdapterR", "GOutputSpacerL", "GOutputSpacerR"]),
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest = json.loads((SOURCE / "manifest.json").read_text())
    status = json.loads((REVISION / "PRINT_READINESS.json").read_text())
    entries = {entry["part"]: entry for entry in manifest["parts"]}
    names = [name for _, parts in GROUPS for name in parts]
    if len(names) != 25 or len(set(names)) != 25 or set(names) != set(entries):
        raise ValueError("Print order must cover exactly the 25 manifest parts")
    for entry in entries.values():
        if Path(entry["file"]).name != entry["file"] or sha(SOURCE / entry["file"]) != entry["sha256"]:
            raise ValueError(f"Source mesh mismatch: {entry['part']}")
    # This packager cannot promote a candidate. A sealed release must be verified
    # separately; the current pending/blocked status is copied without reinterpretation.
    if status["ready"] is not False:
        raise ValueError("Use the validated release workflow to package a ready release")
    notice = (
        "V8 PRACTICAL — NOT PRINT-READY\n\n"
        "Hold the frame, cradle and fixed sun until the cleanup sequences are checked.\n"
        f"{status['readiness_note']}\n\n"
        "Open 00_print_order.txt for the numbered parts and their saved orientations.\n"
        "The six groups contain 25 STLs. Use the files as oriented; remove supports\n"
        "before fitting hardware, then follow ASSEMBLY.md. Reuse the two V2 shells.\n"
        "07_settings_and_checks contains the partial cleanup guide and diagnostic config.\n"
        "PRINT_READINESS.json records the outstanding check and evidence source.\n"
    )
    order = ["V8 practical — part groups in intended print order", "", notice, ""]
    output_entries = []
    for folder, parts in GROUPS:
        order.append(folder)
        for name in parts:
            entry = dict(entries[name])
            entry["file"] = f"{folder}/{entry['file']}"
            output_entries.append(entry)
            order.append(f"  {Path(entry['file']).name} — {entry['supportnotes']}")
        order.append("")
    output_manifest = dict(manifest, parts=output_entries, print_order=[folder for folder, _ in GROUPS])
    output_manifest["print_readiness_file"] = "PRINT_READINESS.json"
    targets = [REVISION / "print_kit", CAD / "print_screwfree_v8"]
    for kit in targets:
        kit.mkdir(parents=True, exist_ok=True)
        expected = {entry["file"] for entry in output_entries}
        unexpected = {str(path.relative_to(kit)) for path in kit.rglob("*.stl")} - expected
        if unexpected:
            raise ValueError(f"Unexpected meshes in {kit}: {sorted(unexpected)}")
        for entry in output_entries:
            destination = kit / entry["file"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SOURCE / Path(entry["file"]).name, destination)
        (kit / "00_READ_FIRST.txt").write_text(notice)
        (kit / "00_print_order.txt").write_text("\n".join(order).rstrip() + "\n")
        (kit / "manifest.json").write_text(json.dumps(output_manifest, indent=2) + "\n")
        shutil.copy2(REVISION / "PRINT_READINESS.json", kit / "PRINT_READINESS.json")
        shutil.copy2(REVISION / "ASSEMBLY.md", kit / "ASSEMBLY.md")
        settings = REVISION / "print_settings"
        if settings.is_dir():
            for source in sorted(settings.rglob("*")):
                if source.is_file():
                    if source.is_symlink():
                        raise ValueError(f"Unexpected settings symlink: {source}")
                    destination = kit / "07_settings_and_checks" / source.relative_to(settings)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)
        for entry in output_entries:
            if sha(kit / entry["file"]) != entry["sha256"]:
                raise ValueError(f"Packaged mesh mismatch: {entry['file']}")
    files = {str(path.relative_to(targets[0])): path for path in targets[0].rglob("*") if path.is_file()}
    other = {str(path.relative_to(targets[1])): path for path in targets[1].rglob("*") if path.is_file()}
    if files.keys() != other.keys() or any(sha(path) != sha(other[name]) for name, path in files.items()):
        raise ValueError("Print kit copies differ")
    archive = CAD / "print_screwfree_v8.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as output:
        for name, path in sorted(files.items()):
            output.write(path, name)
    with zipfile.ZipFile(archive) as output:
        if output.testzip() or set(output.namelist()) != set(files) or any(output.read(name) != path.read_bytes() for name, path in files.items()):
            raise ValueError("ZIP contents differ from the print kit")
    print(json.dumps({"ready": False, "status": status["status"], "verified_stls": len(names), "identical_kit_copies": 2, "zip_sha256": sha(archive)}, indent=2))


if __name__ == "__main__":
    main()
