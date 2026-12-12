"""Run the scoped HandL order measurements against the pinned staging."""
from pathlib import Path
import sys

from exact_geometry import (Part, WORK, bind, common, digest, extent, qualified,
                            read, save, volume, write)
from operators import retained_operator
from scope import ARCHIVE, ARCHIVE_SHA, CAP, CORE, IDENTITIES, PITCH


def main(destination, operator_only=False):
    native = read(WORK/"native.json")
    assert native["archive_sha256"] == digest(ARCHIVE) == ARCHIVE_SHA
    geometry = destination/"geometry"
    receipts = destination/"receipts"
    geometry.mkdir(parents=True,exist_ok=True)
    receipts.mkdir(parents=True,exist_ok=True)
    shapes, binding, source = bind(native)
    print("Bound exact shapes",len(shapes),"unqualified",sorted(binding.keys()-shapes.keys()),flush=True)
    for name in IDENTITIES:
        row = binding[name]
        assert row["method"]=="native staged STEP to OCCT", (name,row)
        original = source[name]
        original_measure = qualified(original,native["home"][name],name)
        joined = common(original,shapes[name])
        same = abs(volume(original)-volume(joined)), abs(volume(shapes[name])-volume(joined))
        assert max(same)<.002, (name,same)
        row["embedded_world_correspondence"] = {
            "original":original_measure, "absolute_symmetric_residuals_mm3":same}
        row["preserved_exact_original"] = save(shapes[name],geometry/f"{name}-native-stage.brep")
    write(receipts/"HandL-exact-binding.json",{"archive_sha256":ARCHIVE_SHA, "transfers":binding,
            "source_ids":native["registered_occurrences"]})
    print("Measuring retained operator motions",flush=True)
    report, post_operators = retained_operator(shapes,native,geometry)
    write(receipts/"HandL-operator-sweeps.json",report)
    if not operator_only:
        from release_trials import run
        run(shapes,post_operators,native,geometry,receipts)


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--operator-only" in sys.argv)
