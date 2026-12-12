"""Cross-check the exact native final STEP against the independent OCCT anchor construction."""
from pathlib import Path
import sys

from exact_left import ANCHOR, LeftShapes, Part, bounds, check, moved, volume
from integrate import WORK, digest, write


def confirm(candidate, baseline, output):
    exported = WORK / "final-anchor-seated.step"
    current = Part.read(str(exported))
    target = Part.read(str(WORK/"HandLAnchorReducedSocket.step"))
    assert current.isClosed() and current.isValid() and len(current.Solids)==1
    assert target.isClosed() and target.isValid() and len(target.Solids)==1
    diff = [volume(a.cut(b)) for a,b in ((current,target),(target,current))]
    assert max(diff) < .002, diff
    old = LeftShapes(baseline)[ANCHOR]
    outside = volume(current.cut(old))
    assert outside < .002, outside
    write(output, {"archive_sha256":digest(candidate),
                   "native_export_bounds_mm":bounds(current),
                   "native_export_volume_mm3":volume(current),
                   "native_to_analytic_mm3":diff[0],"analytic_to_native_mm3":diff[1],
                   "changed_shape_outside_sealed_operating_anchor_mm3":outside,
                   "previous_operating_obstruction_cover": "The new solid is contained within the old axial and operating cover. The proof retains the old conservative 0.0654 mm full-phase installed belt gap.",
                   "basis":"Native saved candidate STEP versus exact reduced-head and socket construction."})


if __name__=="__main__":
    confirm(*(Path(s) for s in sys.argv[1:]))
