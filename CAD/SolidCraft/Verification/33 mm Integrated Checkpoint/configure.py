"""Build and reopen SolidCraft configuration rows using the native command API."""
import sys
from pathlib import Path

from integrate import (BOARD_LENGTH, CORE, DRIVES, MODES, OWN, SPACER, WORK, digest, doc, read, write)

sys.path.insert(0, str(CORE))
from native import Session

SELECTED = (SPACER, "StepdownStock", "Mini560 provisional component envelope",
            "ConnectedTrialFrame", "AxialRightBayFrame", "HandRUpperJaw",
            "HandLAnchorScrew001", "WSServiceFork", "WSForkScrew1", "WSForkScrew2",
            "SwitchPlunger", "SwitchPlunger001")


def call(sc, cmd, **args):
    result = sc.execute(cmd, **args)
    print(cmd, args if cmd != "config.row" else args["name"], flush=True)
    return result


def inspected(sc):
    obj = sc.execute("document.inspect", bodies="names", timeline="summary", measure=False)
    errors = {k:[r for r in obj[k] if r.get("error")] for k in ("timeline","params")}
    assert not any(errors.values()), errors
    return obj


def metrics(sc, names):
    r = sc.execute("inspect.measure",bodies=list(names))
    vals = {m["name"]:m for m in r["bodies"]}
    assert set(vals)==set(names) and all(m.get("closed") and m.get("volume_mm3",0)>0 for m in vals.values()), vals
    return vals


def state(sc, source_map, mode, full=True):
    obj = inspected(sc)
    materialized = set(obj["bodies"])
    is_service, is_29 = mode.startswith("Service"), mode.endswith("29 mm")
    active_belts = {}
    for tag,row in source_map["hand_belts"].items():
        active = row["indexed_body" if is_service else "operating_body"]
        inactive = row["operating_body" if is_service else "indexed_body"]
        assert active in materialized and inactive not in materialized, (mode,active,inactive)
        active_belts[tag] = active
    assert (SPACER in materialized) == is_29, mode
    names = [n for n in SELECTED if n in materialized] + list(active_belts.values())
    measured = metrics(sc,names)
    table = sc.execute("config.table")
    return {"mode":mode,"active_belts":active_belts,"body_count":len(materialized),
            "measurements":measured,"table":table}


def make(source, dest, source_map_path, receipt):
    source_map = read(source_map_path)
    with Session("full-integrated-config-create",source=source) as sc:
        pre = inspected(sc)
        print(f"Loaded {len(pre['bodies'])} bodies and {len(pre['timeline'])} features", flush=True)
        call(sc,"config.configure",params=list(DRIVES),features=[
             *source_map["suppress_in_service"], *source_map["suppress_in_operating"],
             *source_map["suppress_in_33_mm"],
             *source_map["pack_routes"]["suppress_in_pack_home"],
             *source_map["pack_routes"]["suppress_in_pack_tilted"]])
        call(sc,"config.column",param=BOARD_LENGTH)
        call(sc,"config.row",name="Default",rename="Operating")
        for mode in MODES[1:]:
            changes = {}
            for key, val in (
                ("suppress_in_service",mode.startswith("Service")),
                ("suppress_in_operating",not mode.startswith("Service")),
                ("suppress_in_33_mm",not mode.endswith("29 mm")),
            ):
                changes.update({name:val for name in source_map[key]})
            for key,value in (("suppress_in_pack_home","tilted pack" not in mode),
                              ("suppress_in_pack_tilted","tilted pack" in mode)):
                changes.update({name:value for name in source_map["pack_routes"][key]})
            if mode.endswith("29 mm"):
                changes[BOARD_LENGTH] = "29 mm"
            call(sc,"config.row",name=mode,**{"from":"Operating"},values=changes)
        call(sc,"config.activate",row="Operating")
        installed = state(sc,source_map,"Operating")
        call(sc,"file.save",path=str(dest),linked_bodies=True,cache=False,preview=False,
             compression="compact",overwrite=True)
    write(receipt, {"integrated_sha256":digest(dest),"initial_operating_state":installed,
                    "archives_use_embedded_blobs":True})


if __name__ == "__main__":
    make(*(Path(s) for s in sys.argv[1:]))
