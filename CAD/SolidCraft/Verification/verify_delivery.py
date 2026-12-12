"""Measure the sealed SolidCraft binaries in isolated, disposable kernel processes."""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tarfile
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
MECH = OUT.parent / "solidcraft-220-mechanical-service"
XT = OUT.parent / "solidcraft-220-xt60-service"
FILES = {
    "mechanical": (MECH / "Ø220-Mechanical-Service.sc",
                   "06b1498996841be650c08f1f8adfb087267ea712877b0e5e2fdb2a8e15b4ea49"),
    "xt60": (XT / "Ø220-XT60-Service-Trial.sc",
             "f311ba8a9fbb7e1fe2ce6b68976f75f75e1c0ead6c860e5fbc315d827e04fc2e"),
}
sys.dont_write_bytecode = True
sys.path.insert(0, str(MECH))
import session
import kinematics as laws

DOCK = "Primary open-sided dock"
KEEPER = "Primary removable bridge keeper"
MALE = "Primary stationary male 1098"
FEMALE = "Primary battery-side female 1097"
PACK = "BatteryStock"
SADDLE = "InstalledV79V78BatterySaddle"
CAP = "MainBenchBearingCap"
PINS = ["MainPinion", "MainHubBush", "MainThrustRing", "MainThrustRing001", "MainFrontCirclip"]
MECH_FIXED = ["ConnectedTrialFrame", "V78XT60MountedDock", "V78XT60Male",
              "V78XT60DockScrew1", "V78XT60DockScrew2", "InstalledPiece031"]
LIMIT = 0.00002


def read(path):
    return json.loads(path.read_text())


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def container(path):
    with ZipFile(path) as archive:
        design = json.loads(archive.read("document.json"))
        inventory = set(archive.namelist())
        imports = [f for f in design["features"] if f["type"] == "import"]
        refs = {v for f in imports for k, v in f.items() if k.endswith("_blob") and isinstance(v, str)}
        bad = [name for name in refs if name not in inventory or
               hashlib.sha256(archive.read(name)).hexdigest() != Path(name).stem]
        return {
            "sha256": digest(path),
            "imports": len(imports),
            "verified_content_addressed_blobs": len(refs) - len(bad),
            "bad_blob_refs": sorted(bad),
            "imports_without_embedded_bytes": [f["name"] for f in imports if
                                               not (f.get("step_blob") or f.get("records_blob")
                                                    or f.get("iges_blob") or f.get("step"))],
            "linked_imports": [f["name"] for f in imports if f.get("link") or f.get("linked")],
            "cache_body_stream_bytes": archive.getinfo("cache/bodies.bin").file_size,
            "visibility": design["visibility"],
        }


def measure(sc, names=None):
    args = {"bodies": sorted(names)} if names is not None else {}
    data = sc.execute("inspect.measure", **args)
    measured = {r["name"]: r for r in data["bodies"]}
    if names is not None and set(names) != set(measured):
        raise RuntimeError(f"Body selection differs: {set(names) ^ set(measured)}")
    return measured


def quality(sc):
    doc = sc.execute("document.inspect", bodies="names", timeline="summary", measure=False)
    return {
        "name": doc["name"], "dirty": doc["dirty"], "body_count": len(doc["bodies"]),
        "timeline_errors": [r for r in doc["timeline"] if r.get("error")],
        "timeline_warnings": [r for r in doc["timeline"] if r.get("warning")],
        "defects": doc["defects"], "parameter_errors": [r for r in doc["params"] if r.get("error")],
    }


def parameters(sc):
    return {r["name"]: r for r in sc.execute("parameters.list", filter="user")["parameters"]}


def edit(sc, values, unit):
    result = sc.execute("parameters.change", changes={n: f"{v} {unit}" for n, v in values.items()})
    if result["errors"]:
        print("Feature rebuild errors:", result["errors"], flush=True)
    return result


def difference(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def maxerror(a, b):
    return max(abs(x) for x in difference(a, b))


def add(a, b):
    return [x + y for x, y in zip(a, b, strict=True)]


def center_after(matrix, center):
    return [sum(a*b for a, b in zip(row[:3], center, strict=True)) + row[3] for row in matrix]


def geometry_error(home, actual, delta=(0, 0, 0)):
    return max(maxerror(add(home["center_of_mass"], delta), actual["center_of_mass"]),
               *(maxerror(add(home["bbox"][k], delta), actual["bbox"][k]) for k in ("min", "max")))


def translation_check(home, actual, expected):
    return {
        "expected_mm": list(expected),
        "measured_center_change_mm": difference(actual["center_of_mass"], home["center_of_mass"]),
        "max_centroid_or_bounds_error_mm": geometry_error(home, actual, expected),
        "closed": actual["closed"],
        "volume_change_mm3": actual["volume_mm3"] - home["volume_mm3"],
    }


def pose_errors(results):
    return [n for n, r in results.items() if r["max_centroid_or_bounds_error_mm"] > LIMIT
            or not r["closed"] or abs(r["volume_change_mm3"]) > 0.002]


def source_rotations(source, selected):
    out = {}
    for name in selected:
        expressions = source["kinematics"]["expressions"].get(name)
        if expressions is None and "Section" in name:
            expressions = source["kinematics"]["expressions"].get(name.split("Section")[0])
        placement = dict(expressions or []).get("Placement")
        if placement:
            rotation = laws.parse(placement)
            if rotation:
                out[name] = rotation
    return out


def angles(source, values):
    settings = dict(values)
    pending = dict(source["kinematics"]["source_controls"])
    while pending:
        before = len(pending)
        for name, expression in list(pending.items()):
            try:
                settings[name] = eval(expression, {"__builtins__": {}}, settings)
            except NameError:
                continue
            del pending[name]
        if len(pending) == before:
            raise RuntimeError(f"Unresolved frozen source laws: {pending}")
    return settings


def mechanical_controls(sc, source, build):
    home = measure(sc)
    expected = set(n for n, r in build["parts"].items() if "body" in r)
    expected_rotations = source_rotations(source, expected)
    all_names = sorted(set(expected_rotations) | set(MECH_FIXED) | {CAP, "MainStator"})
    check = {
        "document": quality(sc), "all_measured_bodies": len(home),
        "missing_admitted": sorted(expected - home.keys()),
        "extra_bodies": sorted(home.keys() - expected),
        "bodies_not_closed_or_without_volume": [n for n, r in home.items()
                                                if not r.get("closed") or not r.get("volume_mm3")],
        "source_brep_parity": {n: session.compare(source["parts"][n], home[n]) for n in sorted(expected & home.keys())},
        "missing_stock_transfers": {n: source["inventory"].get(n, source["parts"].get(n, {})).get("label")
                                    for n in ("InstalledPiece291", "InstalledPiece292", "InstalledPiece326")
                                    if n not in home},
        "source_signed_laws": source["kinematics"]["source_controls"],
        "source_rotations": expected_rotations,
    }
    p = parameters(sc)
    check["installed_parameters_and_user_table"] = {
        n: p.get(n) for n, row in p.items() if row["unit"] in ("deg", "mm")}
    zero = dict.fromkeys(laws.DRIVES, 0)
    trials = {}
    for name, value in zip(laws.DRIVES, (37, -17, 23, -31, 29, -33, 19, -21), strict=True):
        trials[name] = {name: value}
    trials["mixed"] = dict(zip(laws.DRIVES, (-43, 11, -22, 27, -18, 31, 24, -19), strict=True))
    check["tests"] = {}
    for label, changes in trials.items():
        print("Measuring mechanical control", label, flush=True)
        response = edit(sc, changes, "deg")
        actual = measure(sc, all_names)
        values = angles(source, zero | changes)
        observations = {}
        for name, new in actual.items():
            old = home[name]
            expected_center = center_after(laws.transform(expected_rotations.get(name, []), values),
                                           old["center_of_mass"])
            observations[name] = {
                "centroid_mm": new["center_of_mass"],
                "expected_centroid_mm": expected_center,
                "signed_axis_angles_deg": [eval(ang, {"__builtins__": {}}, values)
                                           for _, _, ang in expected_rotations.get(name, [])],
                "centroid_motion_mm": math.dist(old["center_of_mass"], new["center_of_mass"]),
                "centroid_error_mm": maxerror(expected_center, new["center_of_mass"]),
                "actual_bounds_mm": new["bbox"], "closed": new["closed"],
                "volume_change_mm3": new["volume_mm3"] - old["volume_mm3"],
            }
        affected = [n for n, r in observations.items() if r["centroid_motion_mm"] > LIMIT]
        incorrect = [n for n, r in observations.items()
                     if r["centroid_error_mm"] > LIMIT or not r["closed"] or abs(r["volume_change_mm3"]) > 0.002]
        expected_stationary = [n for n in all_names if n not in expected_rotations]
        stationary_errors = {n: geometry_error(home[n], actual[n]) for n in expected_stationary}
        reset = edit(sc, {n: 0 for n in changes}, "deg")
        reset_actual = measure(sc, all_names)
        reset_error = max(geometry_error(home[n], reset_actual[n]) for n in all_names)
        check["tests"][label] = {
            "inputs_deg": changes, "edit": response, "actual_centroid_moved_bodies": affected,
            "measurements": observations, "signed_law_mismatches": incorrect,
            "stationary_errors_mm": stationary_errors,
            "reset": reset, "reset_max_bounds_or_centroid_error_mm": reset_error,
            "pass": bool(affected and not incorrect and not response["errors"] and not reset["errors"]
                         and reset_error <= LIMIT and max(stationary_errors.values()) <= LIMIT),
        }
    return check


def clearance(sc, moving, fixed, reach=0.0):
    for delay in (2, 4, 8, 16, 32, 0):
        try:
            result = sc.execute("inspect.clearance", bodies=moving, against=fixed,
                                clearance=reach, min_volume=0.00000001, tolerance=0.0000001)
            break
        except RuntimeError as exc:
            if not delay or "not enough available memory" not in str(exc):
                raise
            print(f"Kernel clearance admission: {exc}; retrying in {delay}s", flush=True)
            time.sleep(delay)
    return {k: result[k] for k in ("overlaps", "near", "unchecked", "truncated",
                                  "pairs_checked", "pairs_reused", "pairs_pruned")}


def interference(sc, a, b):
    return sc.execute("inspect.interference", bodies=[a, b], budget_s=25)


def translated_copy(sc, body, name, delta):
    sc.execute("solid.move", bodies=[body], copy=True, body_name=name, translate=delta)
    return name


def mechanical_service(sc, source, build):
    home = measure(sc)
    body_occ = {n: r["occurrence"] for n, r in build["parts"].items() if "occurrence" in r}
    world = laws.world_matrices(sc)
    staged = {**source["stages"]["bay"], **source["stages"]["fixed"]}
    selected = sorted(set(staged) & home.keys())
    carried = set(source["stages"]["bay"]) & set(selected)
    fixed = set(source["stages"]["fixed"]) & set(selected)
    result = {
        "bay_source_members": len(source["stages"]["bay"]), "bay_native_measured_members": len(carried),
        "bay_source_fixed": len(source["stages"]["fixed"]), "bay_native_measured_fixed": len(fixed),
        "bay_staged_source_members_absent_from_delivery": sorted(set(source["stages"]["bay"]) - carried),
        "bay_fixed_source_members_absent_from_delivery": sorted(set(source["stages"]["fixed"]) - fixed),
        "native_bay_installed_xmin_by_body_mm": {n: home[n]["bbox"]["min"][0] for n in sorted(carried)},
        "sealed_stock_dock_and_pilots": {n: {"bbox": home[n]["bbox"], "world_matrix": world[body_occ[n]]}
                                       for n in MECH_FIXED if "XT60" in n},
        "bay": {},
    }
    legs = [
        ("seam", (16, 0, 0)), ("drop", (16, 0, -100)), ("escort", (16, -180, -100)),
        ("return escort", (16, 0, -100)), ("return drop", (16, 0, 0)), ("return seam", (0, 0, 0)),
    ]
    for name, (x, y, z) in legs:
        print("Measuring sealed bay endpoint", name, flush=True)
        command = edit(sc, {"BaySeparation": x, "BayEscort": -y, "BayDrop": -z}, "mm")
        metrics = measure(sc, selected)
        evidence = {n: translation_check(home[n], metrics[n], (x, y, z) if n in carried else (0, 0, 0))
                    for n in selected}
        exact = clearance(sc, ["MainDrawer", "AxialRightBayFrame"], MECH_FIXED)
        result["bay"][name] = {
            "edit": command, "measurements": evidence, "pose_errors": pose_errors(evidence),
            "scoped_exact_cross_pairs": exact,
        }
    result["operating_installed_exact"] = [
        interference(sc, a, b) for a, b in (
            ("MainRotor", "MainPinion"), ("InstalledPiece220", "InstalledPiece224"),
            ("InstalledPiece225", "InstalledPiece216"))]
    print("Measuring sealed pitch and Main cap exact contacts", flush=True)
    pairs = [
        ("pitch relay", "PitchRPart024", "MainDrawer", (0, -2, 0.8904)),
        ("drawer into retained Hand carrier", "MainDrawer", "HandRPart031", (0, -2, 2)),
        ("cap into seated drawer", CAP, "MainDrawer", (0, 0, -0.005)),
        ("keeper into drawer", "MainRearKeeper", "MainDrawer", (0.005, 0, 0)),
    ]
    result["contacts"] = {}
    for label, moving, fixed_part, delta in pairs:
        clean = interference(sc, moving, fixed_part)
        checkpoint = sc.execute("edit.checkpoint")["checkpoint"]
        sc.move({"occurrence": body_occ[moving]}, delta)
        trial = measure(sc, [moving])[moving]
        try:
            hit = interference(sc, moving, fixed_part)
        finally:
            sc.execute("edit.restore_checkpoint", checkpoint=checkpoint)
        result["contacts"][label] = {"moving": moving, "fixed": fixed_part, "at_home": clean,
                                     "trial": hit, "motion": translation_check(home[moving], trial, delta)}

    result["native_front_service"] = {}
    cap_peers = ["MainDrawer", *PINS]
    sample = [CAP, "MainBenchBearingCapScrew1", "MainBenchBearingCapScrew2", *PINS,
              "MainDrawer", "V78XT60MountedDock"]
    for label, screw, lift, packet in (
            ("front screws withdrawn", 22, 0, 0),
            ("cap lifted above seated packet", 22, 65, 0),
            ("cap parked and coaxial pinion packet lifted", 22, 65, 65),
            ("packet returned", 22, 65, 0), ("cap returned", 22, 0, 0), ("screws returned", 0, 0, 0)):
        response = edit(sc, {"FrontScrewsOut": screw, "FrontCapOut": lift, "MainPinionOut": packet}, "mm")
        actual = measure(sc, sample)
        offsets = {CAP: lift} | dict.fromkeys(PINS, packet) | dict.fromkeys(sample[1:3], screw)
        checks = {n: translation_check(home[n], actual[n], (0, 0, offsets.get(n, 0))) for n in sample}
        # At the two upper endpoints the cap and the packet are separate service operations.
        peers = cap_peers if packet == 0 else ["MainDrawer"]
        result["native_front_service"][label] = {
            "edit": response, "geometry": checks, "pose_errors": pose_errors(checks),
            "cap_against_scoped_peers": clearance(sc, [CAP], peers),
        }
    result["post_edit_document"] = quality(sc)
    return result



def mechanical_cap_local(sc, source):
    from interfaces import section

    _, _, z = source["main_axis_mm"]
    clamp_cap = section(sc, CAP, "Audit native cap clamp wing",
                        ([54.425, -29.55, z], [55.0, -28.75, z + 0.5]))
    clamp_drawer = section(sc, "MainDrawer", "Audit native drawer wing seat",
                           ([54.40, -29.58, z - 0.03], [55.03, -28.72, z + 0.02]))
    a, b = clamp_cap["name"], clamp_drawer["name"]
    baseline = interference(sc, a, b)
    pressed = translated_copy(sc, a, "Audit wing followed by -0.005 mm press", (0, 0, -0.005))
    return {
        "scope": "Exact local clamp wing and lower drawer seat cropped from the portable sealed file.",
        "cap_crop": clamp_cap, "drawer_crop": clamp_drawer,
        "seated": baseline,
        "pressed": interference(sc, pressed, b),
        "press": translation_check(clamp_cap, measure(sc, [pressed])[pressed], (0, 0, -0.005)),
    }


def xt_controls(sc, ledger):
    home = measure(sc)
    p = parameters(sc)
    result = {
        "document": quality(sc), "all_measured_bodies": len(home),
        "bodies_not_closed_or_without_volume": [n for n, r in home.items()
                                                if not r.get("closed") or not r.get("volume_mm3")],
        "user_parameters": p, "tests": {},
        "installed_geometry": {n: home[n] for n in
                               (MALE, FEMALE, DOCK, KEEPER, PACK, SADDLE, "CNCShield2Stock")},
    }
    law = (-math.sin(math.radians(4)), -math.cos(math.radians(4)), 0)
    female = [FEMALE, *ledger["battery"]["female_installed_boots"]]
    pack = [PACK, SADDLE, *ledger["battery"]["moving_bodies"][3:5], *ledger["battery"]["moving_bodies"][7:9]]
    shield = ["CNCShield2Stock", "InstalledV79V78LowerShieldTray", "InstalledV79V78LowerShieldKeeper"]
    screws = ["Bridge screw A", "Bridge screw B"]
    stationary = {MALE, DOCK, "V78XT60DockScrew1", "V78XT60DockScrew2", "CNCShield1Stock",
                  "StepdownStock", "Left shell XT60 window", "V78XT60Male", "V78XT60Female",
                  "InstalledPiece325", "InstalledPiece327", "IndexedMotorShaft004",
                  "Male installed reserved boot A", "Male installed reserved boot B"}
    stationary.update(n for n in home if n.startswith(("Male A R8 jacket section", "Male B R8 jacket section")))
    active = sorted(stationary | set(female + pack + shield + screws + [KEEPER]))
    endpoint = {
        "shield2_drop": 90, "bridge_screw_drop": 8, "keeper_drop": 11,
        "keeper_escort": 55, "female_stroke_conditional": 12, "battery_drop_conditional": 65,
    }
    state = dict.fromkeys(endpoint, 0)

    def test(label, changes):
        state.update(changes)
        output = edit(sc, changes, "mm")
        new = measure(sc, active)
        values = state
        offsets = (
            dict.fromkeys(shield, (0, 0, -values["shield2_drop"])) |
            dict.fromkeys(screws, (0, 0, -values["bridge_screw_drop"])) |
            {KEEPER: (0, -values["keeper_escort"], -values["keeper_drop"])} |
            dict.fromkeys(female, add([v * values["female_stroke_conditional"] for v in law],
                                       (0, 0, -values["battery_drop_conditional"]))) |
            dict.fromkeys(pack, (0, 0, -values["battery_drop_conditional"]))
        )
        evidence = {n: translation_check(home[n], new[n], offsets.get(n, (0, 0, 0))) for n in active}
        incorrect = pose_errors(evidence)
        result["tests"][label] = {"inputs_mm": state.copy(), "changed_mm": changes,
                                  "edit": output, "measurements": evidence, "pose_errors": incorrect,
                                  "pass": not (incorrect or output["errors"])}
        print("Measured XT60", label, "errors", incorrect, flush=True)

    for name, value in endpoint.items():
        test("isolated " + name, {name: value})
        test("reset " + name, {name: 0})
    for label, change in (
        ("Shield 2 release", {"shield2_drop": 42}),
        ("Shield 2 lower stand", {"shield2_drop": 90}),
        ("both screws withdrawn", {"bridge_screw_drop": 8}),
        ("keeper release", {"keeper_drop": 9}),
        ("keeper at escort height", {"keeper_drop": 11}),
        ("keeper parked", {"keeper_escort": 55}),
        ("female 12 mm with stationary male", {"female_stroke_conditional": 12}),
        ("conditional battery 65 mm", {"battery_drop_conditional": 65}),
        ("battery returned", {"battery_drop_conditional": 0}),
        ("female returned", {"female_stroke_conditional": 0}),
        ("keeper escort returned", {"keeper_escort": 0}),
        ("keeper height returned", {"keeper_drop": 0}),
        ("screws returned", {"bridge_screw_drop": 0}),
        ("Shield 2 returned", {"shield2_drop": 0}),
    ):
        test(label, change)
        if label == "female 12 mm with stationary male":
            result["held_male_gap"] = clearance(sc, [FEMALE], [MALE], 15)
        if label == "conditional battery 65 mm":
            result["conditional_pack_at_65"] = clearance(sc, [FEMALE, *pack, *female[1:]],
                [MALE, DOCK, KEEPER, *screws, *shield, "Left frame battery window",
                 "Right frame battery window 1", "Right frame battery window 2", "CNCShield1OpenTray"])
    result["post_edit_document"] = quality(sc)
    return result


def xt_contacts(sc, ledger):
    u = (math.sin(math.radians(4)), math.cos(math.radians(4)), 0)
    pull = [-0.25 * v for v in u]
    dock_shell = clearance(sc, [DOCK], ["Left shell XT60 window"], 0.02)
    near = dock_shell["near"][0]
    towards = difference(near["to"], near["from"])
    if near["a"] != DOCK:
        towards = [-v for v in towards]
    distance = math.hypot(*towards)
    probe = translated_copy(sc, DOCK, "Audit dock 0.02 mm towards exact shell witness",
                             [0.02*v/distance for v in towards])
    moved_dock = clearance(sc, [probe], ["Left shell XT60 window"], 0.03)
    offset_m = translated_copy(sc, MALE, "Audit male axial slip 0.25 mm", pull)
    offset_f = translated_copy(sc, FEMALE, "Audit female axial slip 0.25 mm", pull)
    down = [translated_copy(sc, n, "Audit mated 0.20 mm down / " + n, (0, 0, -0.2))
            for n in [MALE, FEMALE, PACK, SADDLE]]
    retained = [DOCK, "V78XT60DockScrew1", "V78XT60DockScrew2", "Left frame battery window",
                "Right frame battery window 1", "Right frame battery window 2"]
    cover = ["B tolerance plus full drop cover 1", "B tolerance plus full drop cover 2"]
    b_cores = ["B required R8 core at 3.5 mm drop", "B required R8 core at 9 mm drop"]
    bounds_names = [DOCK, KEEPER, MALE, FEMALE, *cover, "Bridge screw A", "Bridge screw B",
                    "V78XT60DockScrew1", "V78XT60DockScrew2", "Left shell XT60 window",
                    "Female installed boot A", "Female installed boot B"]
    bounds_names += [n for lane in ledger["stationary_male"].values() for n in lane["bodies"]]
    bounds_names += ["Male installed reserved boot A", "Male installed reserved boot B"]
    measured = measure(sc, bounds_names)
    return {
        "nominal_closed_shell_gap": dock_shell,
        "adverse_shell_allowance_probe_mm": 0.02,
        "adverse_shell_allowance_probe": moved_dock,
        "installed_housing_seam": clearance(sc, [MALE], [FEMALE], 0.01),
        "male_only_axial_move": interference(sc, offset_m, FEMALE),
        "pair_axial_follow_against_fixed_dock_and_pilots": clearance(
            sc, [offset_m, offset_f], retained[:3]),
        "axially_slipped_pair_still_seated": clearance(sc, [offset_m], [offset_f], 0.01),
        "pair_follow_against_installed_keeper": clearance(sc, [offset_m, offset_f], [KEEPER]),
        "mated_battery_first_drop": clearance(sc, down, retained),
        "descending_pair_still_seated": clearance(sc, down[:1], down[1:2], 0.01),
        "same_b_cores_prior_window": clearance(sc, b_cores, ["v93 local window diagnostic"]),
        "same_b_cores_delivered_window": clearance(sc, b_cores, [DOCK]),
        "delivered_B_terminal_envelope": clearance(sc, cover, [DOCK]),
        "native_x_bounds_mm": {n: [r["bbox"]["min"][0], r["bbox"]["max"][0]] for n, r in measured.items()},
        "native_window_cover_bounds_mm": {n: measured[n]["bbox"] for n in cover},
    }


def main():
    if os.uname().nodename != "pop-os":
        raise SystemExit("Run only on the linked pop-os environment")
    mode = sys.argv[1]
    package = "mechanical" if mode.startswith("mechanical-") else "xt60"
    path, expected_sha = FILES[package]
    cli = Path((Path.home() / ".local/opt/solidcraft-rcball/cli.path").read_text().strip())
    with TemporaryDirectory(prefix="sc220-delivery-exact.") as temporary:
        work = Path(temporary)
        os.environ.update(SC_RUNTIME=temporary, RAYON_NUM_THREADS="2", QT_QPA_PLATFORM="offscreen")
        os.environ.pop("DISPLAY", None)
        os.environ.pop("WAYLAND_DISPLAY", None)
        copy = work / path.name
        shutil.copyfile(path, copy)
        if digest(copy) != expected_sha:
            raise RuntimeError("The isolated binary does not match its expected sealed SHA256")
        session.OWN = work
        # The kernel sees the binary and its embedded blobs, while the original
        # output trees (including every source STEP and published ledger) are masked.
        wrapper = work / "solidcraft-isolated"
        wrapper.write_text(f'#!/bin/bash\nexec bwrap --ro-bind / / --dev /dev --proc /proc '
                           f'--tmpfs "{ROOT / "outputs"}" --bind "{work}" "{work}" '
                           f'--die-with-parent --chdir "{work}" "{cli}" "$@"\n')
        wrapper.chmod(0o700)
        session.CLI = wrapper
        if package == "mechanical":
            with tarfile.open(MECH / "geometry-inputs.tar.gz") as archive:
                source = json.load(archive.extractfile("source-scene.json"))
            receipt = read(MECH / "model-receipt.json")
        else:
            receipt = read(XT / "service-ledger.json")
        with session.Session(mode, source=copy) as sc:
            if mode == "mechanical-controls":
                evidence = mechanical_controls(sc, source, receipt)
            elif mode == "mechanical-service":
                evidence = mechanical_service(sc, source, receipt)
            elif mode == "mechanical-cap-local":
                evidence = mechanical_cap_local(sc, source)
            elif mode == "xt60-controls":
                evidence = xt_controls(sc, receipt)
            elif mode == "xt60-contacts":
                evidence = xt_contacts(sc, receipt)
            else:
                raise ValueError(mode)
        evidence["binary"] = container(copy)
        evidence["method"] = {"cli": str(cli), "cli_sha256": digest(cli), "host": os.uname().nodename,
                              "fresh_headless_kernel": True, "output_tree_masked_in_kernel": True}
        write(OUT / f"{mode}.json", evidence)
        print(f"Wrote {mode}.json", flush=True)
        for pattern in ("*.jsonl", "*.stderr.log"):
            for path in work.glob(pattern):
                if path.suffix == ".jsonl":
                    import gzip
                    with gzip.open(OUT / f"{path.name}.gz", "wb") as output, path.open("rb") as stream:
                        shutil.copyfileobj(stream, output)
                else:
                    shutil.copyfile(path, OUT / path.name)


if __name__ == "__main__":
    main()
