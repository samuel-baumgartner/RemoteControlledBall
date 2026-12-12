"""Compare sealed exact results and enforce the preserved unresolved gates."""
from pathlib import Path
import sys

from native_geometry import HERE
from integrate import read, digest

EXACT = (
    "HandL-anchor-clearance.json", "HandL-grounding-topology.json", "HandL-supported-packet.json",
    "Mini560-short-exits.json", "native-modes.json", "native-anchor-exact.json",
    "WS-switch-guides.json", "stage-controls.json", "full-standalone.json",
    "HandL-keyed-bridge-trial.json", "Mini560-B-reserve-installed.json", "Mini560-B-reserve-trial.json",
)


def trim(data):
    if isinstance(data, dict):
        return {k:trim(v) for k,v in data.items() if k not in ("ms","duration_ms")}
    if isinstance(data, list):
        return [trim(r) for r in data]
    return data


def verify(work):
    owned = HERE/"receipts"
    candidate = HERE/"internal/Ø220-Ball.sc"
    pending = {}
    for name in EXACT:
        fresh = read(work/name)
        sealed = read(owned/name)
        assert fresh == sealed, name
        pending[name] = fresh
    for name in ("service-G.json","service-H.json","selected-service-positive-controls.json"):
        fresh = read(work/name)
        sealed = read(owned/name)
        assert trim(fresh) == trim(sealed), name
        assert fresh["archive_sha256"] == digest(candidate)
        pending[name] = fresh
    assert read(work/"source-map.json")==read(HERE/"source-map.json")
    assert pending["full-standalone.json"]["live_bodies"]==563
    assert pending["native-modes.json"]["exact_default_return"]
    assert all(r["exact_mode_return"] for r in pending["native-modes.json"]["modes"].values())
    assert all(r["cradle_endpoint_solid_overlap_mm3"] < 2e-8
               and r["full_linear_stroke_and_reverse_guard_mm"]>.01999
               for r in pending["WS-switch-guides.json"]["pairs"].values())
    assert pending["HandL-anchor-clearance.json"]["reversible_local_release_pass"]
    assert pending["HandL-grounding-topology.json"]["fixed_frame_linking_curve"]["absolute_linking_number"] == 1
    assert pending["HandL-supported-packet.json"]["qualified_complete_release"] is False
    assert pending["HandL-keyed-bridge-trial.json"]["alternate_fixed_frame_link"]["absolute_linking_number"] == 1
    assert pending["Mini560-B-reserve-trial.json"]["stow_shell_cover_pass"]
    parked = next(r for r in pending["Mini560-short-exits.json"]["parks"] if r["park_xyz_mm"]==[0,50.2,10])
    assert parked["wires"]["B"]["R8_signed_jacket_deficit_mm"]>3.48
    for stage in "GH":
        data = pending[f"service-{stage}.json"]
        assert data["restored_neutral_native_measurements"]
        assert all(r["native_measurements_exact"] for r in data["restore"])
        assert not any(pair.get("kernel_unresolved") or pair["native"].get("unchecked")
                       or pair["native"].get("overlaps")
                       for step in data["steps"] for pair in step["exact_near_endpoints"].get("exact",[]))
    assert pending["selected-service-positive-controls.json"]["blocked_pose_inhibited"]
    print("Reproduced three editable rows, exact HandL and Mini560 witnesses, both WS guides, and native G–H reversal.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
