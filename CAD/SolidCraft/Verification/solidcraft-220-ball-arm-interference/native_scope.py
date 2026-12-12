"""Export grouped exact operands and exercise the delivered configuration controls."""
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
FIT = OWN.parent / "solidcraft-220-ball-installed-fit"
sys.path.insert(0, str(FIT))
from current import (CONTROLS, WORK, Session, digest, doc, dump, inspected, law,
                     mode_doc, projection, read, settings, write)
from export_operands import export

MODEL = OWN / "internal/Ø220-Ball.sc"
STATIC = {"InstalledPiece002", "InstalledPiece015", "InstalledPiece189", "InstalledPiece198",
          "InstalledPiece027", "InstalledPiece165", "InstalledPiece115", "InstalledPiece140"}
MERGE = OWN.parent / "solidcraft-220-v5-main-hand-side-motion/source-merge-map.json"


def case_names():
    plan = read(FIT / "receipts/positive-poses-plan.json")
    inventory = read(FIT / "receipts/current-inventory.json")["bodies"]
    operating = {key: row for key, row in plan.items()
                 if all(inventory[n]["role"] == "installed" for n in row["pair"])}
    assert len(operating) == 11 and len(plan) == 13
    bolts = read(MERGE)["all_body_recipes"]
    extra = {n for n, b in bolts.items() if b.get("label", "").startswith(
        ("Cord_shaft_bearing_", "Cord_root_steel_shaft_")) and n in inventory}
    return STATIC | extra | {n for row in operating.values() for n in row["pair"]}


def reopen():
    assert digest(MODEL) == digest(FIT / "internal/Ø220-Ball.sc")
    rows = [r["name"] for r in doc(MODEL)["configs"]["rows"]]
    selected = case_names()
    with Session("delivered-archive-reopen", source=MODEL) as sc:
        home = inspected(sc)
        inventory = read(FIT / "receipts/current-inventory.json")["bodies"]
        assert set(home["bodies"]) == set(inventory)
        base = dump(sc, sorted(selected))
    # Exercise every saved row with the affected assembly ancestry and
    # operating/bench belt controls present in the native projection.
    raw = doc(MODEL)
    belt_names = {n for f in raw["features"] for n in f.get("body_names", [])
                  if "Belt" in n and ("Hand" in n or "Indexed" in n)}
    belt_names |= {"SwitchPlunger","SwitchPlunger001","InstalledPiece291","InstalledPiece292"}
    selected |= belt_names
    src = projection(MODEL, "scoped-configurations", selected, keep_table=True)
    configurations = {}
    with Session("scoped-configurations", source=src) as sc:
        neutral = dump(sc, sorted(inspected(sc)["bodies"]))
        signed = (19,-17,13,-27,21,-31,33,67)
        changed = []
        for sign in (1,-1):
            settings(sc, {n:f"{sign*v} deg" for n,v in zip(CONTROLS,signed,strict=True)})
            changed.append(dump(sc, sorted(inspected(sc)["bodies"])))
        assert neutral != changed[0] != changed[1]
        settings(sc, {n:"0 deg" for n in CONTROLS})
        assert dump(sc, sorted(inspected(sc)["bodies"])) == neutral
        for row in rows:
            sc.execute("config.activate", row=row)
            names = sorted(inspected(sc)["bodies"])
            configurations[row] = {"native": dump(sc, names), "table": sc.execute("config.table")}
        sc.execute("config.activate", row="Operating")
        assert dump(sc, sorted(inspected(sc)["bodies"])) == neutral
        assert all(neutral[n] == base[n] for n in base)
    write(WORK / "native-restore.json", {
        "archive_sha256": digest(MODEL), "full_operating_count": len(home["bodies"]),
        "full_open_operating_bindings": sorted(base),
        "projected_signed_drives_exercised": list(CONTROLS), "projected_exact_neutral_return": True,
        "projected_exact_operating_return": True, "configurations": configurations,
    })


if __name__ == "__main__":
    if sys.argv[1] == "export":
        names = case_names()
        export("arm-neutral", names)
        native = read(WORK / "arm-neutral.json")["home"]
        for path in sorted(FIT.glob("receipts/[gm]*-??.json")):
            archive = read(path)["home"]
            for n in names & archive.keys():
                assert native[n] == archive[n], (path, n)
    elif sys.argv[1] == "reopen":
        reopen()
