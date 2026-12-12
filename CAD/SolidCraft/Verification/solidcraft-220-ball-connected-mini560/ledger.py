"""Verify the evidence set and summarize the connected service scope."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

RECEIPTS = ("handoff-native.json", "handoff-exact.json", "native-replay.json", "exact-replay.json")
BASELINE_ARCHIVE = "1462ae60eb423f96fc6a63852dd8c1e8e0155b3d3254a2e20ac63f948c4fb590"
BASELINE_MANIFEST = "1bce5a012c0b72ed48ed8159120c562af599e730958752c5a45fbe2df5fac15c"
PHYSICAL_OPEN = (
    "External bench grounding, stiffness, lift, load path and retention",
    "Clearances, print tolerance, tool and recess dimensions, and guide grip",
    "Board key, pad polarity, solder strain, strain relief and any Mini560 output lead escort",
    "Battery and Steck electrical service qualification and isolation",
    "Qualified polarity-preserving disconnect for the legacy separated sequence",
    "HandL closed-belt removal and its support, tool access and preload",
)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def summarize(archive, source_map, receipts):
    native_handoff, handoff, native, exact = (read(receipts/name) for name in RECEIPTS)
    archive_sha = sha(archive)
    assert source_map["source_sha256"] == native_handoff["archive_sha256"] == handoff["archive_sha256"] == BASELINE_ARCHIVE
    assert source_map["archive_sha256"] == native["archive_sha256"] == exact["archive_sha256"] == archive_sha
    assert handoff["native_readback_sha256"] == sha(receipts/"handoff-native.json")
    assert exact["native_replay_sha256"] == sha(receipts/"native-replay.json")
    assert source_map["source_parameters_occurrences_and_configuration_cells_preserved"]
    checkpoints = list(source_map["checkpoint_rows"])
    assert list(native["checkpoints"]) == checkpoints
    assert native["whole_archive_checkpoint_rows"] == [*checkpoints,source_map["seated_row"]]
    assert list(exact["checkpoint_fidelity"]) == checkpoints[1:]
    assert native["full_operating_count"] == 563 and native["exact_operating_return"]
    assert native_handoff["exact_operating_return"]
    assert len(native["signed_drive_occurrences"]) == 16
    assert len(native["mount_preparation"]) == 5
    assert not native["off_checkpoint_edit"]["guard_applicable"]
    sweeps = exact["H_changed_peer_ramps"]
    assert native["H_ramp_operand_count"] == len(sweeps) == 32
    assert exact["H_verified_against_changed_peers"] and all(not s["stops"] for s in sweeps)
    inherited = exact["reused_route_proof"]
    assert inherited["interval_count"] == 464 and inherited["minimum_interval_lower_mm"] > 0
    return {
        "archive_sha256": archive_sha,
        "native_file": "internal/Ø220-Ball.sc",
        "baseline_archive_sha256": BASELINE_ARCHIVE,
        "baseline_manifest_sha256": BASELINE_MANIFEST,
        "solidcraft_version": "0.51.2",
        "baseline_rows": source_map["original_rows"],
        "operating_body_count": native["full_operating_count"],
        "native_checkpoints": source_map["checkpoint_rows"],
        "seated_checkpoint": source_map["seated_row"],
        "native_wire_edit_invalidates_guard": True,
        "connected_cut_lengths_mm": {side: row["cut_mm"] for side,row in handoff["lanes"].items()},
        "source_pack_leads_mm": [80.,80.],
        "guard": inherited,
        "H_native_changed_peer_sweeps": len(sweeps),
        "H_minimum_clear_lower_mm": min(row["minimum_lower_mm"] for row in sweeps),
        "premature_fork_positive_control_mm3": exact["premature_fork_tray_common_mm3"],
        "full_operating_restore_verified": True,
        "open_physical_items": list(PHYSICAL_OPEN),
        "receipt_sha256": {name:sha(receipts/name) for name in RECEIPTS},
    }


def verify(package):
    receipts = package/"receipts"
    source = package/"source-map.json"
    summary = summarize(package/"internal/Ø220-Ball.sc",read(source),receipts)
    assert summary == read(package/"proof-ledger.json")
    exit_record = read(receipts/"completed-clean-replay.json")
    assert (exit_record["host"],exit_record["mode"],exit_record["exit_status"]) == ("pop-os","--replay",0)
    assert exit_record["archive_sha256"] == summary["archive_sha256"]
    assert exit_record["verified_replay_inputs_sha256"] == sha(package/"replay-inputs.sha256")
    assert exit_record["log_sha256"] == sha(receipts/"clean-replay.log")
    assert exit_record["receipt_sha256"] == {
        **summary["receipt_sha256"],"rebuilt-source-map.json":sha(source)}
    return summary


if __name__=="__main__":
    mode,*paths = sys.argv[1:]
    package = Path(paths[0])
    if mode=="--verify":
        verify(package)
    elif mode=="--compare":
        saved = verify(package)
        fresh = Path(paths[1])
        current = summarize(fresh/"rebuilt.sc",read(fresh/"rebuilt-source-map.json"),fresh)
        for key in saved.keys()-{"receipt_sha256","H_minimum_clear_lower_mm","premature_fork_positive_control_mm3"}:
            assert current[key]==saved[key], key
        assert current["H_minimum_clear_lower_mm"] > 0
        assert current["premature_fork_positive_control_mm3"] > 300
    else:
        assert mode=="--write"
        summary = summarize(package/"internal/Ø220-Ball.sc",read(package/"source-map.json"),package/"receipts")
        (package/"proof-ledger.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
