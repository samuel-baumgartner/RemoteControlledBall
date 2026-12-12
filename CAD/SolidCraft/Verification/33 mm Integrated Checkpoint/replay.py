"""Reopen saved SolidCraft bytes, exercise the native rows, and replay service poses."""
from copy import deepcopy
from pathlib import Path
import sys

from configure import SELECTED, Session, inspected, metrics, state
from integrate import BASE, BAY, CORE, DRIVES, HAND, MINI, MODES, OUT, SPACER, WORK, archive, digest, doc, index, read, write

V6 = BASE.parent
PEERS = OUT / "solidcraft-220-close-installed-peers"
PACK_PEERS = ("Pack A section 01", "Pack B section 11",
              "Pack A section 01 | tilted route", "Pack B section 11 | tilted route")
HAND_CONTROL_PEERS = ("HandLPart009", "HandRPart009", "HandLCaptiveHub", "HandRCaptiveHub")
FIXED_POSITIVE = ("InstalledPiece327", "SwitchPlunger", "SwitchPlunger001",
                  "InstalledPiece221", "InstalledPiece222", "InstalledPiece215", "InstalledPiece223")
PADS = ("Mini560 A pad exit 03","Mini560 B pad exit 03")
PROJECT_NAMES = {*SELECTED,*PACK_PEERS,*HAND_CONTROL_PEERS,*FIXED_POSITIVE,*PADS,
                 "HandLPart010","HandRPart010","HandLPart010 circulating","HandRPart010 circulating",
                 "StepdownOpenTray","StepdownKeeper","StepdownKeeperScrew","StepdownKeeperScrew001",
                 "StepdownMountScrew","StepdownMountScrew001"}
PINNED = {name:V6/"receipts"/f"ordered-{name}.json" for name in "ABCDEF"}
FULL = "full"


def row_values(d, mode):
    tab = d.get("configs")
    if not tab:
        return {}
    [row] = [r for r in tab["rows"] if r["name"] == mode]
    return list(zip(tab["columns"],row["cells"],strict=True))


def projection(source, label, names, keep_table=False, mode="Service"):
    """Retain actual geometry, tools, occurrence ancestry and exact moved membership."""
    d = deepcopy(doc(source))
    names = set(names)
    suppression = {c["suppress"]: v=="true" for c,v in row_values(d,mode) if "suppress" in c}
    if not keep_table and "configs" in d:
        p = index(d,"params","name")
        for c,v in row_values(d,mode):
            if "param" in c:
                p[c["param"]]["expr"] = v
        del d["configs"]
    required = set(names)
    for f in reversed(d["features"]):
        if f["type"]=="combine" and f["target"] in required:
            required.update(f["tools"])
    selected = {f["id"] for f in d["features"] if set(f.get("body_names",[])) & required
                or f["type"]=="combine" and f["target"] in required}
    sketches = {f["sketch"] for f in d["features"]
                if f["id"] in selected and isinstance(f.get("sketch"),int)}
    selected |= sketches
    keep = []
    for original in d["features"]:
        f = original
        if f["type"]=="move":
            subjects = [n for n in f["bodies"] if n in required]
            if not subjects:
                continue
            f = {**f,"bodies":subjects}
        elif f["id"] not in selected:
            continue
        if not keep_table:
            f = {**f,"suppressed":suppression.get(f["id"], f.get("suppressed",False))}
        keep.append(f)
    d["features"] = keep
    cids = {f["component"] for f in keep if f.get("component")}
    comps = index(d,"components")
    for cid in tuple(cids):
        while comps[cid]["parent"]:
            cid = comps[cid]["parent"]
            cids.add(cid)
    d["components"] = [r for r in d["components"] if r["id"] in cids]
    d["occurrences"] = [r for r in d["occurrences"] if r["component"] in cids]
    d["visibility"]["hidden_bodies"] = sorted(names & set(d["visibility"]["hidden_bodies"]))
    d["visibility"]["hidden_sketches"] = sorted(sketches)
    if keep_table and "configs" in d:
        tab = d["configs"]
        feature_ids = set(index(d,"features"))
        columns = [i for i,c in enumerate(tab["columns"]) if "suppress" not in c or c["suppress"] in feature_ids]
        tab["columns"] = [tab["columns"][i] for i in columns]
        for row in tab["rows"]:
            row["cells"] = [row["cells"][i] for i in columns]
    target = WORK/f"{label}.sc"
    archive(target,d,[source])
    return target


def settings(sc, changes):
    if changes:
        return sc.execute("parameters.change",changes=changes)


def samples(source, mapping, root, full=False):
    opened = source if full else projection(source,"configuration-check",PROJECT_NAMES,keep_table=True)
    target = root/("configuration-reopen-full.json" if full else "configuration-reopen.json")
    report = {"archive_sha256":digest(source),"source_scope":"whole saved model" if full else
              "standalone native projection from saved bytes with table columns pruned to the selected bodies",
              "mode_results":{}}
    with Session("configuration-reopen"+("-full" if full else ""),source=opened) as sc:
        home = state(sc,mapping,"Operating")
        archive_info = doc(source)
        hidden = set(archive_info["visibility"]["hidden_bodies"])
        assert not hidden.intersection(home["active_belts"].values())
        report["initial_operating"] = home
        report["visible_active_belts_at_open"] = True
        write(target,report)
        if full:
            return
        for mode in (r["name"] for r in archive_info["configs"]["rows"]):
            preview = sc.execute("config.preview",row=mode)
            sc.execute("config.activate",row=mode)
            current = state(sc,mapping,mode)
            live = set(inspected(sc)["bodies"])
            tilted = "tilted pack" in mode
            assert (PACK_PEERS[2] in live) == tilted and (PACK_PEERS[0] in live) != tilted, mode
            report["mode_results"][mode] = {"preview":preview,"activated":current}
            write(target,report)
        sc.execute("config.activate",row="Operating")
        assert state(sc,mapping,"Operating")["measurements"] == home["measurements"]
        angles = ((225,-21,19,-31,23,-33,29,-90),(315,21,-19,-630,630,33,-29,90))
        active = list(home["active_belts"].values())
        control_results=[]
        for x in (-1, 1, *angles):
            change = dict(zip(DRIVES,[f"{a} deg" for a in x],strict=True)) if isinstance(x,tuple) else                      {"HandLInput":f"{x} deg","HandRInput":f"{-x} deg"}
            settings(sc,change)
            vals=metrics(sc,[*active,*HAND_CONTROL_PEERS,*PADS])
            control_results.append({"drive_settings":change,"readback":vals})
        sc.execute("config.activate",row="Operating")
        assert state(sc,mapping,"Operating")["measurements"] == home["measurements"]
        report.update(drive_trials=control_results, exact_operating_return=True)
        write(target,report)


def measured_delta(a,b):
    return {n:[y-x for x,y in zip(a[n]["center_of_mass"],b[n]["center_of_mass"],strict=True)]
            for n in a}


def geometric_gap(a,b):
    return max(max(x-v,u-y) for x,y,u,v in
               zip(a["bbox"]["min"],a["bbox"]["max"],b["bbox"]["min"],b["bbox"]["max"],strict=True))


def clearance(sc, moving, peers, ms, threshold=.025):
    measures = []
    for a in moving:
        near = [b for b in peers if a != b and geometric_gap(ms[a],ms[b]) <= threshold]
        for b in near:
            try:
                reply = sc.execute("inspect.clearance",bodies=[a],against=[b],clearance=threshold,
                                   tolerance=1e-6,min_volume=2e-6)
                measures.append({"pair":[a,b],"native":reply})
            except RuntimeError as exc:
                measures.append({"pair":[a,b],"kernel_unresolved":str(exc)})
    return {"screening":"indexed endpoint only. Conservative Cartesian distance excludes only disjoint bounds.",
            "exact":measures}


def staged_plan():
    pack_mode = "Service with tilted pack"
    basic = {}
    for phase,pin in PINNED.items():
        raw = read(pin)
        entry = {k:v for k,v in raw["entry"].items() if k!="ConverterBoardService"}
        rows = [{"label":r["label"],"controls":r["delta"],"moving":r["moving"],
                 "peers":r["local_collision_peers"]} for r in raw["steps"]]
        basic[phase] = (entry,rows,pack_mode if phase in "DEF" else "Service")
    mini = read(MINI/"native-reopen-33.json")
    entry = {k:v for k,v in mini["stage_G_entry"].items() if k!="ConverterBoardService"}
    grows = [{"label":step["name"],"controls":step["control"],"moving":step["moves"],
              "peers":[]} for step in mini["stage_G_steps_and_exact_reverse"]]
    grows.insert(5,{"label":"conditional G wire release gate (representation)",
                    "controls":{"Mini560ServiceSeparated":"1"},"moving":[],"peers":[]})
    basic["G"] = (entry,grows,pack_mode)
    for step in grows:
        entry = entry | step["controls"]
    h = [
        ("fork approach at +Z5",{"Mini560ForkOffsetY":"0 mm"},["WSServiceFork"]),
        ("fork to pickup datum",{"Mini560ForkOffsetZ":"0 mm"},["WSServiceFork"]),
        ("fork screws through pickup tunnels",{"Mini560ForkScrewOffsetY":"0 mm"},["WSForkScrew1","WSForkScrew2"]),
        ("WS clamp backoff",{"WSClampBackoff":"3.6 mm"},["WSAxialClamp"]),
        ("WS driver park",{"WSAxialDriverPark":"260 mm"},["WSAxialDriver solid 1","WSAxialDriver solid 2","WSAxialDriver solid 3"]),
        ("withdraw supported WS packet",{"WSPull":"110 mm"},["InstalledPiece181","InstalledPiece327","WSServiceFork"]),
    ]
    basic["H"] = (entry,[{"label":label,"controls":controls,"moving":movers,
                           "peers":["StepdownOpenTray","StepdownStock"]} for label,controls,movers in h],pack_mode)
    for _,controls,_ in h:
        entry |= controls
    bay = read(BAY.parent/"receipts/staged-native-readback.json")
    def rename(n):
        return n+" | tilted route" if n.startswith("Pack ") else n

    rows = [{"label":label,"controls":row["controls"],"moving":[rename(n) for n in row["after_mm"]],
             "peers": [], "pinned_centers":{rename(n): v for n,v in row["after_mm"].items()}}
            for label,row in bay["stages"].items()]
    rows.extend([
        {"label":"loaded bay release +X16","controls":{"BaySeparation":"16 mm"},"moving":["AxialRightBayFrame","HandRUpperJaw","HandRUpperJawM12_1","HandRUpperJawM12_2","FixturePlatform","FixtureHandle"],"peers":["ConnectedTrialFrame","StepdownOpenTray"]},
        {"label":"loaded bay drop -Z100","controls":{"BayDrop":"100 mm"},"moving":["AxialRightBayFrame","HandRUpperJaw","HandRUpperJawM12_1","HandRUpperJawM12_2","FixturePlatform","FixtureHandle"],"peers":["ConnectedTrialFrame","StepdownOpenTray"]},
        {"label":"loaded bay escort -Y180","controls":{"BayEscort":"180 mm"},"moving":["AxialRightBayFrame","HandRUpperJaw","HandRUpperJawM12_1","HandRUpperJawM12_2","FixturePlatform","FixtureHandle"],"peers":["ConnectedTrialFrame","StepdownOpenTray"]},
    ])
    basic["bay"] = (entry,rows,pack_mode)
    return basic


def phase(source, root, label):
    entry, trials, mode = staged_plan()[label]
    names = sorted({n for r in trials for n in (*r["moving"],*r["peers"])})
    d = doc(source)
    selected = {f["name"] for f in d["params"]}
    entry = {k:v for k,v in entry.items() if k in selected}
    # Match the sealed trim station locks without importing any external appearance.
    path = projection(source,f"replay-{label}",names,mode=mode)
    target = root/f"service-{label}.json"
    report = {"archive_sha256":digest(source),"service_row":mode,"stage_entry":entry,
              "scope":"embedded projection, selected native bodies and exact as-saved placement controls",
              "steps":[],"restore":[]}
    with Session(f"replay-stage-{label}",source=path) as sc:
        inspected(sc)
        home = metrics(sc,names)
        settings(sc,entry)
        previous=metrics(sc,names)
        undo=[]
        values = {r["name"]:r["expr"] for r in doc(path)["params"] if not r.get("model")}
        defaults = dict(values)
        values |= entry
        for r in trials:
            change = r["controls"]
            undo.append(({k:values[k] for k in change},previous))
            values |= change
            settings(sc,change)
            updated = metrics(sc,names)
            mover_positions = {n:updated[n]["center_of_mass"] for n in r["moving"]}
            peer_checks = clearance(sc,r["moving"],r["peers"],updated) if r["peers"] else {}
            pinned_delta = {n:[a-b for a,b in zip(updated[n]["center_of_mass"],v,strict=True)]
                            for n,v in r.get("pinned_centers",{}).items()}
            report["steps"].append({**r,"centers_mm":mover_positions,"native_changed_mm":
                 {n:v for n,v in measured_delta(previous,updated).items() if max(map(abs,v))>2e-8},
                 "source_center_residual_mm":pinned_delta,"exact_near_endpoints":peer_checks})
            previous = updated
            write(target,report)
        for inverse,expected in reversed(undo):
            settings(sc,inverse)
            actual = metrics(sc,names)
            ok = actual == expected
            report["restore"].append({"controls":inverse,"native_measurements_exact":ok})
            if not ok:
                report["restore"][-1]["center_residuals_mm"] = measured_delta(expected,actual)
        settings(sc,{k:defaults[k] for k in entry})
        report["restored_neutral_native_measurements"] = metrics(sc,names) == home
        write(target,report)


if __name__=="__main__":
    command,model,root,*more = sys.argv[1:]
    model,root = Path(model),Path(root)
    if command in ("config",FULL):
        samples(model,read(more[0]),root,full=command==FULL)
    elif command=="phase":
        phase(model,root,more[0])
