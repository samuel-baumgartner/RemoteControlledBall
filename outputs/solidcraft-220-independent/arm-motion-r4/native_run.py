"""Headless native verification with signed input, service and neutral snapshots."""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from stage import BASE, INDEPENDENT, OUT, digest, document, write
from kinematics import ANGLE_NAMES, CASES, FOREARMS, INPUTS, LINKS, Laws, SHELLS, WATCH, row_map, witness
from studio import Session
from project import CORE, PEERS, build

POS = 2e-6
TOL = 0.001
NATIVE = OUT / "native.json"
PROBE_KEYS = ("bbox", "center_of_mass", "volume_mm3", "area_mm2", "closed", "faces", "edges", "vertices")


def take(sc, names=None):
    reply = sc.execute("inspect.measure", **({"bodies": sorted(names)} if names is not None else {}))
    return {r["name"]: {k:r[k] for k in PROBE_KEYS if k in r} for r in reply["bodies"]}


def inspect(sc):
    result = sc.execute("document.inspect", bodies="names", timeline="summary", measure=False)
    return {"body_count": len(result["bodies"]), "bodies": sorted(result["bodies"]),
            "errors": [v for v in result["timeline"] if v.get("error")],
            "warnings": [v for v in result["timeline"] if v.get("warning")],
            "defects": result.get("defects")}


def changes(sc, commands):
    return sc.execute("parameters.change", changes={n: f"{a:.12g} deg" for n, a in commands.items()})


def compare_rows(before, after):
    distances = {n: math.dist(r["center_of_mass"], after[n]["center_of_mass"])
                 for n, r in before.items() if n in after and r.get("center_of_mass") and after[n].get("center_of_mass")}
    return {"exact_metric_match": before == after, "body_count": len(after),
            "missing_or_added": sorted(before.keys() ^ after.keys()),
            "nonidentical_rows": sorted(n for n in before.keys() & after.keys() if before[n] != after[n]),
            "max_centroid_error_mm": max(distances.values(), default=None)}


def collect(sc, scratch, names, label, report, receipt=NATIVE):
    directory = scratch / label
    directory.mkdir(exist_ok=True)
    details = report.setdefault("exports", {}).setdefault(label, {})
    for n in sorted(names):
        if n in details and "sha256" in details[n]:
            continue
        path = directory / (sha256(n.encode()).hexdigest()[:16] + ".step")
        try:
            result = sc.execute("file.export", path=str(path), bodies=[n], overwrite=True)
            details[n] = {"file": path.name, "sha256": digest(path), "bytes":path.stat().st_size}
        except (RuntimeError, FileNotFoundError) as e:
            details[n] = {"error": str(e)}
        write(receipt, report)


def main(scratch, mode):
    model = scratch / "arm-r4-full.sc"
    with ZipFile(model) as z:
        d = document(z)
    laws = Laws(d)
    with ZipFile(BASE) as z:
        base = document(z)
    report = json.loads(NATIVE.read_text()) if NATIVE.exists() else {}
    report["digest"] = digest(model)
    report["base_digest"] = digest(BASE)
    report["operating_drive_expressions"] = {n:v for n,v in laws.saved.items() if n in ANGLE_NAMES
                        or n.startswith(("arm_angle_", "elbow_", "root_drive_", "fold_drive_", "CheckedWS"))}
    report["host"] = {"hostname": os.uname().nodename, "user": os.environ.get("USER")}
    initial_value, initial_moves = laws.pose()
    command_zero = {n: initial_value(n) for n in ANGLE_NAMES}

    def save(label):
        write(NATIVE, report)
        print(label, time.strftime("%H:%M:%S"), flush=True)

    if mode == "full":
        source = model
    else:
        original = BASE if mode == "base" else model
        source = scratch / f"native-scope-{mode}.sc"
        selected = set(CASES.values()) if mode == "base" else PEERS
        report.setdefault("projections", {})[mode] = build(original, source, selected)
    with Session(source, scratch / "receipt.json") as sc:
        sc.execute("config.activate", row="Operating")
        if mode == "base":
            report["base_operating"] = inspect(sc)
            report["base_home_cases"] = take(sc, CASES.values())
            collect(sc, scratch, CASES.values(), "base", report)
            save("R2 base neutral")
            return
        operating = inspect(sc)
        if mode == "full":
            report["full_operating"] = operating
            save(f"Full Operating {operating['body_count']} bodies")
            return
        live = set(operating["bodies"])
        report["operating"] = operating
        names = WATCH & live
        home = take(sc, names)
        report["operating_metrics"] = home
        report["watch_missing"] = sorted(WATCH - live)
        save(f"Operating {len(live)} bodies, {len(operating['errors'])} errors")

        if mode in ("all", "snapshots"):
            names_by_move = {name for f in d["features"] if f["type"] == "move"
                             and f.get("angle","").startswith(("arm_angle_", "elbow_"))
                             for name in f["bodies"]}
            core = (set(CASES.values()) | set(LINKS.values()) | set(FOREARMS.values()) |
                    set(SHELLS) | {"ConnectedTrialFrame", "AxialRightBayFrame",
                                   "InstalledPiece001", "InstalledPiece045", "InstalledPiece048",
                                   "InstalledPiece119", "InstalledPiece147", "InstalledPiece169",
                                   "InstalledPiece181", "InstalledPiece326", "WSSun122",
                                   "InstalledPiece013", "InstalledPiece128", "InstalledPiece021",
                                   "InstalledPiece126", "InstalledPiece134", "InstalledPiece158", "InstalledPiece171",
                                   "InstalledPiece020", "InstalledPiece162", "InstalledPiece174",
                                   "InstalledPiece072", "InstalledPiece033", "InstalledPiece086",
                                   "InstalledPiece145", "InstalledPiece039"})
            collect(sc, scratch, CORE & live, "neutral", report)
            save("Core OCCT snapshots")
            historical = json.loads((OUT.parents[2] / "CAD/SolidCraft/Verification/solidcraft-220-ball-arm-interference/proof-ledger.json").read_text())
            history_names = {v for row in historical["baseline_moving_pairs"].values()
                             if isinstance(row,dict) and "historical_census" in row
                             for k,v in row["historical_census"].items() if k in ("name_a","name_b")} if "baseline_moving_pairs" in historical else set()
            collect(sc, scratch, (names | names_by_move | history_names) & live, "neutral", report)
            save("Arm and drive OCCT snapshots")
            if mode == "snapshots":
                return

        def read_pose(commands, reply):
            value, moves = laws.pose(changes=commands)
            current = take(sc, names)
            witnesses = {n: witness(r["center_of_mass"], current[n]["center_of_mass"],
                                    initial_moves(n), moves(n))
                         for n,r in home.items() if n in current and r.get("center_of_mass") and current[n].get("center_of_mass")}
            return {"command_deg": commands, "native_change": reply,
                    "physical_deg": {n: value(n) for n in ("arm_angle_l", "arm_angle_r", "elbow_pitch_l",
                                                           "elbow_pitch_r", "elbow_fold_l", "elbow_fold_r")},
                    "measurements": current, "witnesses": witnesses,
                    "max_witness_error_mm": max(r["error_mm"] for r in witnesses.values()),
                    "discrepancies": {n:r["error_mm"] for n,r in witnesses.items() if r["error_mm"] > TOL}}

        if mode in ("all", "motion"):
            signed = report.setdefault("signed_motor_tests", {})
            for control in INPUTS:
                amount = {"Side":70., "Pitch":30., "Hand":24.5}[control[:-6]]
                for direction in (1,-1):
                    label = f"{control} {direction*amount:+g}°"
                    command = {control:direction*amount}
                    row = read_pose(command, changes(sc, command))
                    reset = changes(sc, {control:command_zero[control]})
                    row["return"] = {"native_change":reset, **compare_rows(home, take(sc, names))}
                    signed[label] = row
                    save(f"{label}: maximum witness error {row['max_witness_error_mm']:.6g} mm")

            combined = report.setdefault("combined_tests", {})
            target = (
                ("mixed two-arm", (12, 34, -22), (-17, 46, 30), 90, -17.73),
                ("pitch and fold same signs", (0, 50, 35), (0, 50, 35), 180, 15.09),
                ("pitch and fold opposite signs", (0, 50, 35), (0, 50, -35), 270, 0),
                ("opposed shoulder diagnostic", (-30, 25, 0), (30, 25, 0), 45, -2.1),
            )
            for label, left, right, shell, ws in target:
                command = laws.joint_commands(left, right, shell, ws)
                row = read_pose(command, changes(sc, command))
                row["return"] = {"native_change":changes(sc, command_zero), **compare_rows(home, take(sc,names))}
                combined[label] = row
                save(f"{label}: maximum witness error {row['max_witness_error_mm']:.6g} mm")
            service = report.setdefault("service", {})
            stage_names = ("Service", "Service | Right bay prepared to release", "Service | Right bay separated",
                           "Service | Right bay on bench", "Service | Right Pitch disconnected",
                           "Service | Right Pitch withdrawn")
            focus = {*CASES.values(), *LINKS.values(), *FOREARMS.values(), "ConnectedTrialFrame",
                     "AxialRightBayFrame", "PitchRPart005", "PitchRPinionShaft", "PitchRBelt", "WSSun122",
                     "PitchLPart005", "PitchLPinionShaft", "PitchLPart009", "HandLCaptiveHub", "HandRCaptiveHub",
                     "RightHandSupport", "InstalledPiece181"}
            service_home = None
            for stage in stage_names:
                reply = sc.execute("config.activate", row=stage)
                info = inspect(sc)
                current_names = set(info["bodies"])
                current = take(sc, focus & current_names)
                service_home = service_home or current
                service[stage] = {"activate":reply, "inventory":info,
                    "measurements": current, "displacement_from_service_mm":
                    {name:[p-q for p,q in zip(r["center_of_mass"],service_home[name]["center_of_mass"],strict=True)]
                     for name,r in current.items() if name in service_home and r.get("center_of_mass")
                     and service_home[name].get("center_of_mass")}}
                save(f"{stage}: {info['body_count']} bodies, {len(info['errors'])} errors")
            sc.execute("config.activate", row="Service")
            move = sc.execute("parameters.change", changes={"CartridgeLift":"2.3 mm", "CartridgeEscort":"60 mm"})
            left = {n for n in focus if n.startswith("PitchL")} & current_names
            moved = take(sc,left)
            service["left pitch cartridge"] = {"native_change":move,
                 "expected_mm":[0,-60,2.3], "observed_mm":
                 {n:[p-q for p,q in zip(r["center_of_mass"],service_home[n]["center_of_mass"],strict=True)]
                  for n,r in moved.items() if n in service_home}}
            sc.execute("parameters.change", changes={"CartridgeLift":"0 mm", "CartridgeEscort":"0 mm"})
            service["service_return"] = compare_rows(service_home, take(sc, service_home))
            sc.execute("config.activate", row="Operating")
            final = inspect(sc)
            service["operating_return"] = {**compare_rows(home, take(sc,names)),
                                            "full_inventory_equal": operating["bodies"] == final["bodies"],
                                            "full_timeline_errors_equal": operating["errors"] == final["errors"]}
            save("Service and Operating returns")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv)>2 else "all")
