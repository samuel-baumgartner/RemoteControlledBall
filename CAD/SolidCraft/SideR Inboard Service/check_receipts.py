"""Fail replay if a required geometric result is missing or changes classification."""
import json
from pathlib import Path
import sys

work, mode = Path(sys.argv[1]),sys.argv[2]


def load(name):
    return json.loads((work/(name+".json")).read_text())


if mode=="core":
    q=load("qualification")
    assert q["connected_right_frame"]["valid"] and q["connected_right_frame"]["solids"]==1
    assert max(q["native_frame_comparison_mm3"])<.003
    assert abs(q["stator_lobe_failure_control_preserved_mm3"]-201.771)<.002
    assert q["gear_axial_release_vs_retained_rotor_cylinder_mm3"]<=.000002
    assert q["cap_axial_release_vs_retained_pinion"]["status"]=="clear"
    assert q["new_web_vs_V2_shell_keepout_mm3"]<=.000002
    assert load("edit-reopen-restore")["restored_exact_native_metrics"]
    assert load("trial-readback")["restored_equal"]
    assert load("tool-reactions")["cradle"]["reactions"]["vertical"]["common_mm3"]>0
    assert any(abs(r["common_mm3"].get("AxialRightBayFrame × SideRStator",0)-201.771)<.002 for r in load("probe-bay"))
    assert any(abs(r["common_mm3"].get("SideRStator × AxialRightBayFrame",0)-201.771)<.002 for r in load("probe-case"))
    inboard=load("inboard-native-readback")
    assert inboard["restored_exact_native_metrics"]
    proof=load("inboard-qualification")
    assert max(proof["native_portable_common_difference_mm3"])<.003
    assert proof["bench_unchanged_drive_peers"]["all_axis_separated"]
    assert proof["pinion_D_clock_positive_control_mm3"]>.01
elif mode=="service":
    members=load("keeper-staging")["members"]
    assert len(members)==10
    assert all(r["guaranteed_complete"] and r.get("external_cradle",{}).get("status","clear")=="clear" for r in members)
    assert len(load("stock-tools"))==2
    work=load("inboard-service")
    assert len(work["legs"])==26 and all(r["guaranteed_complete"] for r in work["legs"])
    assert work["same_reverse_configuration_set"]
    assert all(p["status"]=="clear" for p in work["relative_axial_socket_clearance"].values())
    assert min(p["minimum_cover_gap_mm"] for p in load("downstream-V5-delta-bounds")["stages"].values()) > .002
    for name in ("F-v5-steck","G-v5-converter","H-v5-WS"):
        case=load(name)
        assert case["fully_restored_neutral_pose"] and len(case["evaluated_poses"])==9,name
        assert not any(p["exact_contacts"].get(k) for p in case["evaluated_poses"]
                       for k in ("overlaps","unchecked","error","truncated")),name
print(f"Replayed {mode} results match their documented proof scope.")
