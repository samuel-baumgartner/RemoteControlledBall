"""Read the same wires in Operating, exposed G entry and the prepared neutral."""
from context import (BASE, SOURCE, WORK, MODE, MOUNTS, SHELL, TRAY, WIRE, Session, digest,
                     dump, doc, inspected, projection, settings, staged_plan, write)

def main():
    inventory = set((*WIRE, *TRAY, *SHELL, *MOUNTS))
    scope = projection(SOURCE, "handoff", inventory, keep_table=True)
    entry, steps, _ = staged_plan()["G"]
    target = WORK / "handoff"
    target.mkdir()
    stationary = (*WIRE, *TRAY)
    with Session("handoff", source=scope) as sc:
        inspected(sc)
        home = dump(sc, sorted(inventory))
        assert len(home) == len(inventory)
        sc.execute("config.activate", row=MODE)
        settings(sc, entry)
        exposed = dump(sc, sorted(inventory))
        preparation = []
        assert all(exposed[n] == home[n] for n in stationary)
        for step in steps[:5]:
            settings(sc, step["controls"])
            now = dump(sc, sorted(inventory))
            assert all(now[n] == exposed[n] for n in (*stationary, *SHELL))
            preparation.append({"label": step["label"], "controls": step["controls"],
                                "mounts": {n: now[n] for n in MOUNTS}})
        settings(sc, {"ConverterJacketDiameter": "3.7 mm"})
        padded_names = (*WIRE, *(n for n in TRAY if "jacket" in n))
        padded = dump(sc, padded_names)
        for name in padded_names:
            sc.execute("file.export", path=str(target / f"{name}.step"), bodies=[name])
        settings(sc, {"ConverterJacketDiameter": "3.2 mm"})
        assert dump(sc, sorted(inventory)) == now
        for name in sorted(n for n in TRAY if "pad exit" in n):
            sc.execute("file.export", path=str(target / f"{name}.step"), bodies=[name])
        defaults = {k: v["expr"] for k, v in
                    {v["name"]: v for v in doc(SOURCE)["params"]}.items()}
        reset_keys = set(entry) | {k for step in steps[:5] for k in step["controls"]}
        settings(sc, {k: defaults[k] for k in sorted(reset_keys)})
        sc.execute("config.activate", row="Operating")
        assert dump(sc, sorted(inventory)) == home
    write(WORK / "handoff-native.json", {"archive_sha256": digest(SOURCE),
          "operating": home, "exposed": exposed, "prepared": now,
          "stationary_through_preparation": sorted(stationary), "preparation": preparation,
          "padded_prepared": padded, "exact_operating_return": True})
    print("Native stock route unchanged from Operating through exposed neutral and five mount transactions.", flush=True)

if __name__ == "__main__":
    main()
