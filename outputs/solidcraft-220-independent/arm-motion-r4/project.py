"""Keep evaluated source geometry and service configuration for a named audit scope."""
from copy import deepcopy
import json
from zipfile import ZIP_DEFLATED, ZipFile

from stage import document, digest
from kinematics import CASES, FOREARMS, LINKS, SHELLS, WATCH

CORE = {*CASES.values(), *LINKS.values(), *FOREARMS.values(), *SHELLS,
        "AxialRightBayFrame", "MainStator", "WSSun122", "InstalledPiece326", "InstalledPiece181",
        "InstalledPiece001", "InstalledPiece048", "InstalledPiece119",
        "InstalledPiece147", "InstalledPiece169", "InstalledPiece045", "InstalledPiece128",
        "InstalledPiece021", "InstalledPiece126", "InstalledPiece134", "InstalledPiece158", "InstalledPiece171"}
PEERS = (WATCH - {"ConnectedTrialFrame"}) | CORE


def build(source, target, names):
    with ZipFile(source) as archive:
        doc = document(archive)
        required = set(names)
        selected = set()
        for f in reversed(doc["features"]):
            if f["type"] == "combine" and f["target"] in required:
                required.update(f["tools"])
                selected.add(f["id"])
        selected |= {f["id"] for f in doc["features"] if set(f.get("body_names",[])) & required}
        sketches = {f["sketch"] for f in doc["features"] if f["id"] in selected and isinstance(f.get("sketch"),int)}
        selected |= sketches
        keeps = []
        for f in doc["features"]:
            if f["type"] == "move":
                subjects = [n for n in f["bodies"] if n in required]
                if subjects:
                    keeps.append({**f, "bodies": subjects})
            elif f["id"] in selected:
                keeps.append(f)
        doc["features"] = keeps
        # Preserve all component/occurrence records so legacy parent links
        # resolve exactly as in the full archive, including empty groups.
        doc["visibility"]["hidden_bodies"] = sorted(required & set(doc["visibility"]["hidden_bodies"]))
        doc["visibility"]["hidden_sketches"] = sorted(sketches)
        tab = doc["configs"]
        ids = {f["id"] for f in keeps}
        indexes = [i for i,c in enumerate(tab["columns"]) if "suppress" not in c or c["suppress"] in ids]
        tab["columns"] = [tab["columns"][i] for i in indexes]
        for row in tab["rows"]:
            row["cells"] = [row["cells"][i] for i in indexes]
        used = sorted({v for f in keeps for k,v in f.items() if k.endswith("_blob") and v})
        with ZipFile(target, "w", ZIP_DEFLATED, compresslevel=2) as projected:
            projected.writestr("container.json", archive.read("container.json"))
            projected.writestr("document.json", json.dumps(doc,ensure_ascii=False,separators=(",", ":")))
            for name in used:
                projected.writestr(name, archive.read(name))
    return {"sha256": digest(target), "source_sha256":digest(source), "selected_body_names":sorted(names),
            "retained_feature_count":len(keeps), "retained_blobs":len(used)}
