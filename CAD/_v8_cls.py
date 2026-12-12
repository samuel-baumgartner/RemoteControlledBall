"""Classify the remaining overlaps: dimensions, and whether one solid contains the other."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd"
d = App.openDocument(PATH)
P = d.getObject("Params")
keys = (
    "arm_axis_y", "arm_axis_z", "arm_motor_x", "arm_gear_gap", "arm_gear_width",
    "motor_length", "motor_clearance", "main_motor_radius", "main_motor_front_x",
    "main_tilt", "module_size", "pinion_teeth", "ring_x", "ring_width",
    "steck_x", "steck_len", "steck_wid", "steck_height", "steck_d", "steck_s", "steck_tilt",
    "cnc_x", "cnc_len", "cnc_wid", "cnc_height", "cnc_d", "cnc_s", "cnc_tilt",
    "pcb_thickness", "pcb_groove_depth", "board_fit", "tray_ledge",
)
for k in keys:
    try:
        print(f"  {k} = {getattr(P, k)}", flush=True)
    except Exception as e:
        print(f"  {k} MISSING {e}", flush=True)

names = ["GArmLidR", "GArmLidL", "MainGear", "MainMotor", "GBoard_steck", "GBoard_cnc",
         "SideMotorL", "SideMotorR", "PendulumFrame", "BatteryCase", "WSMotor",
         "WSGearPrint", "GSideExtR", "GArmR", "RingGear", "ShellRightJ"]
for n in names:
    o = d.getObject(n)
    b = o.Shape.BoundBox
    pl = o.Placement.Base
    print(f"BB {n} x {b.XMin:.2f}..{b.XMax:.2f} y {b.YMin:.2f}..{b.YMax:.2f} "
          f"z {b.ZMin:.2f}..{b.ZMax:.2f} place {pl.x:.2f},{pl.y:.2f},{pl.z:.2f}", flush=True)

def common(a, b):
    return d.getObject(a).Shape.common(d.getObject(b).Shape)

pairs = [
    ("MainGear", "GArmLidR"),
    ("GArmLidR", "MainMotor"),
    ("GArmLidL", "GBoard_steck"),
    ("SideMotorL", "GBoard_steck"),
    ("PendulumFrame", "GBoard_cnc"),
    ("PendulumFrame", "GBoard_steck"),
    ("BatteryCase", "WSMotor"),
    ("WSGearPrint", "WSMotor"),
    ("GSideExtR", "GArmR"),
    ("ShellRightJ", "RingGear"),
]
for a, b in pairs:
    c = common(a, b)
    bb = c.BoundBox
    print(f"DIM {a} x {b} vol {c.Volume:.2f} dx {bb.XLength:.2f} dy {bb.YLength:.2f} dz {bb.ZLength:.2f} "
          f"solids {len(c.Solids)}", flush=True)

rg = d.getObject("RingGear").Shape
sh = d.getObject("ShellRightJ").Shape
print(f"RingGear vol {rg.Volume:.1f}  shell common/ring {common('ShellRightJ','RingGear').Volume / rg.Volume:.4f}", flush=True)
print("done", flush=True)
