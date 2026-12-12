#!/usr/bin/env python3
"""Install the repository's V7–V8 proxies into an existing FreeCAD profile.

Run with --check to compare only. Close the affected documents before installing.
For an existing session, run macros/restore_ball_proxies.FCMacro to refresh the
trusted installed modules, or fully quit and restart FreeCAD.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def profile_directory():
    candidates = [
        Path.home() / ".var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen",
        Path.home() / ".local/share/FreeCAD/v1-1/Mod/BallGen",
        Path.home() / ".local/share/FreeCAD/Mod/BallGen",
    ]
    existing = [path for path in candidates if path.is_dir()]
    if len(existing) != 1:
        raise RuntimeError("Specify --destination: expected exactly one existing BallGen profile, found "
                           + str(len(existing)))
    return existing[0]


def install(source, destination, versions, check=False):
    destination = Path(destination)
    if not destination.is_dir():
        raise ValueError("Destination must be an existing FreeCAD Mod/BallGen directory")
    results = []
    stamp = time.strftime("%Y%m%d-%H%M%S")
    names = ["Init.py"] if (Path(source) / "Init.py").is_file() else []
    if (Path(source) / "ballgen_restore.py").is_file():
        names.append("ballgen_restore.py")
    for version in versions:
        names.append(f"ballgen{version}.py")
        for suffix in ("functional", "screwfree", "screwfree_r2", "simple", "layout", "stable", "integral", "practical"):
            candidate = f"ballgen{version}_{suffix}.py"
            if (Path(source) / candidate).is_file():
                names.append(candidate)
    # Validate the entire requested set before writing any module.
    for name in names:
        src = Path(source) / name
        if not src.is_file():
            raise FileNotFoundError(src)
        compile(src.read_text(), str(src), "exec")
    for name in names:
        src, dst = Path(source) / name, destination / name
        same = digest(src) == digest(dst)
        if not check and not same:
            if dst.exists():
                backup = destination / "backups" / stamp
                backup.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dst, backup / name)
            with tempfile.NamedTemporaryFile(dir=destination, prefix=".ballgen-", delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(src.read_bytes())
            try:
                temporary.chmod(0o644)
                temporary.replace(dst)
            finally:
                temporary.unlink(missing_ok=True)
        results.append((name, same if check else digest(src) == digest(dst)))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--versions", nargs="+", type=int, choices=[7, 8], default=[7, 8])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = args.destination or profile_directory()
    results = install(Path(__file__).resolve().parents[1] / "generator", target, args.versions, args.check)
    print("FreeCAD profile:", target)
    if target.resolve() == (Path(__file__).resolve().parents[1] / "generator").resolve():
        print("This FreeCAD profile already links directly to the repository generators.")
    for name, matches in results:
        print(name + (": matches repository" if matches else ": differs from repository"))
    if args.check and not all(matches for _, matches in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
