"""Export pose-bound SolidCraft operands into the private CAD runtime."""
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
BASE = OWN.parent / "solidcraft-220-ball-service-closure"
AUDIT = OWN.parent / "solidcraft-220-close-installed-peers"
sys.path[:0] = [str(BASE), str(AUDIT)]
from native_geometry import Session, dump, geometric_gap, inspected, mount_settings, projection, settings
from integrate import WORK, digest, write, read
from core import MODEL, bindings, canonical, doc, recipe_with_occurrence

FRAME = "ConnectedTrialFrame"
HAND_WINDOW = {"bbox": {"min": [-82., -10., -10.], "max": [-32., 10., 10.]}}
INVENTORY = BASE / "receipts/source-stage-entry-inventory.json"
WITNESSES = AUDIT / "receipts/10-witnesses.json"


def hand(source):
    staged = read(INVENTORY)["staged"]
    names = sorted(n for n, r in staged.items()
                   if n != "NominalShellEnvelope" and geometric_gap(r, HAND_WINDOW) < .025)
    assert {FRAME, "HandLPart018", "HandLPart019", "HandLPart010", "HandLPart031"} <= set(names)
    execution = projection(source, "HandL-axial-release-scope", names, mode="Service with tilted pack")
    folder = WORK / "hand-transfer"
    folder.mkdir(exist_ok=True)
    with Session("HandL-axial-release-transfer", source=execution) as sc:
        inspected(sc)
        settings(sc, mount_settings() | {"HandLAnchorRelease": "1"})
        posed = dump(sc, names)
        for name in names:
            row = posed[name]
            old = staged[name]
            assert max(abs(x-y) for k in ("min","max") for x,y in
                       zip(row["bbox"][k], old["bbox"][k], strict=True)) < .004, (name,row,old)
            if "volume_mm3" in old:
                assert abs(row["volume_mm3"] - old["volume_mm3"]) < .020, (name,row,old)
            if "center_of_mass" in old:
                assert max(abs(x-y) for x,y in zip(row["center_of_mass"], old["center_of_mass"], strict=True)) < .004, name
            if name != FRAME:
                sc.execute("file.export",path=str(folder/f"{name}.step"),bodies=[name])
    write(WORK/"hand-transfer.json", {"model_sha256":digest(source), "bounds_window_mm":HAND_WINDOW["bbox"],
                  "inventory_sha256":digest(INVENTORY), "inventory_body_count":len(staged), "metrics":posed})


def padded(source):
    base=read(WORK/"transfer-bound.json")
    staged=read(WORK/"inventory.json")
    original=read(INVENTORY)["staged"]
    names={n for n in staged["staged"] if n.startswith(("Converter A section ","Converter B section "))
           or (n.startswith(("Mini560 A ","Mini560 B ")) and " jacket " in n)}
    scope=projection(source,"Mini560-padded-wires",names,mode="Service with tilted pack")
    with Session("Mini560-padded-wires",source=scope) as sc:
        inspected(sc)
        settings(sc,mount_settings())
        neutral=dump(sc,sorted(names))
        for n,r in neutral.items():
            prior=original[n]
            if n=="Converter B section 09":
                # The pinned dual-path R8 reserve extends the stock span.
                continue
            assert max(abs(x-y) for k in ("min","max") for x,y in
                       zip(r["bbox"][k],prior["bbox"][k],strict=True))<.004, n
        settings(sc,{"ConverterJacketDiameter":"3.7 mm"})
        padded_rows=dump(sc,sorted(names))
        for n in sorted(names):
            sc.execute("file.export",path=str(WORK/"stage-g"/f"{n}.step"),bodies=[n])
        settings(sc,{"ConverterJacketDiameter":"3.2 mm"})
        assert dump(sc,sorted(names))==neutral
    transfers=read(WORK/"transfer.json")
    transfers["names"]=sorted(names|set(transfers["names"]))
    base["entry"].update(padded_rows)
    staged["staged"].update(padded_rows)
    write(WORK/"transfer.json",transfers)
    write(WORK/"transfer-bound.json",base)
    write(WORK/"inventory.json",staged)
    write(WORK/"mini-padding.json",{"source_sha256":digest(source),"nominal_restored_exact":True,
                                     "padded_diameter_mm":3.7,"metrics":padded_rows})


def witnesses(source):
    old = read(WITNESSES)
    assert len(old["witnesses"]) == 13 and digest(MODEL) == old["archive_sha256"]
    d0, d1 = doc(MODEL), doc(source)
    old_live, live = bindings(d0), bindings(d1)
    receipts = {}
    names = {op["name"] for w in old["witnesses"] for op in w["operands"]}
    for w in old["witnesses"]:
        for op in w["operands"]:
            n = op["name"]
            for index in old_live, live:
                assert index[n]["id"] == op["feature_id"], n
                assert index[n].get("component") == op["component_id"], n
            old_recipe, current_recipe = (canonical(recipe_with_occurrence(d,n)) for d in (d0,d1))
            assert old_recipe == op["placed_recipe_sha256"], n
            receipts[n] = {"feature_id":op["feature_id"], "component_id":op["component_id"],
                           "original_placed_recipe_sha256":old_recipe,
                           "current_placed_recipe_sha256":current_recipe,
                           "match":old_recipe==current_recipe}
    folder = WORK/"witness-transfer"
    folder.mkdir()
    runs = {}
    for angle, selected in (
        (0., names),
        (-89.296875, {"InstalledPiece327","SwitchPlunger"}),
        (89.296875, {"InstalledPiece327","SwitchPlunger001"}),
    ):
        key = f"{angle:g}"
        scope = projection(source, "witness-"+key, selected, mode="Operating")
        with Session("installed-witness-"+key, source=scope) as sc:
            inspected(sc)
            base = dump(sc,sorted(selected))
            if angle:
                settings(sc,{"WS":f"{angle:.16g} deg"})
            rows = dump(sc, sorted(selected))
            for n in sorted(selected-{FRAME}):
                sc.execute("file.export",path=str(folder/f"{key}-{n}.step"),bodies=[n])
            if angle:
                settings(sc,{"WS":"0 deg"})
                assert dump(sc,sorted(selected)) == base
            runs[key] = {"WS_deg":angle,"zero_controls_for_other_drives":True,
                         "native_metrics":rows,"home":base,"restored_exact":True}
    write(WORK/"witness-transfer.json", {"model_sha256":digest(source), "source_witness_sha256":digest(WITNESSES),
                                               "identity":receipts,"posed":runs})


if __name__ == "__main__":
    kind, source = sys.argv[1:]
    {"hand":hand,"witnesses":witnesses,"padded":padded}[kind](Path(source))
