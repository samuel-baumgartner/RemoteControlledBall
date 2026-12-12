"""Bind the selected world-space geometry through a native staged STEP round trip."""
from copy import deepcopy
from hashlib import sha256
from zipfile import ZipFile
import sys

from scope import (ANCHOR, ARCHIVE, ARCHIVE_SHA, ARM_CONTROL, ARM_SOURCE, BAY_SOURCE, CAP, CLAMP, CLOSURE, CONTROLS, CORE,
                   FRAME, IDENTITIES, INTEGRATED, INVENTORY, KEY, LOCK, MODE, PITCH,
                   PREVIOUS, SCREW, select)

sys.path[:0] = [str(CLOSURE), str(INTEGRATED)]
from native_geometry import Session, dump, inspected, mount_settings, projection, settings
from replay import row_values
from integrate import WORK, archive, digest, doc, index, read, write


def displacement(a, b):
    return [y-x for x, y in zip(a["center_of_mass"], b["center_of_mass"], strict=True)]


def changed(a, b, epsilon=2e-8):
    return {name: delta for name in a if max(map(abs, delta := displacement(a[name], b[name]))) > epsilon}


def census(authority, staged, document):
    """Audit a full saved predecessor inventory against changed native recipes."""
    assert digest(authority) == read(INVENTORY)["archive_sha256"]
    predecessor = doc(authority)
    prevf = index(predecessor, "features")
    nowf = index(document, "features")
    prevc = index(predecessor, "occurrences", "component")
    nowc = index(document, "occurrences", "component")
    prior_cells = row_values(predecessor, MODE)
    cells = row_values(document, MODE)
    active_prev = {c["suppress"]: v for c,v in prior_cells if "suppress" in c}
    active_now = {c["suppress"]: v for c,v in cells if "suppress" in c}
    changed_names = set()
    for ident in set(prevf) | set(nowf):
        a, b = prevf.get(ident, {}), nowf.get(ident, {})
        if a != b or active_prev.get(ident) != active_now.get(ident) or (
            prevc.get(a.get("component")) != nowc.get(b.get("component"))
        ):
            for f in (a, b):
                changed_names.update(f.get("body_names", []) + f.get("bodies", []))
                if "target" in f:
                    changed_names.add(f["target"])
    parameters_a = {p["name"]: p["expr"] for p in predecessor["params"] if not p.get("model")}
    parameters_b = {p["name"]: p["expr"] for p in document["params"] if not p.get("model")}
    parameters_a.update({c["param"]: v for c,v in prior_cells if "param" in c})
    parameters_b.update({c["param"]: v for c,v in cells if "param" in c})
    changed_params = {p: parameters_b.get(p) for p in sorted(set(parameters_a) | set(parameters_b))
                      if parameters_a.get(p) != parameters_b.get(p)}
    return {"predecessor_sha256": digest(authority), "archived_full_inventory_count": len(staged),
            "different_named_recipes": sorted(changed_names), "different_parameter_expressions": changed_params}


def open_projection(label, names):
    return projection(ARCHIVE, label, names, mode=MODE)


def park_readback(document, home):
    """Bind the archived v81-supported arm park to its exact native moved membership."""
    source = read(ARM_SOURCE/"module-delta.json")
    left_right = source["physical_ownership"]["carried_arm_members"]
    operator = read(ARM_SOURCE/"arm-release-exact.json")["stations"]
    v6_step = read(BAY_SOURCE/"receipts/staged-native-readback.json")["stages"]["outside indexed arm parks"]
    assert v6_step["controls"] == {ARM_CONTROL:"220 mm"}
    members, signs = {}, {"L":-1,"R":1}
    for side,sign in signs.items():
        stock = set(left_right[side].values())
        keeper = operator[side]["retainer"]
        registered = stock | {keeper["key"], keeper["screw"]}
        assert len(stock)==98
        [move] = [f for f in document["features"] if f["type"]=="move"
                  and f["translate"][0]==("-" if sign<0 else "")+ARM_CONTROL]
        assert set(move["bodies"]) == registered, (side,set(move["bodies"]) ^ registered)
        assert move["translate"][1:]==["0","0"] and move["angle"]=="0"
        members[side] = {"move_feature":move["id"],"members":sorted(registered),"delta_mm":[sign*220,0,0]}
    measured = sorted((set(members["L"]["members"]) & home.keys()) | {PITCH,CORE,CAP,"InstalledPiece291"})
    with Session("handl-arm-park",source=open_projection("handl-arm-park",measured)) as sc:
        inspected(sc)
        settings(sc,mount_settings())
        before = dump(sc,measured)
        assert before == {n:home[n] for n in measured}
        settings(sc,v6_step["controls"])
        after = dump(sc,measured)
        actual = changed(before,after)
        assert set(actual) == set(members["L"]["members"]) & set(measured)
        assert all(max(abs(x-y) for x,y in zip(actual[n],(-220,0,0))) < 2e-7 for n in actual)
        settings(sc,{ARM_CONTROL:"0 mm"})
        assert dump(sc,measured)==before
    return {"source_arm_receipt_sha256":digest(ARM_SOURCE/"arm-and-phase-continuity.json"),
            "source_native_operator_sha256":digest(BAY_SOURCE/"receipts/staged-native-readback.json"),
            "controls":v6_step["controls"],"moved_membership":members,
            "projection_shifts_mm":actual,"inverse_exact":True,
            "source_gates":"v81 indexed support, keeper extraction and captive dog backoffs precede the arm park representation"}


def main():
    assert digest(ARCHIVE) == ARCHIVE_SHA
    document = doc(ARCHIVE)
    prior = read(PREVIOUS)
    assert prior["archive_sha256"] == ARCHIVE_SHA
    staged = read(INVENTORY)["staged"]
    audit = census(INTEGRATED/"internal/Ø220-Ball.sc", staged, document)
    scopes = select(staged | prior["home"])
    imported = {n:f for f in document["features"] if f["type"] == "import"
                for n in f["body_names"]}
    bound = {}
    components = index(document, "components")
    occurrences = index(document, "occurrences", "component")
    names = set(prior["home"]) | {n for keys in scopes.values() for n in keys}
    # Boolean operands consumed by the native timeline are outside the set
    # of carried and retained physical solids.
    suppression = {c["suppress"]: v=="true" for c,v in row_values(document,MODE) if "suppress" in c}
    consumed = {n for f in document["features"] if f["type"]=="combine" and not f["keep_tools"]
                and not suppression.get(f["id"],f.get("suppressed",False)) for n in f["tools"]}
    changed_scope = sorted({n for f in document["features"] for n in f.get("body_names", [])
                            if n in audit["different_named_recipes"] and n not in consumed})
    names.update(changed_scope)
    audit["nonmaterialized_consumed_tools"] = sorted(consumed & set(audit["different_named_recipes"]))
    print("Native union scope",len(names),flush=True)
    with ZipFile(ARCHIVE) as z:
        for n in sorted(names):
            f = imported.get(n)
            if f is None:
                continue
            comp = components[f["component"]]
            o = occurrences[comp["id"]]
            ident = comp["id"], o["id"], f["id"]
            if n in IDENTITIES:
                assert ident == IDENTITIES[n], (n,ident)
            blobs = {k: v for k,v in f.items() if k.endswith("_blob") and v}
            for v in blobs.values():
                assert sha256(z.read(v)).hexdigest() == v.split("/")[-1].split(".")[0], (n,v)
            bound[n] = {"component": comp["id"], "occurrence": o["id"], "feature": f["id"],
                        "component_name": comp["name"], "blobs": blobs,
                        "expressed_moves": o.get("expressed_moves", []),
                        "timeline_moves": [m["id"] for m in document["features"]
                                           if m["type"]=="move" and n in m["bodies"]]}
    folder = WORK / "hand"
    folder.mkdir()
    home = {}
    # A bounded projection per batch keeps the expensive frame out of STEP transfer.
    export_errors = {}
    ordered = sorted(names)
    for start in range(0, len(ordered), 14):
        batch = ordered[start:start+14]
        label = f"handl-transfer-{start:03d}"
        with Session(label, source=open_projection(label,batch)) as sc:
            live = set(inspected(sc)["bodies"])
            assert set(batch)-live <= set(changed_scope), sorted(set(batch)-live)
            settings(sc,mount_settings())
            live = set(inspected(sc)["bodies"])
            active = [n for n in batch if n in live]
            if active:
                home.update(dump(sc,active))
            rest = [n for n in active if n != FRAME]
            if ANCHOR in rest:
                settings(sc,{"HandLAnchorRelease":"1"})
                parked = dump(sc,[ANCHOR])[ANCHOR]
            for n in rest:
                try:
                    sc.execute("file.export", path=str(folder/f"{n}.step"), bodies=[n])
                    assert (folder/f"{n}.step").stat().st_size > 0
                except (AssertionError, RuntimeError, OSError) as exc:
                    export_errors[n] = {"type":type(exc).__name__,"message":str(exc)}
        print("Native staged batch",start,len(batch),flush=True)
    audit["changed_body_candidates_inactive"] = sorted(set(changed_scope)-home.keys())
    audit["changed_body_candidates_measured"] = sorted(set(changed_scope)&home.keys())
    # Re-screen changed poses with the full predecessor inventory as fallback.
    updated_scopes = select(staged | home)
    new_unbound = {n for names in updated_scopes.values() for n in names} - home.keys()
    assert not new_unbound, sorted(new_unbound)
    for n,r in prior["home"].items():
        assert home[n] == r, (n, home[n], r)
    assert parked == prior["parked_anchor"]
    staged_delta = {n: changed({n:staged[n]},{n:home[n]})[n]
                    for n in sorted(home.keys() & staged.keys()) if "center_of_mass" in staged[n] and changed({n:staged[n]},{n:home[n]})}
    # Readback uses the literal saved operator controls. Left Hand unlock is a
    # retained helical hardware action in v95; the current archive has no left lock knob.
    probe_names = {PITCH, CORE, CAP, KEY, SCREW, CLAMP, LOCK, ANCHOR}
    steps = []
    with Session("handl-operator", source=open_projection("handl-operator",probe_names)) as sc:
        inspected(sc)
        settings(sc,mount_settings())
        prior_rows = dump(sc,sorted(probe_names))
        assert prior_rows == {n:home[n] for n in probe_names}
        initial = prior_rows
        for name,reset,value,mover,expected in CONTROLS:
            settings(sc,{name:value})
            current = dump(sc,sorted(probe_names))
            actual = changed(prior_rows,current)
            assert set(actual) == {mover} and max(abs(x-y) for x,y in zip(actual[mover],expected)) < 2e-7, (name,actual)
            steps.append({"parameter":name,"value":value,"home_value":reset,"mover":mover,
                          "expected_mm":expected,"measured_mm":actual[mover],
                          "at_endpoint":current[mover]})
            prior_rows = current
        for i, (name,reset,_,mover,_) in reversed(list(enumerate(CONTROLS))):
            settings(sc,{name:reset})
            actual = dump(sc,sorted(probe_names))
            expected = initial | {step["mover"]:step["at_endpoint"] for step in steps[:i]}
            assert actual == expected,(name,mover)
            steps[i]["exact_native_inverse"] = True
    arm_park = park_readback(document,home)
    write(WORK/"native.json",{"archive_sha256":ARCHIVE_SHA,"mode":MODE,"stage":mount_settings(),
          "predecessor_audit":audit,"historical_corridor_candidates":scopes,"current_corridor_candidates":updated_scopes,"home":home,
          "parked_anchor":parked,"registered_occurrences":bound,"predecessor_center_deltas_mm":staged_delta,
          "native_transfer_errors":export_errors,"operator_readback":steps,"arm_park":arm_park,
          "left_hand_lock_has_native_parameter":any(p["name"]=="LeftHandLockBackoff" for p in document["params"])})
    print("Native staged export and inverse measured",flush=True)


if __name__ == "__main__":
    main()
