"""Verify replay coverage and key geometric witnesses."""
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])

def read(name):
    return json.loads((root/(name+".json")).read_text())

config=read("configuration-reopen")
assert config["exact_operating_return"] and len(config["mode_results"])==3
for phase in (*"ABCDEFGH","bay"):
    replay=read("service-"+phase)
    assert replay["restored_neutral_native_measurements"]
    assert all(r["native_measurements_exact"] for r in replay["restore"])
journal=read("left-hand-occt")["attempts"][0]
assert abs(journal["peers"]["ConnectedTrialFrame"]["overlap_mm3"]-51.021243)<.002
assert abs(journal["peers"]["HandLPart010"]["overlap_mm3"]-32.608559)<.002
fixed=read("native-fixed")["pairs"]
assert len(fixed)==11 and all(any(x["native"]["overlaps"] for x in r["candidate"]["exact"]) for r in fixed)
for name,rows in read("native-switch")["switches"].items():
    assert rows[-1]["neutral_restored_exactly"] and len(rows)==17
    witnesses=[x for r in rows if r.get("positive_control_stroke_suppressed")
                for v in r["exact"]["exact"] for x in v["native"]["overlaps"]]
    assert len(witnesses)==2 and abs(witnesses[-1]["volume_mm3"]-3.335665)<.002
    rho=read("ws-continuous-strike")["continuous"][name]
    assert len(rho["continuous_cells"])==5
    assert not rho["continuous_cells"]["cradle vs "+name]["unresolved"]
    assert any(v["unresolved"] for k,v in rho["continuous_cells"].items() if k.startswith(name))
mini=read("mini560-connected-repark")["results"]
unmoved=mini[0]["lanes"]
assert abs(unmoved["A"][-1]["shortfall_mm"]-30.085)<.002
assert abs(unmoved["B"][-1]["shortfall_mm"]-37.039)<.002
condition=read("selected-service-positive-controls")
assert condition["blocked_pose_inhibited"] and condition["neutral_restored_exactly"]
assert any(x["native"]["overlaps"] for x in condition["premature_fork_addition"]["exact"])
whole=read("whole-traversal-33-mm")
assert whole["service_open_body_count"]==563
if whole.get("native_default_restored_exactly"):
    assert len(whole["forward"])==9
    assert all(r["exact_native_match"] for r in whole["reverse"])
print("Native configuration, phased placement, restored defaults, and exact blocker receipts reproduced.")
