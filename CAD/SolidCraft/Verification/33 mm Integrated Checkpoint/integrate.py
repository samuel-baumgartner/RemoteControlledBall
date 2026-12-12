"""Combine the hash-bound native deltas without rebuilding their source operands."""
from copy import deepcopy
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

OWN = Path(__file__).resolve().parent
OUT = OWN.parent
WORK = Path(os.environ["SC_RUNTIME"])
BASE = OUT / "solidcraft-220-v6-combined-service/Ø220-Combined-V6-REVIEW.sc"
BAY = OUT / "solidcraft-220-close-loaded-right-bay/Ø220-Loaded-Right-Bay-TRIAL.sc"
HAND = OUT / "solidcraft-220-close-hand-operation"
INDEX = HAND / "Ø220-V6-Hand-INDEXED.sc"
OPER = HAND / "Ø220-V6-Hand-OPERATING.sc"
MINI = OUT / "solidcraft-220-close-mini560-service"
CORE = OUT / "solidcraft-220-combined-v2-review"
DRIVES = ("ShellRoll", "HandLInput", "HandRInput", "SideLInput", "SideRInput",
          "PitchLInput", "PitchRInput", "WS")
BELTS = {"HandL": (564, 20027, 42000, 42001),
         "HandR": (278, 20028, 42002, 42003)}
BOARD_LENGTH = "Mini560PCBLength"
SPACER = "Mini560 29 mm captive spacer"
MODES = ("Operating", "Service", "Operating 29 mm", "Service 29 mm",
         "Service with tilted pack", "Service with tilted pack 29 mm")
# The source endpoint uses a +0.39 mm stroke. The lead-in starts before
# the free-height positive witness and retains the original signed WS range.
SWITCH_LAW = ("min(0.39 mm, max(0 mm, "
              "(0.02 + ({angle} / 1 deg - 89.296875) * 0.5262222222222222) * 1 mm))")


def digest(path):
    with Path(path).open("rb") as fp:
        return file_digest(fp, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, data):
    path = Path(path)
    temp = path.with_suffix(path.suffix + ".writing")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    temp.replace(path)


def doc(path):
    with ZipFile(path) as z:
        return json.loads(z.read("document.json"))


def index(d, field, key="id"):
    return {row[key]: row for row in d[field]}


def archive(path, d, sources):
    from contextlib import ExitStack
    path = Path(path)
    temp = path.with_suffix(".writing")
    with ExitStack() as stack:
        files = {
            name: z for src in sources
            for z in [stack.enter_context(ZipFile(src))]
            for name in z.namelist() if name.startswith("blobs/")
        }
        with ZipFile(temp, "w") as z:
            def put(name, data):
                z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=2)
            put("container.json", b'{"format":"solidcraft-container/1"}')
            put("document.json", json.dumps(d, ensure_ascii=False, separators=(",", ":")))
            refs = {v for f in d["features"] for k, v in f.items() if k.endswith("_blob") and v}
            for name in sorted(refs):
                data = files[name].read(name)
                assert sha256(data).hexdigest() == Path(name).stem
                put(name, data)
    temp.replace(path)


def move(ident, name, names, xyz):
    return dict(id=ident, type="move", name=name, bodies=list(names), translate=xyz,
                angle="0", origin=[0,0,0], rotate_axis=[1.,0.,0.],
                param_names=[f"d{91000 + 4 * (ident - 42000) + j}" for j in range(4)],
                suppressed=False)


def build(destination, source_map):
    base, result = doc(BASE), deepcopy(doc(BAY))
    indexed, operating = doc(INDEX), doc(OPER)
    recipe = read(BAY.parent / "merge-recipe.json")
    hand_map = read(HAND / "source-id-map.json")
    mini = read(MINI / "source-id-patch-map.json")
    m33, m29 = mini["33"], mini["29"]
    assert recipe["source_archive_sha256"] == hand_map["source_sha256"] == digest(BASE)
    assert recipe["candidate_archive_sha256"] == digest(BAY)
    assert m33["reference_archive_sha256"] == m29["reference_archive_sha256"] == digest(BASE)
    for width in (33, 29):
        assert mini[str(width)]["scope_sha256"] == digest(
            MINI / f"Ø220-V6-Mini560-{width}-Service-SCOPE.sc")
    fi, fo, fb, fa = (index(d,"features") for d in (indexed,operating,base,result))
    assert fa[290] == fb[290]
    hand_trim = {20025: 42004, 20026: 42005}
    for field, old, new in (("components",20023,42006),("occurrences",20024,42007)):
        row = deepcopy(index(indexed,field)[old])
        row["id"] = new
        if field == "occurrences":
            row["component"] = 42006
        result[field].append(row)
    result["next_component_color_index"] = max(indexed["next_component_color_index"],
                                                result["next_component_color_index"])
    old_belt_ids = {item[0]: tag for tag,item in BELTS.items()}
    plated = []
    switches = []
    suppressed_in_service = []
    suppressed_in_operating = []
    feature_mapping = {}
    for row in result["features"]:
        ident = row["id"]
        if ident == 290:
            row = fi[ident]
        if ident == 543:
            plated.append(row)
            plated += [{**fi[old],"id":new,**({"component":42006} if old==20025 else {})}
                       for old,new in hand_trim.items()]
            continue
        if ident in old_belt_ids:
            tag = old_belt_ids[ident]
            stock_id, sketch_id, new_sketch, new_belt = BELTS[tag]
            assert row == fb[stock_id] == fi[stock_id]
            physical_name, = row["body_names"]
            circulating = physical_name + " circulating"
            shape = {**fo[sketch_id], "id":new_sketch}
            drive = {**fo[stock_id], "id":new_belt, "sketch":new_sketch,
                     "body_names":[circulating]}
            stock = {**row, "suppressed":True}
            plated += [stock,shape,drive]
            suppressed_in_operating.append(stock["name"])
            suppressed_in_service.extend([shape["name"],drive["name"]])
            result["appearances"]["bodies"][circulating] = result["appearances"]["bodies"][physical_name]
            feature_mapping[tag] = {"indexed_feature":stock_id,"indexed_body":physical_name,
                 "operating_source_feature":stock_id,"operating_feature":new_belt,"operating_body":circulating,
                 "operating_source_sketch":sketch_id,"operating_sketch":new_sketch,"component":drive["component"]}
            continue
        if ident == 1672:
            assert row == fi[ident]
            row = {**row,"suppressed":True}
            suppressed_in_operating.append(row["name"])
        if ident in m33["remove_feature_ids"]:
            continue
        if ident == 1446:
            [pcb] = m33["replace_features_at_original_station"]
            assert pcb["id"] == ident
            row = {**pcb,"length":BOARD_LENGTH}
        if SWITCH_LAW and ident == 1497:
            for i,(body,sign) in enumerate((("SwitchPlunger",-1),("SwitchPlunger001",1))):
                stroke = SWITCH_LAW.format(angle=f"({sign} * WS)")
                switches.append(move(42020+i,f"WS | drive {body} along the original Z stroke",
                                     [body],["0","0",stroke]))
            plated.extend(switches)
        plated.append(row)
    result["features"] = plated
    cid, = m33["remove_component_ids"]
    result["components"] = [r for r in result["components"] if r["id"] != cid]
    result["occurrences"] = [r for r in result["occurrences"] if r["component"] != cid]
    small = [row for row in m29["append_features_in_order"] if row.get("body_names") == [SPACER]]
    [spacer] = small
    spare = {**spacer, "id":42008,"suppressed":True,"param_names":["d90997","d90998","d90999"]}
    small_only = [spare["name"]]
    output_window_names = []
    for row in m33["append_features_in_order"]:
        ident = row["id"]
        if ident == 31801:
            row = {**row,"length":BOARD_LENGTH}
        if ident in (31806,31807,31808,31809):
            output_window_names += row["body_names"]
        if ident == 31810:
            for nominal, p33, p29 in zip(output_window_names,
                 (x for x in m33["append_features_in_order"] if x["id"] in (31806,31807,31808,31809)),
                 (x for x in m29["append_features_in_order"] if x["id"] in (31806,31807,31808,31809)), strict=True):
                assert p33["name"] == p29["name"] == nominal
                assert abs(p33["corner"][0] - p29["corner"][0] - 4) < 1e-12
                assert p33["corner"][1:] == p29["corner"][1:]
            result["features"].append(move(42009, "Mini560 | register output access with PCB length",
                                    output_window_names,[f"{BOARD_LENGTH} - 33 mm","0","0"]))
        result["features"].append(row)
        if ident == 31810:
            result["features"].append(spare)
        if ident in (1689,1690):
            spacer_move = move(42010 + (ident - 1689),row["name"] + " | 29 mm spacer",
                               [SPACER],row["translate"])
            spacer_move["suppressed"] = True
            result["features"].append(spacer_move)
            small_only.append(spacer_move["name"])
    orig_params = index(result,"params","name")
    for f in DRIVES:
        assert orig_params[f] == index(base,"params","name")[f]
    result["params"] += [row for row in operating["params"] if row["name"] not in orig_params]
    result["params"] = [r for r in result["params"] if r["name"] not in m33["remove_parameters"]]
    result["params"].extend(m33["append_parameters"])
    result["params"].append({"name":BOARD_LENGTH,"expr":"33 mm","unit":"mm","model":False,
                             "comment":"Mini560 | nominal outline, common input edge. Select a 29 mm row for the spacer."})
    result["favorites"] = list(dict.fromkeys([
        *DRIVES, *result["favorites"], *operating["favorites"],
        *(p["name"] for p in m33["append_parameters"]), BOARD_LENGTH]))
    result["favorites"] = [n for n in result["favorites"] if n not in m33["remove_parameters"]]
    result["appearances"]["bodies"].update(m33["changed_appearances"])
    show = set(index(result,"features")[1689]["bodies"]) | {SPACER}
    result["visibility"]["hidden_bodies"] = sorted(set(result["visibility"]["hidden_bodies"])-show)
    from pack_routes import TILTED, apply as apply_pack_routes
    pack_routes = apply_pack_routes(result)
    result["visibility"]["hidden_sketches"] = sorted(
        set(result["visibility"]["hidden_sketches"]) | {r[2] for r in BELTS.values()})
    result["name"] = "Ø220 Ball"
    result["next_id"] = 43000
    result["metadata"]["com.rcball.integration"] = {
        "state":"Unreleased CAD checkpoint", "drive_controls":DRIVES,
        "stage_G":"Conditional. The wire split represents a release interface requiring hardware; preserve cable continuity in the installed state.",
        "stage_H":"Place the external fork after G clears the converter. The fork and screws start parked.",
        "mini560":"33 mm nominal from photograph-derived drawing; 29 mm variant uses a captive spacer. Verify PCB and polarity in hardware.",
    }
    for field in ("features","components","occurrences","params"):
        assert len(index(result, field, "name" if field=="params" else "id")) == len(result[field]), field
    archive(destination, result, [BASE,BAY,INDEX,OPER,TILTED])
    write(source_map, {
        "checkpoint_structural_bytes":digest(destination),
        "sources":{str(p.relative_to(OUT)):digest(p) for p in (BASE,BAY,INDEX,OPER)},
        "mechanical_authority":"Stable V6 records with sealed right-bay native changes as the merge base.",
        "hand_belts":feature_mapping, "left_frame":290, "left_anchor":[543,42004,42005],
        "right_jaw":[206,20023,20024], "loaded_bay_terminal":1673,
        "mini560":{"board":1446,"component_envelope":31801,"new_output_window_placement":42009,
                   "29_mm_spacer":42008,"stage_G":[1688,1689,1690],"parked_H":[31856,31857]},
        "switch_trial_features":switches,
        "pack_routes":pack_routes,
        "drives": DRIVES, "service_parameter_names":[p["name"] for p in result["params"] if
                       p["name"] in result["favorites"] and p["name"] not in DRIVES],
        "suppress_in_service":suppressed_in_service,
        "suppress_in_operating":suppressed_in_operating, "suppress_in_33_mm":small_only,
    })


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
