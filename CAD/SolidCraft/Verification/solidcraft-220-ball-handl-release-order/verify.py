"""Validate artifact references, source IDs and replayed measurements."""
from hashlib import file_digest
from json import loads
from math import isclose
from pathlib import Path
import sys

from scope import ARCHIVE, ARCHIVE_SHA, IDENTITIES, MANIFEST_SHA, SUPPORTED

RECEIPTS = ("HandL-native-stage.json", "HandL-exact-binding.json", "HandL-operator-sweeps.json",
            "HandL-precursor-trials.json", "HandL-lower-retention.json", "HandL-order-controls.json")


def read(path):
    return loads(path.read_text())


def sha(path):
    with path.open("rb") as file:
        return file_digest(file,"sha256").hexdigest()


def witness_paths(value):
    if isinstance(value,dict):
        for key,entry in value.items():
            if key=="file":
                assert isinstance(entry,str) and Path(entry).name==entry and entry.endswith(".brep"), entry
                yield entry
            else:
                yield from witness_paths(entry)
    elif isinstance(value,list):
        for item in value:
            yield from witness_paths(item)


def compare(a, b, path):
    if isinstance(a,dict):
        assert isinstance(b,dict) and a.keys()==b.keys(),(path,a.keys() ^ b.keys())
        for k,v in a.items():
            compare(v,b[k],f"{path}.{k}")
    elif isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b,strict=True)):
            compare(x,y,f"{path}[{i}]")
    elif isinstance(a,float):
        assert isinstance(b,(int,float)) and isclose(a,b,rel_tol=2e-7,abs_tol=2e-6),(path,a,b)
    else:
        assert a==b,(path,a,b)


def validate(dest):
    actual = {name:read(dest/"receipts"/name) for name in RECEIPTS}
    native, binding, operators, precursor, support, controls = actual.values()
    assert native["archive_sha256"] == binding["archive_sha256"] == ARCHIVE_SHA
    assert native["native_transfer_errors"] == {}
    assert all(s["exact_native_inverse"] for s in native["operator_readback"])
    assert native["arm_park"]["inverse_exact"]
    assert {len(s["members"]) for s in native["arm_park"]["moved_membership"].values()} == {100}
    assert [s["parameter"] for s in native["operator_readback"]] == [
        "LeftCouplingBackoff","LeftKeyOut","LeftPitchBackoff","LeftPitchOut","LeftHandOut"]
    for n,ids in IDENTITIES.items():
        source = binding["source_ids"][n]
        assert tuple(source[k] for k in ("component","occurrence","feature"))==ids,(n,source)
        bound = binding["transfers"][n]
        assert bound["geometry"]["closed"] and bound["geometry"]["valid"]
        assert bound["method"]=="native staged STEP to OCCT"
        assert max(bound["embedded_world_correspondence"]["absolute_symmetric_residuals_mm3"]) < .002
    assert len(controls["source_matched_prior_stops"]) == 7
    assert max(r["absolute_error_mm3"] for r in controls["source_matched_prior_stops"].values())<.003
    assert not any((controls["qualified_complete_release"],controls["released_peers_deleted"],
                    support["qualified_support_capture"]))
    assert support["trim_mm"]>.057 and support["near_reaction_land_removed_mm3"] < 2e-7
    assert all(row["same_pose_set_reverse"] for row in operators["sequence"] if "covers" in row)
    assert len(precursor["split_screw_nominal_seat_release"]) == len(precursor["cap_screw_release"]) == 2
    required = set(witness_paths(actual))
    listed = {p.name for p in (dest/"geometry").glob("*.brep")}
    assert required <= listed, sorted(required-listed)
    return actual


def main(dest, replay=None):
    assert sha(ARCHIVE)==ARCHIVE_SHA
    assert sha(SUPPORTED/"SHA256SUMS")==MANIFEST_SHA
    sealed = validate(dest)
    ledger = read(dest/"proof-ledger.json")
    assert ledger["source_archive_sha256"]==ARCHIVE_SHA and ledger["source_manifest_sha256"]==MANIFEST_SHA
    assert ledger["disposition"]=="evidence only" and ledger["qualified_complete_release"] is False
    assert ledger["receipt_sha256"] == {name:sha(dest/"receipts"/name) for name in RECEIPTS}
    assert not any(dest.rglob("*.sc"))
    if replay is not None:
        compare(sealed,validate(replay),"receipts")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
