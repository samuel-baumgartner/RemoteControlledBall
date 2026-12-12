"""Bounded native readback and exact pair witnesses on actual archive operands."""
from pathlib import Path
import shutil
import subprocess
import sys

from merge import CHANGED, DONOR, EXTERIOR, OWN, REVIEW, V4, WORK, digest, doc, live_names, read, write
from assembly import CLI, Session, limit, metric
from native_checks import E_PARK, EARLY, change, clear, grouped, open_measure

MODEL = OWN / "Ø220-Combined-V5-REVIEW.sc"
EXT = OWN / "Ø220-Combined-V5-EXTERIOR.sc"
FRAME = "ConnectedTrialFrame"
CASE = "InstalledPiece325"
CRADLE = "InstalledPiece327"
PLATE = "InstalledPiece181"
SADDLE = "InstalledV79V78BatterySaddle"
SCREW = "BatteryMountScrew"
NUT = "RightBatteryOffsetNut"
SCREWS = (SCREW, "BatteryMountScrew001")
SHELLS = ("InstalledPiece291", "InstalledPiece292")
BATTERY = ("BatteryStock", SADDLE, *SCREWS, NUT)
CARRIER = (CASE, CRADLE, "WSBenchKeeperScrew1", "WSBenchKeeperScrew2", "WSBenchMotorKeeper")
PLANET = ("IndexedMotorShaft004", "InstalledPiece326", "WSBenchPlanetEndCollar", "WSBenchPlanetEndScrew")
FIXED = (PLATE, "WSServiceSpindle", "WSAxialClamp")
FORK = ("WSServiceFork", "WSForkScrew1", "WSForkScrew2")
PACKET = (*CARRIER, *PLANET, *FIXED, *FORK)
DOCK = tuple(n for n in sorted(live_names(doc(REVIEW))) if n.startswith(
    ("V78XT60", "MaleBootClamp", "OutboardBridge")))
WIRES = tuple(n for n in sorted(live_names(doc(REVIEW))) if n.startswith(("Pack ", "Converter ")))
STEPDOWN = ("StepdownOpenTray", "StepdownStock", "StepdownKeeper", "StepdownKeeperScrew",
            "StepdownKeeperScrew001", "StepdownMountScrew", "StepdownMountScrew001")
STECK = ("SteckOpenTray", "SteckStock", "SteckKeeper", "SteckKeeperScrew",
         "SteckKeeperScrew001", "SteckMountScrew", "SteckMountScrew001")
RIGHT_FRAME = ("AxialRightBayFrame", "AxialBayBridge")
ANGLE = (0, 33.75, -33.75, 45, 90, -90, 0)
MIN_VOLUME = 0.000002


def exact(sc, a, b):
    result = clear(sc, a, b, .08)
    if any(result.get(k) for k in ("error", "unchecked", "truncated")):
        raise RuntimeError(result)
    return result


def pose_check(model, label):
    # Separate the frame kernel scope from the cheek and fastener checks.
    output = WORK / f"operating-{label}.json"
    report = {"source_sha256": digest(model), "scopes": {}}
    for tag, pairs in (
        ("frame", ((CASE, (FRAME,)),)),
        ("battery", ((CASE, BATTERY), (CRADLE, (PLATE,)))),
        ("shell", ((CASE, SHELLS), (CRADLE, SHELLS), ("InstalledPiece326", SHELLS))),
    ):
        names = tuple(dict.fromkeys(n for a, bs in pairs for n in (a, *bs)))
        with grouped(model, f"{label}-{tag}", names) as sc:
            neutral = open_measure(sc, names)
            block = {"neutral": neutral, "poses": []}
            report["scopes"][tag] = block
            angles = ANGLE if tag != "shell" else (90, -90, 0)
            for angle in angles:
                turn = {"WS": f"{angle} deg"}
                if tag == "shell":
                    turn["ShellRoll"] = {90: "315 deg", -90: "225 deg", 0: "0 deg"}[angle]
                change(sc, turn)
                hits = {a: exact(sc, [a], b) for a, b in pairs}
                count = sum(len(v["overlaps"]) for v in hits.values())
                block["poses"].append({"angle_deg": angle, "controls": turn, "pairs": hits,
                                       "positive_overlap_count": count})
                write(output, report)
            block["restored"] = metric(sc, names) == neutral
            assert block["restored"], tag
        write(output, report)


def transfer(model, label, names, controls=None):
    root = WORK / label
    root.mkdir(exist_ok=True)
    for start in range(0, len(names), 5):
        group = names[start:start + 5]
        key = f"{label}-{start}"
        with grouped(model, key, group) as sc:
            native = open_measure(sc, group)
            if controls:
                change(sc, controls)
                native = metric(sc, group)
            transfers = {}
            for name in group:
                path = root / f"{name}.step"
                sc.execute("file.export", path=str(path), bodies=[name])
                transfers[name] = {"measurement": native[name], "step_sha256": digest(path)}
            write(root / f"batch-{start}.json", {
                "model_sha256": digest(model), "controls": controls, "transfers": transfers,
            })


def relevant_exports(model):
    transfer(model, "operating", (*PACKET, *BATTERY, *SHELLS, *RIGHT_FRAME, *STECK, *STEPDOWN, *DOCK, *WIRES))


def native_scope(model, label):
    from native_checks import closed_inventory
    shutil.copyfile(model, WORK / "standalone.sc")
    closed_inventory(model)
    plan = read(WORK / "inventory-plan.json")
    for i, names in enumerate(plan["batches"]):
        with grouped(model, f"inventory-{label}-{i}", names) as sc:
            results = open_measure(sc, names)
            write(WORK / f"inventory-{i:02}.json", {"measurements": results})
    from checks_final import status_digest
    status_digest(model, WORK)


def secondary_archives(model):
    from math import dist
    coordinate_keys = ("min", "max")
    report = {}
    for label, archive in (("early", OWN / "Ø220-Combined-V5-EARLY.sc"),
                           ("installed", model), ("exterior", EXT),
                           ("conditional_H", OWN / "Ø220-Combined-V5-STAGED-H.sc")):
        scratch = WORK / f"standalone-{label}.sc"
        shutil.copyfile(archive, scratch)
        command = ["bwrap", "--ro-bind", "/", "/", "--proc", "/proc", "--dev", "/dev",
                   "--tmpfs", str(OWN.parent), "--bind", str(WORK), str(WORK),
                   "--chdir", str(WORK), "--die-with-parent", str(CLI), "bench-open", str(scratch), "--parse-only"]
        parsed = subprocess.run(command, timeout=70, text=True, capture_output=True, check=True)
        names = (CASE, CRADLE, "WSAxialClamp", "WSServiceFork", "BatteryStock", "V78XT60Female")
        with grouped(archive, f"pose-readback-{label}", names) as sc:
            measured = open_measure(sc, names)
        report[label] = {"archive_sha256": digest(archive), "masked_parse_stdout": parsed.stdout,
                         "fresh_pose_measurements": measured}
    a = report["exterior"]["fresh_pose_measurements"]
    b = report["conditional_H"]["fresh_pose_measurements"]
    for n in (CASE, CRADLE, "WSServiceFork", "WSAxialClamp"):
        dy = 113.6 if n == "WSAxialClamp" else 110
        x, y, z = a[n]["center_of_mass"]
        assert dist([x, y + dy, z], b[n]["center_of_mass"]) < 2e-6
    write(WORK / "standalone-scenes.json", report)

    changed = (CRADLE, SADDLE, SCREW)
    with grouped(DONOR, "scope-delta-neutral", changed) as sc:
        expected = open_measure(sc, changed)
    with grouped(model, "integrated-delta-neutral", changed) as sc:
        observed = open_measure(sc, changed)
    differences = {}
    for n in changed:
        old, new = expected[n], observed[n]
        volume = abs(new["volume_mm3"] - old["volume_mm3"])
        center = dist(new["center_of_mass"], old["center_of_mass"])
        extent = max(dist(old["bbox"][k], new["bbox"][k]) for k in coordinate_keys)
        assert volume < .002 and center < .001 and extent < .001, (n, volume, center, extent)
        differences[n] = {"volume_mm3": volume, "centroid_mm": center, "bbox_mm": extent}
    write(WORK / "installed-delta-parity.json", {"candidate_sha256": digest(model),
          "ws_scope_sha256": digest(DONOR), "differences": differences})


def frame_binding(model):
    """Bind the landed native frame to the exact OCCT geometry and delta."""
    output = WORK / "frame-binding.json"
    report = {}
    with grouped(REVIEW, "frame-v4-stock", [FRAME]) as sc:
        report["v4_stock"] = open_measure(sc, [FRAME])[FRAME]
    write(output, report)
    with grouped(model, "frame-v5-stock", [FRAME]) as sc:
        report["v5_final"] = open_measure(sc, [FRAME])[FRAME]
        write(output, report)
    stack = read(WORK / "frame-stack.json")
    for key, oracle in (("v4_stock", stack["input"]), ("v5_final", stack["output"]["final"])):
        actual = report[key]
        volume = abs(actual["volume_mm3"] - oracle["volume_mm3"])
        center = max(abs(a - b) for a, b in zip(actual["center_of_mass"], oracle["centroid_mm"]))
        assert volume < .25 and center < .001, (key, volume, center)
        report[key + "_exact_authority_residual"] = {"volume_mm3": volume, "centroid_mm": center}
    delta_native = report["v5_final"]["volume_mm3"] - report["v4_stock"]["volume_mm3"]
    delta_exact = stack["output"]["final"]["volume_mm3"] - stack["input"]["volume_mm3"]
    assert abs(delta_native - delta_exact) < .002
    report["native_OCCT_delta_residual_mm3"] = abs(delta_native - delta_exact)
    write(output, report)


if __name__ == "__main__":
    args = sys.argv[1:]
    limit(2350)
    action = args[0]
    model = Path(args[1]) if len(args) > 1 else MODEL
    if action == "positive":
        pose_check(REVIEW, "V4")
    elif action == "poses":
        pose_check(model, "V5")
    elif action == "exports":
        relevant_exports(model)
    elif action == "inventory":
        native_scope(model, "v5")
    elif action == "standalone":
        secondary_archives(model)
    elif action == "frame":
        frame_binding(model)
    else:
        raise SystemExit(action)
