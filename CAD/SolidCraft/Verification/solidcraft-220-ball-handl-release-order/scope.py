"""HandL source pins and swept bounds for the tested service legs."""
from pathlib import Path

OWN = Path(__file__).resolve().parent
OUT = OWN.parent
SUPPORTED = OUT / "solidcraft-220-ball-supported-service"
CLOSURE = OUT / "solidcraft-220-ball-service-closure"
DUAL = OUT / "solidcraft-220-ball-dual-path"
REMOVABLE = OUT / "solidcraft-220-ball-removable-supports"
INTEGRATED = OUT / "solidcraft-220-ball-integrated"
V95 = OUT / "motor-62-220mm-shoulder-service"
ARM_SOURCE = OUT / "motor-62-220mm-initial-arm-shell-release"
BAY_SOURCE = OUT / "solidcraft-220-close-loaded-right-bay"
ARM_CONTROL = "RightBayArmEscort"
ARCHIVE = SUPPORTED / "internal/Ø220-Ball.sc"
ARCHIVE_SHA = "1462ae60eb423f96fc6a63852dd8c1e8e0155b3d3254a2e20ac63f948c4fb590"
MANIFEST_SHA = "1bce5a012c0b72ed48ed8159120c562af599e730958752c5a45fbe2df5fac15c"
INVENTORY = CLOSURE / "receipts/source-stage-entry-inventory.json"
PREVIOUS = SUPPORTED / "receipts/HandL-native-operands.json"
MODE = "Service with tilted pack"
FRAME = "ConnectedTrialFrame"
BELT = "HandLPart010"
PULLEY = "HandLPart009"
UPPER = "HandLPart018"
LOWER = ("HandLPart030", "HandLPart019", "HandLPart021", "HandLPart023",
         "HandLPart025", "HandLPart027")
PITCH = "InstalledPiece143"
CORE = "InstalledPiece200"
CAP = "InstalledPiece219"
KEY = "ShoulderLCouplingKey"
SCREW = "ShoulderLCouplingScrew"
CLAMP = "PitchLPart022"
LOCK = "HandLCaptiveLock"
ANCHOR = "HandLAnchorScrew001"
CAP_SCREWS = ("HandLPart028", "HandLPart029")
INPUT_STACK = ("HandLPart005", PULLEY, "HandLPart011", "HandLPart012",
               "HandLPart013", "HandLPart014", "HandLPart015")
UPPER_STACK = (UPPER, "HandLPart020", "HandLPart022", "HandLPart024", "HandLPart026")
IDENTITIES = {PITCH: (105, 106, 107), CORE: (192, 193, 194), CAP: (207, 208, 209)}
CONTROLS = (
    ("LeftCouplingBackoff", "0 mm", "0.27 mm", SCREW, (-.27, 0, 0)),
    ("LeftKeyOut", "0 mm", "52 mm", KEY, (0, 52 * .965925826289, 52 * .258819045103)),
    ("LeftPitchBackoff", "0 mm", "0.65 mm", CLAMP, (0, .65, 0)),
    ("LeftPitchOut", "0 mm", "170 mm", PITCH, (-170, 0, 0)),
    ("LeftHandOut", "0 mm", "165 mm", CORE, (-165, 0, 0)),
)
CORRIDORS = {
    "shoulder screw": ((SCREW,), (-.27, 0, 0)),
    "shoulder key": ((KEY,), CONTROLS[1][-1]),
    "Pitch clamp": ((CLAMP,), (0, .65, 0)),
    "Pitch shaft": ((PITCH,), (-170, 0, 0)),
    "Hand core": ((CORE,), (-165, 0, 0)),
    "CapL axial probe": ((CAP,), (-3, 0, 0)),
    "pulley inboard": (INPUT_STACK, (8, 0, 0)),
    "pulley outboard": (INPUT_STACK, (-8, 0, 0)),
    "upper radial": (UPPER_STACK, (0, 8, 0)),
    "cap-screw positive": (CAP_SCREWS, (0, 12, 0)),
    "cap-screw negative": (CAP_SCREWS, (0, -12, 0)),
    "packet release": ((BELT, *LOWER), (0, -2, 0)),
}
TOOL_BOXES = {
    "Pitch tool": ((-72, 2.3, 2.4), (-58.6, 72, 4)),
    "Hand lock tool": ((-62.75, 4.39, -.41), (-61.93, 64.11, .41)),
    "split cap tool 028": ((-58.22,-80,-11.15),(-56.56,-3.40,-9.49)),
    "split cap tool 029": ((-58.22,-80,9.49),(-56.56,-3.40,11.15)),
    "lower key first leg": ((-55.2, -13.3, -3.4), (-50.8, -4.8, -1.1)),
}


def extent(row):
    return row["bbox"]["min"], row["bbox"]["max"]


def gap(a, b):
    return max(0., *(max(x - v, u - y) for x, y, u, v in zip(*a, *b, strict=True)))


def swept(ext, delta):
    lo, hi = ext
    return tuple(a + min(d, 0) for a, d in zip(lo, delta)), tuple(b + max(d, 0) for b, d in zip(hi, delta))


def select(rows):
    return {label: sorted(name for name, row in rows.items()
                          if name != "NominalShellEnvelope" and
                          any(gap(extent(row), limit) < .075 for limit in limits))
            for label, limits in (
                *((label, [swept(extent(rows[n]), delta) for n in names])
                  for label, (names, delta) in CORRIDORS.items()),
                *((key, [value]) for key, value in TOOL_BOXES.items()),
            )}
