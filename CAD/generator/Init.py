"""Register BallGen proxies from this installed FreeCAD add-on at startup.

FreeCAD 1.1 restricts loading arbitrary Python proxy modules from documents.
Import our installed modules here so a freshly launched application can restore
the saved generators without relaxing that document security setting.
"""
import importlib
from pathlib import Path
import sys
import FreeCAD as App

# FreeCAD executes add-on Init.py without defining __file__.
_ballgen_directory = (Path(App.getUserAppDataDir()) / "Mod/BallGen").resolve()
if str(_ballgen_directory) not in sys.path:
    sys.path.insert(0, str(_ballgen_directory))
for _ballgen_name in ("ballgen", "ballgen2", "ballgen3", "ballgen31", "ballgen4", "ballgen5",
                      "ballgen6", "ballgen7", "ballgen8",
                      "ballgen7_functional", "ballgen8_functional",
                      "ballgen7_screwfree", "ballgen8_screwfree",
                      "ballgen7_simple", "ballgen8_simple",
                      "ballgen7_layout", "ballgen8_layout",
                      "ballgen7_integral", "ballgen8_integral",
                      "ballgen7_practical", "ballgen8_practical"):
    if (_ballgen_directory / (_ballgen_name + ".py")).is_file():
        try:
            importlib.import_module(_ballgen_name)
        except Exception as _ballgen_error:
            App.Console.PrintError("BallGen startup: " + _ballgen_name + ": " + str(_ballgen_error) + "\n")
