"""Open the last CNC-board contacts and confirm every fitted pair."""
import sys

sys.path.insert(0, "/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App
import ballgen6 as bg

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd")
cnc = d.getObject("GBoard_cnc").Shape
bb = cnc.BoundBox

# +y rail sits 0.06 mm off the CNC board. Open it to a 0.5 mm slot.
trays = d.getObject("GElectronicsTrays")
slot = bg.box(bb.XMin - 1.0, bb.XMax + 1.0, bb.YMax, bb.YMax + 0.5, bb.ZMin - 0.4, bb.ZMin + 2.4)
trays.Shape = trays.Shape.cut(slot)

# The main-holder roof still enters the board's -y edge. A cutter keeps that relief
# when the frame boolean rebuilds (the holder itself is a plain box and would regrow).
frame = d.getObject("PendulumFrame").Shape
hit = frame.common(cnc)
relief = d.addObject("Part::Feature", "CncEdgeRelief")
hb = hit.BoundBox
relief.Shape = bg.box(hb.XMin - 0.6, hb.XMax + 0.6, hb.YMin - 0.6, hb.YMax + 0.6, hb.ZMin - 0.6, hb.ZMax + 0.6)
relief.Visibility = False
cutters = d.getObject("PendulumCutters")
cutters.Shapes = list(cutters.Shapes) + [relief]
for name in ("PendulumCutters", "PendulumFrameCut", "PendulumTrimmed", "PendulumFrame"):
    d.getObject(name).touch()
d.recompute()

frame = d.getObject("PendulumFrame").Shape
cnc = d.getObject("GBoard_cnc").Shape
v = frame.common(cnc).Volume
gap = frame.distToShape(cnc)[0] if v < 0.05 else -1
print(f"frame x cnc {v:.2f} gap {gap:.2f}", flush=True)
print(f"trays x cnc {trays.Shape.common(cnc).Volume:.2f} gap {trays.Shape.distToShape(cnc)[0]:.2f}", flush=True)
print("frame solids", len(frame.Solids), flush=True)

FITTED = [
    "PendulumFrame", "BatteryCase", "GArmPlateR", "WSGearPrint", "MainGear",
    "GSideExtR", "GSideExtL", "GArmR", "GArmL", "CapR", "CapL",
    "ShellRightJ", "ShellLeftJ", "GStriker",
    "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL",
    "GArmLidR", "GArmLidL",
    "SideMotorR", "SideMotorL", "MainMotor", "WSMotor",
    "GBoard_cnc", "GBoard_steck", "GBoard_stepdown",
    "Battery", "PoleBearingR", "PoleBearingL",
    "GSwitchA", "GSwitchB", "GXT60", "GCoins", "RingGear",
]
sh = {n: d.getObject(n).Shape for n in FITTED}
print("loaded", flush=True)
for i, a in enumerate(FITTED):
    ba = sh[a].BoundBox
    for b in FITTED[i + 1:]:
        if not ba.intersect(sh[b].BoundBox):
            continue
        try:
            c = sh[a].common(sh[b])
            vol = c.Volume
        except Exception as e:
            print(f"{a} x {b} ERR {e}", flush=True)
            continue
        if vol > 0.05:
            cb = c.BoundBox
            print(f"HIT {a} x {b} = {vol:.2f}  x {cb.XMin:.1f}..{cb.XMax:.1f} "
                  f"y {cb.YMin:.1f}..{cb.YMax:.1f} z {cb.ZMin:.1f}..{cb.ZMax:.1f} "
                  f"d {min(cb.XLength, cb.YLength, cb.ZLength):.2f}", flush=True)
d.save()
print("saved", flush=True)
