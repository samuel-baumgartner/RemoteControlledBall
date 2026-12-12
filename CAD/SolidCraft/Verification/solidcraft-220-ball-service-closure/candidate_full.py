"""Open the complete standalone candidate and verify its initial inventory."""
from pathlib import Path
import sys

from build_candidate import ANCHOR, WS_TARGETS
from native_geometry import Session, inspected, metrics
from integrate import WORK, digest, read, write

ANCHORS_AND_HOUSINGS = [ANCHOR,*(n for n,*_ in WS_TARGETS)]


def verify(candidate, scoped, destination):
    expected = read(scoped)["modes"]["Operating"]
    local = WORK/"full-standalone-candidate.sc"
    local.symlink_to(candidate.resolve())
    with Session("full-standalone-candidate-readback",source=local) as sc:
        result = inspected(sc)
        names = set(result["bodies"])
        assert len(names)==563
        assert not {"HandLPart010","HandRPart010"} & names
        assert set(expected["active_belts"].values()) <= names
        assert metrics(sc,ANCHORS_AND_HOUSINGS) == {
            ANCHOR:expected["seated_anchor"], **expected["switch_housings"]}
        assert not any("29 mm captive spacer" in n for n in names)
        readback = metrics(sc,["StepdownStock","StepdownOpenTray","AxialRightBayFrame","WSServiceFork",
                               "InstalledPiece291","InstalledPiece292"])
    write(destination,{"archive_sha256":digest(candidate),"live_bodies":len(names),
                       "configuration":"Operating","installed_belts":expected["active_belts"],
                       "scope_to_full_candidate_hardware_measurements_exact":True,
                       "peer_readback":readback})


if __name__ == "__main__":
    verify(*(Path(s) for s in sys.argv[1:]))
