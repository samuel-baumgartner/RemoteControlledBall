"""Acceptance checks for deterministic evidence and reproducible measured stops."""
from pathlib import Path
import sys

from merge import OWN, WORK, digest, doc, read
from native_proof import EXT, MODEL


def rebuild():
    paths = (MODEL, EXT, OWN / "Ø220-Combined-V5-STAGED-H.sc")
    for sealed in paths:
        regenerated = WORK / "rebuilt" / sealed.name
        assert doc(regenerated) == doc(sealed), sealed.name
    print("Rebuilt all three complete native documents with matching embedded-operand IDs.")


def native():
    original = read(WORK / "operating-V4.json")["scopes"]
    merged = read(WORK / "operating-V5.json")["scopes"]
    hits = {}
    for row in original.values():
        assert row["restored"]
        for frame in row["poses"]:
            for group in frame["pairs"].values():
                for r in group["overlaps"]:
                    hits[(frame["angle_deg"], frozenset((r["a"], r["b"])))] = r["volume_mm3"]
    expected = (
        (33.75, "InstalledPiece325", "ConnectedTrialFrame", 55.089815),
        (45, "InstalledPiece325", "ConnectedTrialFrame", 12.491798),
        (33.75, "InstalledPiece325", "InstalledV79V78BatterySaddle", 6.539092),
        (-33.75, "InstalledPiece325", "InstalledV79V78BatterySaddle", 6.539092),
        (33.75, "InstalledPiece325", "BatteryMountScrew", .066614),
        (90, "InstalledPiece327", "InstalledPiece181", 5.837884),
        (-90, "InstalledPiece327", "InstalledPiece181", 8.234836),
    )
    assert all(abs(hits[(angle, frozenset((a, b)))] - volume) < .00001
               for angle, a, b, volume in expected)
    assert all(row["restored"] and not any(f["positive_overlap_count"] for f in row["poses"])
               for row in merged.values())
    assert read(WORK / "closed-body-inventory.json")["measured_closed_count"] == 546
    assert len(read(WORK / "pitch-binding.json")["native_mixed_witnesses"]) == 4
    assert len(read(WORK / "ws-certificate-binding.json")["gear_sectors"]) == 30
    assert all(r["masked_parse_stdout"] for r in read(WORK / "standalone-scenes.json").values())
    assert len(read(WORK / "installed-delta-parity.json")["differences"]) == 3
    assert read(WORK / "battery-native-interfaces.json")["restored"]
    assert read(WORK / "exterior-escort-native.json")["restored"]
    assert read(WORK / "stage-e-native.json")["restored"]
    print("Seven positive V4 WS witnesses, clear V5 counterparts, 546 native bodies and Stage E stop replayed.")


def operating():
    ws = read(WORK / "continuous-WS.json")
    assert not ws["unavailable_wire_transfers"]
    assert len(ws["padded_wire_pairs"]) == 504
    assert len(ws["retained_dock_pairs"]) == 99
    assert len(ws["intervals"]) == 97
    assert set(ws["both_shells_full_roll"]) == {"InstalledPiece291", "InstalledPiece292"}
    assert all(r["certified"] for r in ws["intervals"].values())
    assert all(r["certified"] for r in ws["padded_wire_pairs"].values())
    assert all(r["certified"] for r in ws["retained_dock_pairs"].values())
    assert all(r["certified"] for rows in ws["both_shells_full_roll"].values() for r in rows.values())
    assert read(WORK / "full-frame-thrust.json")["certified"]
    fixed = read(WORK / "fixed-wire-peers.json")
    assert len(fixed) == 168 and all(r["certified"] for r in fixed.values())
    assert all(r["certified"] for rows in read(WORK / "pitch-changed-peers.json").values()
               for r in rows.values())
    for i in (0, 15, 29):
        gear = read(WORK / f"gear-planar-{i:02}.json")
        assert gear["certified"] and len(gear["tooth_intervals"]) == 128
    print("Full-angle intervals, both shell bounds, 504 padded wire pairs and native-bound tooth sectors replayed.")


def gear():
    rows = [read(WORK / f"gear-planar-{i:02}.json") for i in range(30)]
    assert all(r["certified"] and not r["unresolved_intervals"] for r in rows)
    assert sum(len(r["tooth_intervals"]) for r in rows) == 3840
    print("All 3,840 exact tooth cells passed on the actual V5 gear exports.")


def flex():
    rows = [read(WORK / f"flex-changed-{i:02}.json") for i in range(20)]
    assert all(r["accepted"] and not r["unresolved_or_positive"] for r in rows)
    assert read(WORK / "flex-all-delta-bounds.json")["minimum_added_material_gap_mm"] > 0
    print("Twenty full changed-peer flex spans passed on the actual V5 stock.")


def service():
    stage_e = read(WORK / "stage-e-native.json")
    assert stage_e["restored"]
    assert any(abs(r["volume_mm3"] - 45.339531) < .002
               for f in stage_e["poses"] if f["label"] == "E counterfactual drop 3mm"
               for r in f["clearance"]["overlaps"])
    assert read(WORK / "shield2-continuous-stow.json")["minimum_escort_vs_stowed_shield2_axis_gap_mm"] > 0
    assert read(WORK / "flex-all-delta-bounds.json")["minimum_added_material_gap_mm"] > 0
    d = read(WORK / "D-affected-escort.json")
    assert not d["invalid_exchange_operands"]
    assert all(r["certified"] for k, r in d["escorted_payload"].items() if k.startswith("Pack "))
    assert d["saddle_frame_release_contact"]["certified"]
    assert all(r["certified"] for r in d["screw_backoff"].values())
    assert read(WORK / "G-continuous.json")["exact_registration_sweep"]["certified"]
    for n in ("G-tray-and-board", "H-staged-native", "H-staged-native-shells"):
        assert read(WORK / (n + ".json"))["staged_restored"]
    h = read(WORK / "H-continuous.json")
    assert not h["invalid_exchange_operands"]
    assert all(r["certified"] for r in h["clamp_backoff"].values())
    assert all(r["certified"] or h["exact_contact_sweeps"][k]["certified"]
               for k, r in h["packet_withdrawal"].items())
    assert any(r.get("common_mm3", 0) > 13.12 for r in h["fork_lift"].values())
    print("Reproduced staged service intervals, reverse states and retained Stage E and fork witness conditions.")


if __name__ == "__main__":
    {"rebuild": rebuild, "native": native, "operating": operating, "service": service, "gear": gear, "flex": flex}[sys.argv[1]]()
