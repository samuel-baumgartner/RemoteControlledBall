"""Reopen the delivered design and exercise native states and actual tool motion."""
from math import dist, isclose
from pathlib import Path
import sys

from build import BENCH, LIFT_Z, POSE_Z, RECEIVER, RECEIVER_X, RELEASED, ROW_NAMES, SEATED
from context import (BASE, FIXED, MODE, MOUNTS, SHELL, SOURCE, TRAY, WIRE, WORK, Session,
                     archive, digest, doc, dump, inspected, projection, read, settings, staged_plan, write)
from integrate import DRIVES
from native_geometry import WS_GROUP

H_TRAVEL = (
    ("fork approach", {"Mini560ForkOffsetY":"0 mm"}, {"WSServiceFork":(0,-155,0)}),
    ("fork lower", {"Mini560ForkOffsetZ":"0 mm"}, {"WSServiceFork":(0,0,-5)}),
    ("fork screws", {"Mini560ForkScrewOffsetY":"0 mm"},
        {n:(0,-205,0) for n in ("WSForkScrew1","WSForkScrew2")}),
    ("clamp backoff", {"WSClampBackoff":"3.6 mm"},
        {n:(0,3.6,0) for n in WS_GROUP if n=="WSAxialClamp" or n.startswith("WSAxialDriver ")}),
    ("driver park", {"WSAxialDriverPark":"260 mm"},
        {n:(0,260,0) for n in WS_GROUP if n.startswith("WSAxialDriver ")}),
    ("packet withdrawal", {"WSPull":"110 mm"},
        {n:(0,110,0) for n in WS_GROUP if not n.startswith("WSAxialDriver ")}),
    ("bench screw withdrawal", {"WSForkScrewWithdraw":"38 mm"},
        {n:(0,38,0) for n in ("WSForkScrew1","WSForkScrew2")}),
    ("bench screw park", {"WSForkScrewParkZ":"20 mm"},
        {n:(0,0,-20) for n in ("WSForkScrew1","WSForkScrew2")}),
    ("bench fork lift", {"WSForkLift":"12 mm"},{"WSServiceFork":(0,0,12)}),
    ("bench fork escort", {"WSForkEscort":"48 mm"},{"WSServiceFork":(0,48,0)}),
)
DRIVE_PEERS = dict(zip(DRIVES, (SHELL,("HandLPart009",),("HandRPart009",),("SideLRotor",),
    ("SideRRotor",),("PitchLPart012",),("PitchRPart012",),("InstalledPiece327",)),strict=True))
PLUNGERS = ("SwitchPlunger","SwitchPlunger001")
OTHER = ("AxialRightBayFrame","HandRUpperJaw","BatteryStock","NominalShellEnvelope",
         "Pack A section 01","Pack B section 11","Pack A section 01 | tilted route",
         "Pack B section 11 | tilted route","HandLPart010","HandRPart010",
         "HandLPart010 circulating","HandRPart010 circulating")
H_COUNT = sum(len(movers) for _,_,movers in H_TRAVEL)
assert H_COUNT == 32

MEASUREMENT_TOLERANCE = 1e-9


def equal_measurements(expected, actual, field=""):
    """Compare topology exactly and allow roundoff in metric accumulation."""
    assert type(expected) is type(actual), (field, expected, actual)
    if isinstance(expected, dict):
        assert expected.keys() == actual.keys(), (field, expected.keys() - actual.keys(),
                                                 actual.keys() - expected.keys())
        for key in expected:
            equal_measurements(expected[key], actual[key], f"{field}/{key}")
    elif isinstance(expected, list):
        for index, (a, b) in enumerate(zip(expected, actual, strict=True)):
            equal_measurements(a, b, f"{field}/{index}")
    elif isinstance(expected, float):
        assert isclose(expected, actual, rel_tol=2e-14, abs_tol=MEASUREMENT_TOLERANCE), (
            field, expected, actual)
    else:
        assert expected == actual, (field, expected, actual)

def make_projection(candidate, names):
    subset = projection(candidate,"connected-stages", names, keep_table=True)
    scoped, saved = doc(subset),doc(candidate)
    required = {f["path_sketch"] for f in scoped["features"] if f["type"]=="sweep" and "path_sketch" in f}
    extra = required-{f["id"] for f in scoped["features"]}
    was = {f["id"]:f for f in scoped["features"]}
    scoped["features"] = [was[f["id"]] if f["id"] in was else f for f in saved["features"]
                          if f["id"] in was or f["id"] in extra]
    scoped["visibility"]["hidden_sketches"].extend(sorted(extra))
    original = saved["configs"]
    ids = {f["id"] for f in scoped["features"]}
    keys = [i for i,c in enumerate(original["columns"]) if "suppress" not in c or c["suppress"] in ids]
    scoped["configs"]["columns"] = [original["columns"][i] for i in keys]
    for a,b in zip(scoped["configs"]["rows"],original["rows"],strict=True):
        a["cells"] = [b["cells"][i] for i in keys]
    result = WORK/"connected-stages-with-paths.sc"
    archive(result,scoped,[candidate])
    return result

def shift(before, after, expected):
    result = {}
    assert before.keys() == after.keys()
    assert expected.keys() <= before.keys(), expected.keys() - before.keys()
    for name,row in before.items():
        new = after[name]
        delta = expected.get(name,(0,0,0))
        for a,b in ((row["center_of_mass"],new["center_of_mass"]),
                    *((row["bbox"][k],new["bbox"][k]) for k in ("min","max"))):
            assert dist([u+v for u,v in zip(a,delta,strict=True)],b) < 5e-6, (name,delta,a,b)
        assert abs(row["volume_mm3"]-new["volume_mm3"]) < 5e-6, name
        if name in expected:
            result[name] = [v-u for u,v in zip(row["center_of_mass"],new["center_of_mass"],strict=True)]
    return result

def export(sc,folder,names):
    folder.mkdir(exist_ok=True)
    for n in names:
        sc.execute("file.export",path=str(folder/f"{n}.step"),bodies=[n])

def drive_checks(sc, names):
    home = dump(sc,names)
    signed = []
    for direction in (-1,1):
        for control,(witness,*_) in DRIVE_PEERS.items():
            angle = direction * (90 if control=="WS" else 15)
            settings(sc,{control:f"{angle} deg"})
            moved = dump(sc,[witness,*PLUNGERS])
            delta = dist(moved[witness]["center_of_mass"],home[witness]["center_of_mass"])
            # Some of the occurrences are centered on their drive axis. In
            # that case the changed world bounds establish the rotation.
            extrema = max(dist(moved[witness]["bbox"][k],home[witness]["bbox"][k]) for k in ("min","max"))
            if control == "ShellRoll":
                export(sc,WORK/f"roll-{angle:+d}",SHELL)
            else:
                assert max(delta,extrema)>1e-6,(control,witness,angle,moved[witness])
            if control == "WS":
                target, other = PLUNGERS[::direction*-1]
                assert abs(moved[target]["center_of_mass"][2]-home[target]["center_of_mass"][2]-.39)<1e-7
                assert moved[other] == home[other]
            signed.append({"control":control,"angle_deg":angle,"occurrence":witness,"center_delta_mm":delta,
                           "bounds_delta_mm":extrema})
            settings(sc,{control:"0 deg"})
    assert dump(sc,names)==home
    return signed

def full_read(candidate, baseline, source_map):
    scoped = WORK/"whole-connected.sc"
    scoped.symlink_to(candidate.resolve())
    stage = read(WORK/"handoff-native.json")["prepared"]
    inventory = read(BASE.parent/"solidcraft-220-ball-service-closure/receipts/source-stage-entry-inventory.json")
    inv = inventory["staged"]
    other = ("AxialRightBayFrame","WSServiceFork","StepdownOpenTray","StepdownStock",*SHELL)
    stock = read(BASE/"receipts/full-standalone.json")
    new_wires = {name for names in source_map["checkpoints_live_flex_bodies"].values() for name in names}
    with Session("whole-candidate",source=scoped) as sc:
        home = inspected(sc)
        home_names = set(home["bodies"])
        assert len(home_names)==stock["live_bodies"]==563
        assert home_names==set(inventory["operating"])
        assert not home_names & (new_wires | {RECEIVER,BENCH})
        saved = dump(sc,sorted(home_names))
        equal_measurements({n:baseline[n] for n in (*WIRE,*TRAY)},
                           {n:saved[n] for n in (*WIRE,*TRAY)},"full Operating wire and tray")
        equal_measurements(stock["peer_readback"],{n:saved[n] for n in other},"full Operating peers")
        equal_measurements([33.,18.],
                           [hi-lo for lo,hi in zip(saved["StepdownStock"]["bbox"]["min"][:2],
                                                   saved["StepdownStock"]["bbox"]["max"][:2],strict=True)],
                           "Mini560 board dimensions")
        for n in ("InstalledPiece215","InstalledPiece221"):
            lo, hi = (saved[n]["bbox"][k] for k in ("min","max"))
            assert isclose(hi[1]-lo[1],6.,abs_tol=1e-9), (n,lo,hi)
        print("Whole native Operating row matches 563-body source and wire frames.",flush=True)
        sc.execute("config.activate",row=MODE)
        settings(sc,source_map["mount_preparation"])
        live = set(inspected(sc)["bodies"])
        prepared = dump(sc,sorted(live))
        equal_measurements(stage,{n:prepared[n] for n in stage},"full exposed preparation")
        assert live==set(inv)
        # The earlier inventory precedes the B reserve and both final anchor screws.
        replacements = {"Converter B section 09","HandLAnchorScrew","HandLAnchorScrew001"}
        for name in sorted(live-replacements):
            equal_measurements(inv[name],{k:prepared[name][k] for k in inv[name]},name)
        print("Whole native prepared row matches its exposed peer poses.",flush=True)
        rows = {}
        for index,row in enumerate((*ROW_NAMES,SEATED)):
            sc.execute("config.activate",row=row)
            active = set(inspected(sc)["bodies"])
            wires = source_map["checkpoints_live_flex_bodies"][ROW_NAMES[min(index,len(ROW_NAMES)-1)]]
            replaced = set(WIRE)-set(FIXED) if index else set()
            fixture = {RECEIVER,BENCH} if index>=len(ROW_NAMES)-1 else set()
            expected = (live-replaced) | set(wires) | fixture
            assert active==expected, (row,active-expected,expected-active)
            names = sorted({*TRAY,*SHELL,*FIXED,*MOUNTS,*WS_GROUP,*wires,*fixture})
            if not index:
                names = sorted(set(names)|set(WIRE))
            rows[row] = dump(sc,names)
            if not index:
                equal_measurements({n:prepared[n] for n in names},rows[row],"full neutral release")
            print("Full archive activated",row,len(active),"bodies.",flush=True)
        park = {n:v for n,v in rows[SEATED].items() if n not in MOUNTS}
        sc.execute("config.activate",row="Operating")
        assert set(inspected(sc)["bodies"]) == home_names
        equal_measurements(saved,dump(sc,sorted(home_names)),"full Operating restore")
    return {n:saved[n] for n in (*other,*WIRE,*TRAY)}, park, prepared, rows

def main(candidate, map_path, scoped_trial=False):
    model = read(map_path)
    route_names = model["checkpoints_live_flex_bodies"]
    baseline = read(WORK/"handoff-native.json")
    # Full archive opens and proves that the scoped replay shares the actual
    # shell, wire and tray placement and the prepared peer inventory.
    if scoped_trial:
        home_full, park_full, prepared_full, full_rows = baseline["operating"], {}, baseline["prepared"], {}
    else:
        home_full, park_full, prepared_full, full_rows = full_read(candidate, baseline["operating"],model)
    selected = {*WIRE,*TRAY,*SHELL,*MOUNTS,*WS_GROUP,RECEIVER,BENCH,*PLUNGERS,*OTHER}
    selected.update(n for names in DRIVE_PEERS.values() for n in names)
    selected.update(n for names in route_names.values() for n in names)
    path = make_projection(candidate,selected)
    tool_folder=WORK/"tool-operands"
    station_folder=WORK/"stations"
    station_folder.mkdir()
    nominal_folder=WORK/"stations-nominal"
    nominal_folder.mkdir()
    rows = {}
    with Session("native-connected-stages",source=path) as sc:
        original = set(inspected(sc)["bodies"])
        home = dump(sc,sorted(original))
        equal_measurements(home_full,{n:home[n] for n in home_full},"full/scoped Operating")
        export(sc,WORK/"roll-neutral",SHELL)
        drives = drive_checks(sc,sorted({*PLUNGERS,*(n for v in DRIVE_PEERS.values() for n in v)}))
        # Check the preserved service modes and both pack-route choices.
        mode_frames = {}
        for row in model["original_rows"][1:]:
            sc.execute("config.activate",row=row)
            current = set(inspected(sc)["bodies"])
            assert current >= set(WIRE)
            assert ("Pack A section 01 | tilted route" in current) == (row==MODE)
            assert "HandLPart010" in current and "HandRPart010" in current
            mode_frames[row] = dump(sc,sorted(selected&current))

        entry, g, _ = staged_plan()["G"]
        settings(sc,entry)
        exposed = dump(sc,sorted({*WIRE,*TRAY,*SHELL,*MOUNTS,*WS_GROUP}))
        prep_steps = []
        prep_undo = []
        prior = exposed
        stock_preparation = read(BASE/"receipts/service-G.json")["steps"][:5]
        for step, stock_step in zip(g[:5],stock_preparation,strict=True):
            prep_undo.append((step["controls"],prior))
            settings(sc,step["controls"])
            now = dump(sc,sorted(exposed))
            prep_steps.append({"label":step["label"],
                               "actual_delta_mm":shift(prior,now,stock_step["native_changed_mm"])})
            prior = now
        prepared = prior
        equal_measurements({n:prepared_full[n] for n in prepared if n in prepared_full},
                           {n:m for n,m in prepared.items() if n in prepared_full}, "prepared")
        equal_measurements({n:baseline["prepared"][n] for n in (*TRAY,*WIRE)},
                           dump(sc,sorted((*TRAY,*WIRE))), "stock handoff")
        export(sc,tool_folder,(*TRAY,*WS_GROUP))
        for index,row in enumerate(ROW_NAMES):
            sc.execute("config.activate",row=row)
            live = set(inspected(sc)["bodies"])
            assert live & set(WIRE) == (set(FIXED) if index else set(WIRE))
            assert (live & {n for v in route_names.values() for n in v}) == set(route_names[row])
            names = sorted({*TRAY,*SHELL,*FIXED,*MOUNTS,*route_names[row],*(WIRE if not index else ())})
            now=dump(sc,names)
            if full_rows:
                equal_measurements({n:full_rows[row][n] for n in names},now,f"full/scoped {row}")
            pose=model["checkpoint_rows"][row]
            original_tray={n:prepared[n] for n in (*TRAY,*SHELL,*FIXED,*MOUNTS)}
            shift(original_tray,{n:now[n] for n in original_tray},{n:pose for n in TRAY})
            if index:
                export(sc,nominal_folder/f"{index:02}",route_names[row])
                settings(sc,{"ConverterJacketDiameter":"3.7 mm"})
                pad=dump(sc,route_names[row])
                export(sc,station_folder/f"{index:02}",route_names[row])
                settings(sc,{"ConverterJacketDiameter":"3.2 mm"})
                equal_measurements(now,dump(sc,names),row)
            else:
                pad={}
            rows[row]={"live_flex":route_names[row],"readback":now,"padded_flex":pad}
            print("Native checkpoint",row,flush=True)
        fixed = {n:now[n] for n in now}
        settings(sc,{POSE_Z:"10.25 mm"})
        edited = dump(sc,sorted(fixed))
        edit_delta = shift(fixed,edited,{n:(0,0,.25) for n in TRAY})
        settings(sc,{POSE_Z:"10 mm"})
        equal_measurements(fixed,dump(sc,sorted(fixed)),"restored G08 after uncertified edit")
        fixture_before = dump(sc,[RECEIVER,BENCH])
        settings(sc,{RECEIVER_X:"0 mm"})
        fixture_slid = dump(sc,[RECEIVER,BENCH])
        slide = shift(fixture_before,fixture_slid,{RECEIVER:(-34,0,0)})
        settings(sc,{LIFT_Z:"0 mm"})
        fixture_seated = dump(sc,[RECEIVER,BENCH])
        rise = shift(fixture_slid,fixture_seated,{RECEIVER:(0,0,.12),BENCH:(0,0,.12)})
        sc.execute("config.activate",row=SEATED)
        if not park_full:
            park_full = dump(sc,sorted({*TRAY,*SHELL,*FIXED,RECEIVER,BENCH,*route_names[ROW_NAMES[-1]],*WS_GROUP}))
        equal_measurements(park_full,dump(sc,sorted(park_full)),"full/scoped receiver seat")
        equal_measurements(fixture_seated,dump(sc,[RECEIVER,BENCH]),"receiver seat")
        export(sc,tool_folder,(RECEIVER,BENCH))
        active = sorted({*WS_GROUP,*fixed,RECEIVER,BENCH})
        current = dump(sc,active)
        h_home = current
        h_steps = []
        undo = []
        config = {p["name"]:p["expr"] for p in doc(candidate)["params"]}
        config.update(model["mount_preparation"])
        for i,(label,change,travel) in enumerate(H_TRAVEL):
            undo.append(({n:config[n] for n in change},current))
            # Native source operands at actual ramp origins. Each mover is
            # recorded independently even when it shares a control.
            export(sc,tool_folder/f"H{i+1:02}",sorted(travel))
            settings(sc,change)
            config.update(change)
            updated=dump(sc,active)
            h_steps.append({"label":label,"controls":change,
                            "actual_delta_mm":shift(current,updated,travel),
                            "from":{n:current[n] for n in travel},
                            "to":{n:updated[n] for n in travel}})
            current=updated
            print("Native H transaction",label,len(travel),flush=True)
        for restore, expected in reversed(undo):
            settings(sc,restore)
            equal_measurements(expected,dump(sc,active),"H inverse")
        equal_measurements(h_home,dump(sc,active),"H start")
        settings(sc,{LIFT_Z:"-0.12 mm"})
        equal_measurements(fixture_slid,dump(sc,[RECEIVER,BENCH]),"receiver lower")
        settings(sc,{RECEIVER_X:"34 mm"})
        equal_measurements(fixture_before,dump(sc,[RECEIVER,BENCH]),"receiver slide out")
        for row in reversed(ROW_NAMES):
            sc.execute("config.activate",row=row)
            equal_measurements(rows[row]["readback"],dump(sc,sorted(rows[row]["readback"])),row)
        equal_measurements(prepared,dump(sc,sorted(prepared)),"returned prepared")
        for controls,previous in reversed(prep_undo):
            settings(sc,{key:entry[key] for key in controls})
            equal_measurements(previous,dump(sc,sorted(previous)),"mount inverse")
        # The original conditional sequence remains executable. Its
        # explicit separation gate continues to control the same tray.
        conditional = []
        sc.execute("config.activate",row=MODE)
        settings(sc,entry)
        for step in g[:5]:
            settings(sc,step["controls"])
        scope = [*TRAY,*FIXED,*WS_GROUP]
        original_g = dump(sc,scope)
        prior = original_g
        settings(sc,{"ConverterTrayLift":".075"})
        assert dump(sc,scope)==original_g
        settings(sc,{"ConverterTrayLift":"0"})
        for step,delta in zip(g[5:],((0,0,0),(0,0,6),(0,2.2,0),(0,0,74)),strict=True):
            settings(sc,step["controls"])
            now=dump(sc,scope)
            conditional.append({"controls":step["controls"],"tray_delta_mm":shift(prior,now,{n:delta for n in TRAY})})
            prior=now
        h_prior = prior
        for label,change,travel in H_TRAVEL:
            settings(sc,change)
            updated=dump(sc,scope)
            shift(h_prior,updated,travel)
            h_prior=updated
        sc.execute("config.activate",row="Operating")
        # H parameters used outside the table still require their inverse.
        settings(sc,{n:p["expr"] for p in doc(candidate)["params"]
                     for n in [p["name"]] if n in {k for _,c,_ in H_TRAVEL for k in c}})
        equal_measurements(home,dump(sc,sorted(original)),"returned Operating")
    write(WORK/"native-replay.json",{"archive_sha256":digest(candidate),"scope_sha256":digest(path),
          "full_operating_count":563,"full_prepared_body_count":len(prepared_full),
          "whole_archive_checkpoint_rows":list(full_rows),
          "full_park_readback":park_full,"signed_drive_occurrences":drives,"preserved_modes":mode_frames,
          "mount_preparation":prep_steps,"roundoff_tolerance":MEASUREMENT_TOLERANCE,
          "off_checkpoint_edit":{"parameter":POSE_Z,"value_mm":10.25,"tray_delta_mm":edit_delta,
                                 "flex_stationary":route_names[ROW_NAMES[-1]],"guard_applicable":False},
          "checkpoints":rows,"receiver_slide_mm":slide,"receiver_seat_mm":rise,"H_transactions":h_steps,
          "H_ramp_operand_count":H_COUNT,"separated_sequence":conditional,"exact_operating_return":True})

if __name__ == "__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]), "--scope-trial" in sys.argv[3:])
