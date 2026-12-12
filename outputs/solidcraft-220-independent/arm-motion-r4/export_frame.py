"""Evaluate the complete source chassis feature chain in its own native session."""
from pathlib import Path
import sys

from native_run import collect, inspect, take
from project import build
from stage import OUT, write
from studio import Session


def main(scratch):
    frame = "ConnectedTrialFrame"
    source = scratch / "native-frame.sc"
    projection = build(scratch / "arm-r4-full.sc", source, [frame])
    with Session(source, scratch / "frame-session.json") as session:
        session.execute("config.activate", row="Operating")
        inventory = inspect(session)
        if frame not in inventory["bodies"] or inventory["errors"]:
            raise RuntimeError(f"Frame recompute failed: {inventory}")
        report = {"projection": projection, "inventory": inventory,
                  "operating_metrics": take(session, [frame])}
        collect(session, scratch, [frame], "frame", report, receipt=OUT / "frame-native.json")
        write(OUT / "frame-native.json", report)
        print(report["exports"], flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
