"""Run the v7, v8 and v8 shell refits at the same time on one host.

One remote-work sync owns the project files. This process then starts three
separate FreeCAD processes, each with its own home so they do not take the
single-instance lock from each other. Each script writes only its own document
and log. Collision workers stay at one per script: the three recomputes are
what should fill the cores, and an 8 GB host cannot also keep a worker pool
per script.
"""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(os.environ.get("REMOTE_PROJECT_DIR", "/home/cybersaemi/projects/RemoteControlledBall"))
OUT = Path(os.environ.get("REMOTE_OUTPUT_DIR", "/tmp/parallel-shell"))
JOBS = (
    ("v7", ROOT / "CAD" / "_v7_shell.py"),
    ("v8", ROOT / "CAD" / "_v8_shell.py"),
    ("v8", ROOT / "CAD" / "_v8_shell.py"),
)


def launcher_text(script: Path, python_log: Path) -> str:
    return (
        "import os, sys, traceback\n"
        f"sys.stdout = open({str(python_log)!r}, 'w', buffering=1)\n"
        "sys.stderr = sys.stdout\n"
        f"print({('Executing ' + script.name)!r}, flush=True)\n"
        "sys.path.insert(0, '/app/freecad/Mod/PartDesign')\n"
        f"sys.path.insert(0, {str(ROOT / 'CAD' / 'generator')!r})\n"
        f"sys.path.insert(0, {str(script.parent)!r})\n"
        f"os.chdir({str(script.parent)!r})\n"
        "try:\n"
        f"    exec(compile(open({str(script)!r}).read(), {str(script)!r}, 'exec'), "
        f"{{'__name__': '__main__', '__file__': {str(script)!r}}})\n"
        "except SystemExit as error:\n"
        "    sys.stdout.flush(); sys.stderr.flush(); "
        "os._exit(error.code if isinstance(error.code, int) else (1 if error.code else 0))\n"
        "except BaseException:\n"
        "    traceback.print_exc()\n"
        "    sys.stdout.flush(); sys.stderr.flush(); os._exit(1)\n"
        "sys.stdout.flush(); sys.stderr.flush(); os._exit(0)\n"
    )


def start(tag: str, script: Path):
    home = OUT / f"home-{tag}"
    runtime = home / "run"
    portal = runtime / "doc" / "by-app" / "org.freecad.FreeCAD"
    portal.mkdir(parents=True, exist_ok=True)
    macro = OUT / f"run_{tag}.FCMacro"
    python_log = OUT / f"{tag}-python.log"
    python_log.unlink(missing_ok=True)
    macro.write_text(launcher_text(script, python_log))
    env = os.environ.copy()
    env.update({
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / "config"),
        "XDG_CACHE_HOME": str(home / "cache"),
        "XDG_DATA_HOME": str(home / "data"),
        "XDG_RUNTIME_DIR": str(runtime),
        "CAD_COLLISION_WORKERS": "1",
    })
    for key in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME"):
        Path(env[key]).mkdir(parents=True, exist_ok=True)
    command = [
        "flatpak", "run", "--filesystem=host",
        "--env=HOME=" + str(home),
        "--env=XDG_CONFIG_HOME=" + env["XDG_CONFIG_HOME"],
        "--env=XDG_CACHE_HOME=" + env["XDG_CACHE_HOME"],
        "--env=XDG_DATA_HOME=" + env["XDG_DATA_HOME"],
        "--env=XDG_RUNTIME_DIR=" + str(runtime),
        "--env=CAD_COLLISION_WORKERS=1",
        "--command=FreeCADCmd", "org.freecad.FreeCAD",
    ]
    log = open(OUT / f"{tag}-freecad.log", "w")
    proc = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=log,
        stderr=subprocess.STDOUT,
        env=env,
        text=True,
    )
    proc.stdin.write(f"exec(compile(open({str(macro)!r}).read(), {str(macro)!r}, 'exec'))\n")
    proc.stdin.close()
    print(f"started {tag} pid {proc.pid}", flush=True)
    return tag, proc, python_log, log


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chosen = set(sys.argv[1:])
    jobs = tuple((tag, path) for tag, path in JOBS if not chosen or tag in chosen)
    missing = [str(path) for _, path in jobs if not path.is_file()]
    unknown = chosen - {tag for tag, _ in JOBS}
    if unknown:
        print("unknown version: " + ", ".join(sorted(unknown)), file=sys.stderr)
        return 1
    if missing:
        print("missing scripts: " + ", ".join(missing), file=sys.stderr)
        return 1
    running = [start(tag, path) for tag, path in jobs]
    failed = 0
    for tag, proc, python_log, console in running:
        code = proc.wait()
        console.close()
        print(f"{tag} exit {code}", flush=True)
        if python_log.exists():
            text = python_log.read_text(errors="replace")
            tail = "\n".join(text.splitlines()[-40:])
            print(f"----- {tag} log tail -----\n{tail}\n-----", flush=True)
        else:
            print(f"{tag} produced no Python log", flush=True)
            failed = 1
        if code:
            failed = code or 1
    return failed


if __name__ == "__main__":
    sys.exit(main())
