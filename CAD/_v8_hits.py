"""Every pair of fitted parts. Report overlaps bigger than a dust speck."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd"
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
d = App.openDocument(PATH)
sh = {}
for n in FITTED:
    o = d.getObject(n)
    sh[n] = o.Shape if o else None
    if o is None:
        print("missing", n, flush=True)
print("loaded", flush=True)
for i, a in enumerate(FITTED):
    if sh[a] is None:
        continue
    ba = sh[a].BoundBox
    for b in FITTED[i + 1:]:
        if sh[b] is None or not ba.intersect(sh[b].BoundBox):
            continue
        try:
            c = sh[a].common(sh[b])
            v = c.Volume
        except Exception as e:
            print(f"{a} x {b} ERR {e}", flush=True)
            continue
        if v > 0.05:
            bb = c.BoundBox
            print(f"{a} x {b} = {v:.2f}  "
                  f"x {bb.XMin:.1f}..{bb.XMax:.1f} y {bb.YMin:.1f}..{bb.YMax:.1f} "
                  f"z {bb.ZMin:.1f}..{bb.ZMax:.1f}", flush=True)
print("done", flush=True)
