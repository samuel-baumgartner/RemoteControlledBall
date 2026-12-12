"""Read installed and staged geometry from the saved SolidCraft archive."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "solidcraft-220-ball-integrated"))
from configure import Session, inspected, metrics
from integrate import WORK, digest, doc, write, read
from replay import geometric_gap, projection, settings, staged_plan

GROUP = ("StepdownOpenTray", "StepdownKeeper", "StepdownStock",
         "Mini560 provisional component envelope", "StepdownKeeperScrew", "StepdownKeeperScrew001")
ANCHOR_WINDOW = {"bbox": {"min": [-59.38, -1.13, 33.37], "max": [-54.12, 68., 38.63]}}
FORK = ("WSServiceFork", "WSForkScrew1", "WSForkScrew2")
WS_GROUP = ("InstalledPiece181", "WSServiceSpindle", "WSAxialClamp", *FORK, "InstalledPiece325",
            "InstalledPiece327", "WSBenchKeeperScrew1", "WSBenchKeeperScrew2", "WSBenchMotorKeeper",
            "IndexedMotorShaft004", "InstalledPiece326", "WSBenchPlanetEndCollar", "WSBenchPlanetEndScrew",
            "WSAxialDriver solid 1", "WSAxialDriver solid 2", "WSAxialDriver solid 3")


def mount_settings():
    entry, steps, _ = staged_plan()["G"]
    return entry | {k: v for step in steps[:5] for k, v in step["controls"].items()}


def dump(sc, names):
    return {name: row for i in range(0, len(names), 90)
            for name, row in metrics(sc, names[i:i+90]).items()}


def inventory(model):
    session_file = WORK / "inventory.sc"
    session_file.symlink_to(model.resolve())
    with Session("saved-assembly-inventory", source=session_file) as sc:
        home = inspected(sc)
        home_names = sorted(home["bodies"])
        home_rows = dump(sc, home_names)
        print("Operating inventory", len(home_names), flush=True)
        sc.execute("config.activate", row="Service with tilted pack")
        settings(sc, mount_settings())
        staged_names = sorted(inspected(sc)["bodies"])
        staged_rows = dump(sc, staged_names)
        print("Stage G entry inventory", len(staged_names), flush=True)
    write(WORK / "inventory.json", {
        "archive_sha256": digest(model), "operating": home_rows, "staged": staged_rows})


def union_bounds(rows, names, delta=(0,0,0)):
    return {"bbox": {
        key: [operation(row["bbox"][key][i] + expansion(0, delta[i])
                        for name in names for row in [rows[name]])
              for i in range(3)]
        for key, operation, expansion in (("min", min, min), ("max", max, max))
    }}


def transfer(model):
    inventory = read(WORK / "inventory.json")
    assert inventory["archive_sha256"] == digest(model)
    staged = inventory["staged"]
    # Potential converter bypasses from the stock +Z6/+Y2.2 station.
    # Separate corridor boxes avoid dragging distant parts into this scope.
    axes = ((0, 55, 48), (0, -35, 38), (-32, 3, 42), (32, 3, 42))
    sweeps = [union_bounds(staged, GROUP, delta) for delta in axes]
    peers = [n for n, row in staged.items()
             if n != "NominalShellEnvelope" and min(geometric_gap(row, cover) for cover in sweeps) < .4]
    print("Mini560 candidate corridor peers", peers, flush=True)
    anchor_peers = [n for n, row in staged.items()
                    if n != "NominalShellEnvelope" and geometric_gap(row, ANCHOR_WINDOW) < .03]
    print("HandL anchor/tool corridor peers", anchor_peers, flush=True)
    names = set(peers) | set(GROUP) | set(WS_GROUP) | set(anchor_peers)
    names.update(n for n in staged if n.startswith(("Mini560 A ", "Mini560 B ")))
    scope = projection(model, "stage-G-transfer", names, mode="Service with tilted pack")
    folder = WORK / "stage-g"
    folder.mkdir()
    with Session("stage-G-transfer", source=scope) as sc:
        inspected(sc)
        settings(sc, mount_settings())
        current = dump(sc, sorted(names))
        assert current == {n: staged[n] for n in names}
        export_names = names - {"ConnectedTrialFrame"}
        for name in sorted(export_names):
            sc.execute("file.export", path=str(folder / f"{name}.step"), bodies=[name])
        settings(sc, dict(zip(("Mini560ForkOffsetY", "Mini560ForkOffsetZ", "Mini560ForkScrewOffsetY"),
                              ("0 mm", "0 mm", "0 mm"), strict=True)))
        seated = metrics(sc, FORK)
        for name in FORK:
            sc.execute("file.export", path=str(folder / f"{name}-seated.step"), bodies=[name])
    write(WORK / "transfer-bound.json", {"entry": current, "seated": seated})
    write(WORK / "transfer.json", {"peers": peers, "anchor_peers": anchor_peers, "names": sorted(names)})


if __name__ == "__main__":
    mode, model = sys.argv[1:]
    {"inventory": inventory, "transfer": transfer}[mode](Path(model))
