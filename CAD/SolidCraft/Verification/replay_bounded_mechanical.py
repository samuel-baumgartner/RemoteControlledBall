"""Run the relevant cap and axial shoulder checks from the frozen proof recipes."""
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "solidcraft-220-mechanical-service"
sys.path.insert(0, str(PACKAGE))

from proof import CAP, FRONT, HAND, PIN, PINION, PITCH, REAR, SOURCE, Proof, read, without


def cap(data):
    staged = {n: bounds for n, bounds in data["stages"]["bay"].items() if not n.startswith("Fixture")}
    peers = without(staged, "MainRearKeeper", "MainStator", "MainRotor", *REAR, *FRONT, PINION)
    z = data["main_axis_mm"][2]
    with Proof(data, "front") as proof:
        proof.load_stage((CAP, "MainDrawer", *PIN))
        proof.transit("Upper bearing cap +Z65", CAP, (0, 0, 65), peers, splits=(z, z+3.85))


def shoulder(data):
    staged = data["stages"]["parked_shoulder"] | {PITCH: data["parts"][PITCH]["bounds_mm"]}
    staged = without(staged, *(n for n in staged if n.startswith("HandRUpperJaw")))
    with Proof(data, "shoulder") as proof:
        proof.transit("Right Pitch shaft +X170", PITCH, (170, 0, 0), without(staged, PITCH),
                      splits=(103, 115, 119))
        staged = without(staged, PITCH) | {"HandRCaptiveLock": data["stages"]["indexed"]["HandRCaptiveLock"]}
        proof.transit("Right Hand shaft +X165", HAND, (165, 0, 0), without(staged, HAND),
                      splits=(58.3, 62.34, 63.5, 103, 108.3))


if __name__ == "__main__":
    {"cap": cap, "shoulder": shoulder}[sys.argv[1]](read(SOURCE))
