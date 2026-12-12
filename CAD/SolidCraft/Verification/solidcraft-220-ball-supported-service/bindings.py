"""Bind inherited qualification to the byte-identical native archive and sealed receipts."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

OWN=Path(__file__).resolve().parent
STOCK=OWN.parent/"solidcraft-220-ball-removable-supports"
FIT=OWN.parent/"solidcraft-220-ball-installed-fit"
ARM=OWN.parent/"solidcraft-220-ball-arm-interference"


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def main(target):
    source=sha(OWN/"internal/Ø220-Ball.sc")
    baseline_exit=FIT/"receipts/baseline-replay-exit.json"
    baseline=read(baseline_exit)
    assert source==baseline["baseline_sha256"] and baseline["exit_status"]==0
    assert sha(STOCK/"SHA256SUMS")==baseline["baseline_manifest_sha256"]
    assert sha(FIT/"receipts/baseline-replay.log")==baseline["worker_log_sha256"]
    for key,sub in (("reused_receipt_sha256","receipts"),("reused_brep_sha256","geometry")):
        for name,digest in baseline[key].items():
            assert sha(STOCK/sub/name)==digest,name
    audits={}
    for dir in (STOCK,FIT,ARM):
        assert source==sha(dir/"internal/Ø220-Ball.sc")
        run=baseline_exit if dir==STOCK else dir/"receipts/completed-clean-replay.json"
        status=read(run)
        assert status["exit_status"]==0
        if dir!=STOCK:
            assert source==status["archive_sha256"]
            assert sha(dir/"receipts/clean-replay.log")==status["log_sha256"]
        audits[dir.name]={"model_sha256":source,"manifest_sha256":sha(dir/"SHA256SUMS"),
                          "successful_clean_replay_receipt_sha256":sha(run)}
    data={"archive_sha256":source,"inherited_seals":audits,
          "receipt_reuse":"All inherited native archive bytes match. Baseline clean receipts and exact BREP are bound to recorded per-file SHA-256 values.",
          "applied_native_service_changes":[]}
    if target is not None:
        target.write_text(json.dumps(data,indent=2)+"\n")
    print("Matched three archives and durable successful replay receipts.")


if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else None)
