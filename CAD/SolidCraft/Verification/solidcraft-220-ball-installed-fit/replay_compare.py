"""Compare clean generated pair statuses, receipts, and exact geometry witnesses."""
from math import isclose
from pathlib import Path
import sys

from census import rows_gz
from current import OWN, WORK, digest, read
from geometry_check import Part, bounds, volume

sys.path.insert(0,str(OWN.parent/"solidcraft-220-ball-dual-path"))
from receipt_check import compare


def check(generated):
    for name in ("proof-ledger.json","source-map.json"):
        compare(read(OWN/name),read(generated/name),name)
    sealed=rows_gz(OWN/"pair-status.tsv.gz")
    current=rows_gz(generated/"pair-status.tsv.gz")
    assert len(sealed)==len(current)
    number="gap_floor_mm_or_overlap_mm3"
    for a,b in zip(sealed,current,strict=True):
        assert a.keys()==b.keys() and all(a[k]==b[k] for k in a.keys()-{number}), (a,b)
        if a[number] and b[number]:
            assert isclose(float(a[number]),float(b[number]),rel_tol=2e-9,abs_tol=8e-7),(a,b)
        else:
            assert a[number]==b[number],(a,b)
    directory=generated/"receipts"
    ignored={"baseline-replay-exit.json","completed-clean-replay.json"}
    expected={p.name for p in (OWN/"receipts").glob("*.json")}-ignored
    produced={p.name for p in directory.glob("*.json")}
    assert expected==produced,(expected-produced,produced-expected)
    for name in sorted(produced):
        compare(read(OWN/"receipts"/name),read(directory/name),name)
    names=lambda p: {q.name for q in (p/"geometry").glob("*.brep")}
    assert names(OWN)==names(generated)
    for name in sorted(names(OWN)):
        paths=[p/"geometry"/name for p in (OWN,generated)]
        if digest(paths[0])==digest(paths[1]):
            continue
        a,b=(Part.read(str(p)) for p in paths)
        assert a.isValid() and b.isValid() and len(a.Solids)==len(b.Solids),name
        assert isclose(volume(a),volume(b),abs_tol=8e-7,rel_tol=2e-9),name
        compare([list(x) for x in bounds(a)], [list(x) for x in bounds(b)], name)
    print(f"Matched {len(sealed)} census rows, {len(produced)} audit receipts and "
          f"{len(names(OWN))} exact BREP files.",flush=True)


if __name__=="__main__":
    check(Path(sys.argv[1]))
