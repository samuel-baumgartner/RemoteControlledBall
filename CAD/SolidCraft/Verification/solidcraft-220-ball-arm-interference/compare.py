"""Compare the independent scratch replay with the sealed evidence."""
from math import isclose
import sys

from assemble import FIT, OWN, expected_files
sys.path.insert(0,str(FIT))
from current import WORK, read
from geometry_check import Part, bounds, volume

sys.path.insert(0,str(OWN.parent/"solidcraft-220-ball-dual-path"))
from receipt_check import compare

for name in sorted(expected_files()):
    compare(read(OWN/"receipts"/name),read(WORK/name),name)

expected={"BatteryMountScrew","CNCShield2MountScrew"}
suffixes=("-scratch-pilot-removed.brep","-bad-depth-common.brep")
names={n+s for n in expected for s in suffixes}
assert {p.name for p in (WORK/"trial-geometry").glob("*.brep")}==names
for name in sorted(names):
    a,b = (Part.read(str(p)) for p in (FIT/"geometry"/name,WORK/"trial-geometry"/name))
    assert a.isValid() and b.isValid() and len(a.Solids)==len(b.Solids),name
    assert isclose(volume(a),volume(b),abs_tol=8e-7,rel_tol=2e-9),name
    compare([list(x) for x in bounds(a)],[list(x) for x in bounds(b)],name)
print(f"Matched {len(expected_files())} focused receipts and {len(names)} scratch pilot BREP files.")
