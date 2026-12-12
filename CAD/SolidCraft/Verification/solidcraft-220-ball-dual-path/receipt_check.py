"""Compare replay receipts with sealed results, allowing kernel rounding only."""
from math import isclose
from pathlib import Path
import json
import sys

IGNORE = {"ms","duration_ms"}


def compare(a,b,location):
    if isinstance(a,dict) and isinstance(b,dict):
        assert a.keys()-IGNORE == b.keys()-IGNORE, location
        for key in sorted(a.keys()-IGNORE):
            compare(a[key],b[key],f"{location}.{key}")
    elif isinstance(a,list) and isinstance(b,list):
        assert len(a)==len(b), location
        for i,(x,y) in enumerate(zip(a,b,strict=True)):
            compare(x,y,f"{location}[{i}]")
    elif isinstance(a,(float,int)) and not isinstance(a,bool) and isinstance(b,(float,int)) and not isinstance(b,bool):
        if isinstance(a,int) and isinstance(b,int):
            assert a==b,(location,a,b)
        else:
            assert isclose(a,b,abs_tol=8e-7,rel_tol=2e-9),(location,a,b)
    else:
        assert a==b,(location,a,b)


def verify(sealed, replay):
    for current in sorted(replay.rglob("*.json")):
        reference=sealed/current.name
        assert reference.is_file(),current
        compare(json.loads(reference.read_text()),json.loads(current.read_text()),current.name)
        print("Matched",current.name,flush=True)


if __name__=="__main__":
    verify(*(Path(p) for p in sys.argv[1:]))
