"""Apply arm clearance edits to the pinned R4 preview or full R5 checkpoint."""
import argparse
from copy import deepcopy
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

PREVIEW_SHA = "87cb9ebcbaa3578e2210e9b773673413b1fc6b509305188d97d632347dc865cd"
FULL_SHA = "007b2cc4285d3c40ad3285cc1f8765b468482d9c884ff3dc4610a00e063170e4"
SHELL = "InstalledPiece292"
TOOL = "RightPoleShoulderClearanceTool"
FOREARM = "7d261fb96fad88845e2fc166e62d807fdc8369e64fbd91a1ef64a5f292314947"
SHELL_BLOB = "567470bb8f0913ff0c14e8432e80ff73feae637bb4fd1846e10a7b2ebb11db95"
ARM_STOCK = {
    963: "c22467544f7af089d47e4436012ae026efe4acfdc77e9bcdf949f0d7d5f54b59",
    1035: "056738b27c9bed83811cc428e639c66fa4c7873a075dc71acdcd78c78cdac26d",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def model(archive):
    return json.loads(archive.read("document.json"))


def payload_for(feature, payload, blobs):
    manifold, = re.findall(rb"#(\d+)\s*=\s*MANIFOLD_SOLID_BREP\(", payload)
    blob = f"blobs/{sha256(payload).hexdigest()}.step"
    component, = feature["components"]
    if component["bodies"] != [0] or len(component["items"]) != 1:
        raise ValueError(f"Unexpected imported component mapping: {feature['name']}")
    feature["step_blob"] = blob
    component["items"] = [int(manifold)]
    blobs[blob] = payload


def guard_drives(doc):
    side = {f"Side{s}Input": f"Side{s}Effective" for s in "LR"}
    pitch = {f"Pitch{s}Input": f"Pitch{s}Effective" for s in "LR"}
    fold = {f"Hand{s}Input": f"Hand{s}Effective" for s in "LR"}
    replacements = side | pitch | fold
    names = {p["name"] for p in doc["params"]}
    if not replacements.keys() <= names or names & set(replacements.values()):
        raise ValueError("Unexpected set of arm drive definitions")
    pattern = re.compile(r"\b(?:" + "|".join(replacements) + r")\b")

    def convert(expression):
        return pattern.sub(lambda m: replacements[m.group()], expression)

    for param in doc["params"]:
        param["expr"] = convert(param["expr"])
    for feature in doc["features"]:
        if feature["type"] == "move":
            feature["angle"] = convert(feature.get("angle", "0"))
            feature["translate"] = [convert(t) for t in feature["translate"]]
    new = []
    for s in "LR":
        shoulder = f"arm_angle_{s.lower()}"
        effective = (
            (f"Side{s}Effective", f"max(-210 deg, min(210 deg, Side{s}Input))",
             "Guarded shoulder diagnostic range is -30 to +30 physical degrees."),
            (f"Pitch{s}Effective", f"max(({shoulder} - 50 deg * 47 / 42) * 91 / 83, min({shoulder} * 91 / 83, Pitch{s}Input))",
             "Hold physical elbow pitch between 0 and 50 degrees, including shoulder coupling."),
            (f"Hand{s}Effective", f"max({shoulder} - 24.5 deg, min({shoulder} + 24.5 deg, Hand{s}Input))",
             "Hold physical forearm fold between -35 and +35 degrees, including shoulder coupling."),
        )
        new.extend({"name": name, "expr": expr, "unit": "deg", "model": False, "comment": comment}
                   for name, expr, comment in effective)
    doc["params"].extend(new)
    return {p["name"]: p["expr"] for p in new}


def add_pole_relief(doc, source_feature, cutter, blobs):
    component_id, occurrence_id, import_id, cut_id = range(doc["next_id"], doc["next_id"]+4)
    doc["next_id"] += 4
    color = doc["next_component_color_index"]
    doc["next_component_color_index"] += 1
    copy = deepcopy(source_feature)
    copy.update(id=import_id, component=component_id, name=TOOL, body_names=[TOOL], file=TOOL+".step")
    payload_for(copy, cutter, blobs)
    doc["components"].append({"id": component_id, "identification_color_index": color, "name": TOOL, "parent": 0})
    owner, = [o for o in doc["occurrences"] if o["component"] == source_feature["component"]]
    occurrence = {**owner, "id": occurrence_id, "component": component_id, "name": TOOL+":1"}
    doc["occurrences"].append(occurrence)
    operation = {"id": cut_id, "name": "Right pole relief for shoulder travel", "type": "combine",
                 "operation": "cut", "target": SHELL, "tools": [TOOL],
                 "keep_tools": False, "suppressed": False}
    shell_position = doc["features"].index(source_feature)
    doc["features"][shell_position+1:shell_position+1] = [copy, operation]
    return [import_id, cut_id]


def patch(source, preview, parts, output):
    source_sha = digest(source)
    if source_sha not in (PREVIEW_SHA, FULL_SHA) or digest(preview) != PREVIEW_SHA:
        raise ValueError("Input does not match the pinned R4 preview or R5 full checkpoint")
    full = source_sha == FULL_SHA
    blobs = {}
    with ZipFile(source) as archive, ZipFile(preview) as r4:
        doc = model(archive)
        origin = model(r4)
        by_id = {f["id"]: f for f in doc["features"]}
        audited = {f["id"]: f for f in origin["features"]}
        for index in (756,1251,963,1035):
            current, original = by_id[index], audited[index]
            if current["body_names"] != original["body_names"] or current["components"][0]["transform"] != original["components"][0]["transform"]:
                raise ValueError(f"Unexpected import placement for {current['name']}")
        if sha256(archive.read(by_id[756]["step_blob"])).hexdigest() != FOREARM or sha256(archive.read(by_id[1251]["step_blob"])).hexdigest() != SHELL_BLOB:
            raise ValueError("Expected the original forearm and shell geometry")
        if full:
            for index, expected in ARM_STOCK.items():
                if sha256(archive.read(by_id[index]["step_blob"])).hexdigest() != expected:
                    raise ValueError(f"The full assembly's case changed: {index}")
                payload_for(by_id[index], r4.read(audited[index]["step_blob"]), blobs)
        payload_for(by_id[756], (parts/"RightForearm.step").read_bytes(), blobs)
        added = add_pole_relief(doc, by_id[1251], (parts/"RightPoleCutter.step").read_bytes(), blobs)
        limits = guard_drives(doc)
        # Avoid carrying stale evaluated data from the pre-edit model.
        with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=2) as target:
            target.writestr("document.json", json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
            used = {f.get("step_blob") for f in doc["features"]}
            for member in archive.namelist():
                if member == "document.json" or member.startswith(("cache/", "preview/")) or member in blobs:
                    continue
                if member.startswith("blobs/") and member.endswith(".step") and member not in used:
                    continue
                with archive.open(member) as original, target.open(member,"w") as copy:
                    shutil.copyfileobj(original, copy)
            for member, payload in blobs.items():
                target.writestr(member, payload)
    return {"source_sha256":source_sha,"output_sha256":digest(output),"full_checkpoint":full,
            "replacement_imports": [756,963,1035] if full else [756],
            "original_shell_blob_preserved": SHELL_BLOB,
            "pole_relief_feature_ids": added, "guarded_drives": limits}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("preview", type=Path)
    parser.add_argument("parts", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(patch(args.source,args.preview,args.parts,args.output),indent=2))
