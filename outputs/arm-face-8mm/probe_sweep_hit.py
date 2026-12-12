"""Where the new housings enter the arm sweep."""
import sys
sys.path.insert(0, "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm")
import FreeCAD as App
from coil_shape import main_coil, side_coil

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"

def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape

doc = App.openDocument(PATH)
sweep = world(doc.getObject("GArmSweep"))
ribs = world(doc.getObject("GCableRibs"))
print("old ribs in sweep", round(ribs.common(sweep).Volume, 1), flush=True)
for name, shape in (("right", side_coil(1)[0]), ("left", side_coil(-1)[0]), ("main", main_coil()[0])):
    hit = shape.common(sweep)
    b = hit.BoundBox
    print(f"{name} {hit.Volume:.0f} X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f}", flush=True)
print("DONE", flush=True)
