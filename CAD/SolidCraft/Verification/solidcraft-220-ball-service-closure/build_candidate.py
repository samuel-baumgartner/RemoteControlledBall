"""Install the qualified anchor and switch edits as native features."""
from pathlib import Path
import sys

from native_geometry import Session, inspected, metrics, projection, settings
from integrate import WORK, archive, digest, doc, move, read, write

ANCHOR = "HandLAnchorScrew001"
CURVE = "HandL anchor socket cutter"
CAP = "HandL anchor reduced-head diameter gauge"
CONTROL = "HandLAnchorRelease"
ANCHOR_IDS = tuple(range(43000,43005))
WS_TARGETS = (("InstalledPiece221",1239,1237,33.),("InstalledPiece215",1236,1234,-33.))
WS_IDS = tuple(range(43005,43009))


def design_trial(source, output):
    donor = WORK / "socket-tool.sc"
    with Session("socket-cutter-import") as sc:
        sc.execute("file.insert_step", path=str(WORK / "HandLAnchorSocketTool.step"),
                   name=CURVE, flatten=True, link=False, reader="solidcraft")
        created, = inspected(sc)["bodies"]
        if created != CURVE:
            sc.execute("body.rename", body=created, name=CURVE)
        assert metrics(sc,[CURVE])[CURVE]["closed"]
        sc.save(donor)

    data = doc(source)
    tool, = [r for r in doc(donor)["features"] if r["type"] == "import"]
    radius = {
        "id":43000, "type":"cylinder", "name":CAP, "body_names":[CAP],
        "component":541, "base":[-56.75,-1.2,36.], "axis":[0.,1.,0.], "radius":"HandLAnchorHeadRadius",
        "height":"11.26", "operation":"new_body", "param_names":["d94000","d94001"],
        "suppressed": False,
    }
    trim = dict(id=43001, type="combine", name="HandL anchor | turn head to Ø4.96 mm",
                operation="intersect", target=ANCHOR, tools=[CAP], keep_tools=False, suppressed=False)
    cutter = {**tool,"id":43002,"component":541,"name":CURVE,"body_names":[CURVE]}
    socket = dict(id=43003, type="combine", name="HandL anchor | cut the 2 mm AF drive socket",
                  operation="cut",target=ANCHOR,tools=[CURVE],keep_tools=False,suppressed=False)
    withdraw = move(43004, "HandL anchor | supported indexed positive-Y release", [ANCHOR],
                    ["0",f"{CONTROL} * 30 mm","0"])
    withdraw["suppressed"] = True
    i = next(i for i, r in enumerate(data["features"]) if r["id"] == 42005)
    data["features"][i+1:i+1] = [radius,trim,cutter,socket,withdraw]
    data["params"].extend([
        {"name":"HandLAnchorHeadRadius","expr":"2.48 mm","unit":"mm","model":False,
         "comment":"Reduced M3 head radius. Retains Y10.00 head face and original shank."},
        {"name":CONTROL,"expr":"0","unit":"","model":False,
         "comment":"Indexed service only. Use after the local supported preparation. 1 = +Y30 mm sign and tool travel."},
    ])
    data["favorites"].append(CONTROL)
    table = data["configs"]
    table["columns"].append({"suppress":43004})
    for row in table["rows"]:
        row["cells"].append("true" if row["name"]=="Operating" else "false")
    for i, (target, ident, component, x) in enumerate(WS_TARGETS):
        cut_id = 43005 + 2*i
        name = f"WS | {target} nominal guided stroke"
        cylinder = dict(
            id=cut_id, type="cylinder", name=name, body_names=[name],
            component=component, base=[x,28.5,23.54], axis=[0.,0.,1.], radius="1.67",
            height="1.92", operation="new_body",
            param_names=[f"d{94024+2*i}",f"d{94025+2*i}"], suppressed=False)
        subtraction = dict(id=cut_id+1, type="combine", name=f"WS | {target} 6 mm switch plunger pocket",
                           operation="cut", target=target, tools=[name], keep_tools=False, suppressed=False)
        pos = next(j for j,r in enumerate(data["features"]) if r["id"]==ident)
        data["features"][pos+1:pos+1] = [cylinder,subtraction]
    data["next_id"] = 43009
    save_data = data["metadata"].setdefault("com.rcball.integration",{})
    save_data["left_anchor_service"] = (
        "Reduced Ø4.96 × 1.99 mm head and 2 mm AF × 1.02 mm socket at the original underhead seat. "
        "HandLAnchorRelease is an indexed local withdrawal from the stock axis. The HandL journal and belt gate remains open.")
    save_data["ws_switch_model"] = (
        "Generic 6 mm tactile switch with nominal Ø3.34 mm internal plunger travel void. "
        "Externally unchanged housing, leads, keeper and signed ±90° actuator with 0.39 mm strike.")
    archive(output,data,[source,donor])


def map_delta(source, candidate, target, anchor_landed):
    original = read(Path(source).parents[1] / "source-map.json")
    current = doc(candidate)
    earlier = doc(source)
    before = {r["id"]:r for r in earlier["features"]}
    after = {r["id"]:r for r in current["features"]}
    assert all(after[k] == row for k,row in before.items())
    assert set(after)-set(before) == set(WS_IDS) | (set(ANCHOR_IDS) if anchor_landed else set())
    changed_fields = sorted(k for k in current.keys() | earlier.keys() if current.get(k)!=earlier.get(k))
    assert changed_fields == (["configs","favorites","features","metadata","next_id","params"] if anchor_landed else [])
    for name in ("components","occurrences"):
        assert current[name] == earlier[name]
    if anchor_landed:
        assert current["configs"]["columns"][:-1] == earlier["configs"]["columns"]
        for new,old in zip(current["configs"]["rows"],earlier["configs"]["rows"],strict=True):
            assert {**new, "cells":new["cells"][:-1]} == old
    else:
        assert current["configs"] == earlier["configs"]
    original["integrated_source_sha256"] = digest(source)
    original["selected_candidate_sha256"] = digest(candidate)
    original["single_nominal_pcb_directive"] = "33 × 18 mm, all three internal rows; no spacer and no additional full model"
    original["delta"] = {
        "added_feature_ids":sorted(set(after)-set(before)),
        "modified_source_feature_ids":[],
        "root_document_changed_fields":changed_fields,
        "preserved_source_feature_count":len(before),
        "retained_motion_table_rows":[r["name"] for r in current["configs"]["rows"]],
        "left_anchor_target_feature_id":543,
        "left_anchor_released_locally":anchor_landed,
        "WS_housing_nominal_guide_features":list(WS_IDS),
        "WS_housing_original_feature_ids":[row[1] for row in WS_TARGETS],
        "continuous_connected_Mini560":False,
    }
    if anchor_landed:
        original["suppress_in_operating"].append("HandL anchor | supported indexed positive-Y release")
        original["left_anchor"] += list(ANCHOR_IDS)
        original["service_parameter_names"].append(CONTROL)
    write(target,original)


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "build":
        design_trial(*(Path(x) for x in args))
    elif mode == "map":
        map_delta(*(Path(x) for x in args[:3]), args[3]=="true")
    else:
        raise SystemExit(f"Unknown mode {mode}")
