"""Compare generated new and native receipts and exact replay evidence."""
from math import isclose
from pathlib import Path
import sys

from lane_family import OWN
from exact_left import Part, bounds, volume
from integrate import digest, read
from receipt_check import compare

REFERENCES=OWN.parent/"solidcraft-220-ball-removable-supports/receipts"
NATIVE=("native-modes.json","full-standalone.json","service-G.json","service-H.json")
NEW=("bindings.json","Mini560-lanes.json","Mini560-lanes-exact.json",
     "Mini560-continuous.json","Mini560-park-support.json","HandL-packet.json",
     "HandL-native-operands.json")


def main(generated, collection):
    for name in NATIVE:
        new=read(generated/name)
        compare(read(REFERENCES/name),new,name)
        if name in ("service-G.json","service-H.json"):
            assert new["restored_neutral_native_measurements"]
            assert all(s["native_measurements_exact"] for s in new["restore"])
        if name=="native-modes.json":
            assert new["exact_default_return"]
            assert set(new["modes"])=={"Operating","Service","Service with tilted pack"}
            assert all(len(row["signed_control_trials"])==2 and row["exact_mode_return"]
                       for row in new["modes"].values())
        print("Matched sealed native",name,flush=True)
    controls=read(OWN/"receipts/witness-controls.json")
    mini=read(generated/"Mini560-lanes-exact.json")["station_results"]
    for i,(old,new) in enumerate(zip(controls["Mini560_released_before_section_03_baseline_stations"],
                                    mini[:7],strict=True)):
        compare(old["translation_mm"],new["translation_mm"],f"independent Mini560 pose {i}")
        for field in ("positive_common","untransferred_near"):
            compare(old[field],new[field],f"independent Mini560 pose {i} {field}")
        a,b=(x["between_variable_lanes"] for x in (old,new))
        compare(a["positive_common"],b["positive_common"],f"independent Mini560 pose {i} paired common")
        # The longer minimum tangent run changes the inactive solve by a
        # few micrometres at some knots. Compare within 0.004 mm transfer fidelity.
        assert abs(a["min_gap_or_bound_mm"]-b["min_gap_or_bound_mm"])<.004, i
    hand=read(generated/"HandL-packet.json")
    compare(controls["HandL_four_crossings_mm3"],hand["guarded_four_crossings"]["volume_mm3"],
            "independent four-crossing occupancy")
    saved=controls["HandL_stock_lower_first_step"]
    actual=hand["trials"][0]["stations"][0]
    compare(saved["translation_mm"],actual["translation_mm"],"independent HandL station")
    for name,value in saved["paired_volumes_mm3"].items():
        compare(value,actual["positives"][name]["volume_mm3"],name)
    print("Matched seven independent Mini560 stations and three HandL source/stop controls.",flush=True)
    if collection=="yes" or not all((OWN/"receipts"/name).is_file() for name in NEW):
        return
    for name in (*NATIVE,*NEW):
        compare(read(OWN/"receipts"/name),read(generated/name),name)
        print("Matched new replay",name,flush=True)
    new=sorted((generated/"geometry").glob("*.brep"))
    reference=sorted((OWN/"geometry").glob("*.brep"))
    assert [p.name for p in new]==[p.name for p in reference]
    for old,fresh in zip(reference,new,strict=True):
        if digest(old)==digest(fresh):
            continue
        a,b=(Part.read(str(path)) for path in (old,fresh))
        assert a.isValid() and b.isValid() and len(a.Solids)==len(b.Solids),old.name
        assert isclose(volume(a),volume(b),rel_tol=2e-9,abs_tol=8e-7),old.name
        assert all(abs(x-y)<8e-7 for u,v in zip(bounds(a),bounds(b),strict=True)
                   for x,y in zip(u,v,strict=True)),old.name
    print("Matched",len(reference),"BREP operands and witnesses.",flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]),sys.argv[2])
