"""Reopen F–H landmarks after the V5 SideR terminal settings."""
import os
from pathlib import Path
import sys

from side_native import V4, WORK, doc, write
from candidate import CANDIDATE
from native_checks import E_PARK
sys.path.insert(0, str(V4))
from service_replay import CONVERTER_OUT, STECK, sequence_case

E_TERMINAL = {**E_PARK,"SideRPinionPark":"0 mm","SideRPinionOutboard":"20 mm","SideRPinionParkY":"-50 mm",
              "SideRKeeperScrewExtraZ":"35 mm","SideRKeeperScrewParkY":"135 mm","SideRKeeperParkY":"65 mm",
              "SideRServiceIn":"1","SideRServiceDrop":"1","SideRServiceY":"24 mm"}
F_TERMINAL = {**E_TERMINAL,"SteckScrewDrop":"1","SteckLift":"1"}
MODEL=Path(os.environ.get("SIDE_V5_NATIVE_MODEL",str(CANDIDATE)))
if MODEL.stem.endswith("INBOARD"):
    E_TERMINAL.pop("SideRPinionOutboard")
    E_TERMINAL.pop("SideRPinionParkY")
    E_TERMINAL["SideRPinionPark"]="8.2 mm"
    F_TERMINAL={**E_TERMINAL,"SteckScrewDrop":"1","SteckLift":"1"}
G_TERMINAL = {**F_TERMINAL,**CONVERTER_OUT}
PEERS=("SideRStator","SideRRotor","AxialRightBayFrame")
TRAY=tuple(next(f["bodies"] for f in doc(CANDIDATE)["features"] if f["id"]==1689))
WS=tuple(next(f["bodies"] for f in doc(CANDIDATE)["features"] if f["id"]==1525))


def run(stage):
    if stage=="F":
        sequence_case(MODEL,"F-v5-steck",[
            (f"Steck +Z{d}",{"SteckLift":str(d/55)}) for d in (0,2,6,27.5,55,27.5,6,2,0)],
            STECK,(*PEERS,"HandRPart","HandRPart002","HandRPart031","StepdownOpenTray","Converter A section 12"),
            {**E_TERMINAL,"SteckScrewDrop":"1"})
    elif stage=="G":
        sequence_case(MODEL,"G-v5-converter",[
            (f"tray +Y{y} +Z{z}",{"ConverterTrayLift":str(z/80),"ConverterTrayDogleg":str(y/2.2)})
            for z,y in ((0,0),(6,0),(6,2.2),(16,2.2),(80,2.2),(16,2.2),(6,2.2),(6,0),(0,0))],
            TRAY,(*PEERS,"HandRPart002","InstalledPiece181","Converter A section 15",
                  "Converter B section 15","SteckOpenTray"),{**F_TERMINAL,
                   "ConverterBoardService":"1","ConverterMountService":"1"})
    elif stage=="H":
        sequence_case(MODEL,"H-v5-WS",[
            ("clamp +Y3.6",{"WSClampBackoff":"3.6 mm"}),
            *((f"WS packet +Y{y}",{"WSPull":f"{y} mm"}) for y in (0,5,55,110,55,5,0)),
            ("clamp restored",{"WSClampBackoff":"0 mm"})],
            WS,(*PEERS,"StepdownOpenTray","SteckOpenTray","V78XT60MountedDock","Converter A section 13",
                "Converter B section 13"),G_TERMINAL)


if __name__=="__main__":
    run(sys.argv[1])
