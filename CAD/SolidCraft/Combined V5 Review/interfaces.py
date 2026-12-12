"""Measure anchor registration and the editable exterior escort law."""
from math import dist

from merge import WORK, digest, write
from native_checks import change, grouped, open_measure
from native_proof import BATTERY, CASE, EXT, FRAME, MODEL, NUT, SADDLE, SCREW, exact
from assembly import limit, metric
from staged import D_ESCORT


def interface():
    names = (FRAME, *BATTERY)
    report = {"source_sha256": digest(MODEL)}
    with grouped(MODEL, "integrated-anchor", names) as sc:
        neutral = open_measure(sc, names)
        report["installed"] = neutral
        for key, a, peers in (
            ("left_screw_shoulder", [SCREW], [SADDLE]),
            ("left_pilot_engagement", [SCREW], [FRAME]),
            ("saddle_seating", [SADDLE], [FRAME]),
            ("right_screw_and_nut", ["BatteryMountScrew001"], [NUT, SADDLE]),
            ("pack_and_saddle", ["BatteryStock"], [SADDLE]),
        ):
            report[key] = exact(sc, a, peers)
        change(sc, {"PackScrewWithdraw": "25 mm"})
        report["released_screws_peer_crosscheck"] = exact(sc, [SCREW, "BatteryMountScrew001"],
                                                          [FRAME, SADDLE, NUT, "BatteryStock"])
        change(sc, {"PackScrewWithdraw": "0 mm"})
        assert metric(sc, names) == neutral
        report["restored"] = True
    write(WORK / "battery-native-interfaces.json", report)


def escort():
    result = {"source_sha256": digest(EXT), "restored": True, "groups": []}
    for i in range(0, len(D_ESCORT), 7):
        names = D_ESCORT[i:i + 7]
        with grouped(EXT, f"exterior-escort-{i}", names) as sc:
            parked = open_measure(sc, names)
            change(sc, {"PackEscort": "0 mm"})
            staged = metric(sc, names)
            for n in names:
                a, b = [q[n]["center_of_mass"] for q in (parked, staged)]
                assert dist((a[0], a[1], a[2]+65), b) < 2e-6, (n, a, b)
                assert abs(staged[n]["volume_mm3"] - parked[n]["volume_mm3"]) < 2e-6
            change(sc, {"PackEscort": "65 mm"})
            assert metric(sc, names) == parked
            result["groups"].append({"members": names, "axis_translation_mm": [0, 0, -65]})
    write(WORK / "exterior-escort-native.json", result)


if __name__ == "__main__":
    import sys
    limit(2350)
    {"anchor": interface, "escort": escort}[sys.argv[1]]()
