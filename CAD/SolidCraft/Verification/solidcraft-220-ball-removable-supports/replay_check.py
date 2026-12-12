"""Compare each sealed structured receipt and exact BREP against clean replay."""
from math import isclose
from pathlib import Path
import sys

from hand_exit import OWN, Part, bounds, volume
sys.path.insert(0,str(OWN.parent/"solidcraft-220-ball-dual-path"))
from receipt_check import compare
from integrate import digest, read

RECEIPTS = (
    "native-anchor.json", "native-modes.json", "full-standalone.json",
    "service-G.json", "service-H.json", "HandL-axial-release.json",
    "Mini560-short-park.json", "installed-witnesses.json",
)


def run(own, scratch):
    expected={p.name for p in (own/"receipts").glob("*.json")}
    generated={p.name for p in scratch.glob("*.json")}
    assert expected==generated==set(RECEIPTS),(expected,generated)
    for name in RECEIPTS:
        compare(read(own/"receipts"/name),read(scratch/name),name)
        print("Matched",name,flush=True)
    for name in ("G","H"):
        row=read(scratch/f"service-{name}.json")
        assert row["restored_neutral_native_measurements"]
        assert row["restore"] and all(step["native_measurements_exact"] for step in row["restore"])
    modes=read(scratch/"native-modes.json")
    assert modes["exact_default_return"]
    assert set(modes["modes"])=={"Operating","Service","Service with tilted pack"}
    assert all(len(row["signed_control_trials"])==2 and row["exact_mode_return"] for row in modes["modes"].values())
    references=sorted((own/"geometry").glob("*.brep"))
    assert references
    for source in references:
        current=scratch/"geometry"/source.name
        assert current.is_file(), source.name
        if digest(source)==digest(current):
            continue
        a,b=(Part.read(str(p)) for p in (source,current))
        assert a.isValid() and b.isValid(), source.name
        assert len(a.Solids)==len(b.Solids), source.name
        assert isclose(volume(a),volume(b),abs_tol=8e-7,rel_tol=2e-9), source.name
        assert all(abs(x-y)<8e-7 for p,q in zip(bounds(a),bounds(b),strict=True)
                   for x,y in zip(p,q,strict=True)),source.name
    print(f"Matched {len(references)} exact BREP files",flush=True)


if __name__=="__main__":
    run(*(Path(p) for p in sys.argv[1:]))
