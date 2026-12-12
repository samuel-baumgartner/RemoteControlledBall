"""Confirm interference witnesses and test the right shell in SolidCraft itself."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from collision_plan import MOBILE, plan
from kinematics import CASES, LINKS, Laws
from project import build
from stage import OUT, document, write
from studio import Session

RIGHT_SHELL = "InstalledPiece292"


def run(scratch):
    model = scratch / "arm-r4-full.sc"
    with ZipFile(model) as archive:
        doc = document(archive)
    laws = Laws(doc)
    cases, _, _ = plan(doc)
    projected = scratch / "native-contacts.sc"
    keep = set(MOBILE["R"]) | {RIGHT_SHELL, CASES["L"], LINKS["L"]}
    report = {"projection": build(model, projected, keep), "witnesses": {}, "right_shell": {}}
    target = OUT / "native-contacts.json"

    def probe(session, inputs, movers, peers):
        changes = session.execute("parameters.change", changes={k: f"{v:.12g} deg" for k, v in inputs.items()})
        result = session.execute("inspect.clearance", bodies=movers, against=peers, min_volume=0.001,
                                 clearance=0.1, tolerance=0.000001)
        return {"inputs_deg": inputs, "parameter_errors": changes.get("errors", []), "clearance": result}

    with Session(projected, scratch / "contacts-session.json") as session:
        session.execute("config.activate", row="Operating")
        model_bodies = session.execute("inspect.measure", names_only=True)["bodies"]
        assert len(model_bodies) >= 6, model_bodies
        home = laws.joint_commands((0,0,0), (0,0,0))
        for label, side, control in (("L isolated side", "L", {"SideLInput": -70}),
                                      ("L negative pitch", "L", {"PitchLInput": 30}),
                                      ("R negative pitch", "R", {"PitchRInput": 30})):
            report["witnesses"][label] = probe(session, {**home, **control}, [CASES[side]], [LINKS[side]])
            write(target, report)
            print(label, report["witnesses"][label]["clearance"]["overlaps"], flush=True)
        selected = {"neutral", "mixed two-arm", "pitch fold same positive", "pitch fold opposite",
                    "pitch fold same negative", "pitch fold reverse opposite", "shoulders opposite",
                    "shoulders reverse opposite", "R physical pitch 25", "R physical pitch 50",
                    "R physical fold -35", "R physical fold +35"}
        for pose, _ in cases:
            label = pose["pose"]
            if label not in selected:
                continue
            inputs = laws.joint_commands(pose["L"], pose["R"], pose["shell_deg"], pose["ws_deg"])
            report["right_shell"][label] = probe(session, inputs, list(MOBILE["R"]), [RIGHT_SHELL])
            write(target, report)
            row = report["right_shell"][label]["clearance"]
            print(label, "right-shell overlaps", len(row["overlaps"]), "unchecked", len(row["unchecked"]), flush=True)
        session.execute("config.activate", row="Operating")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
