import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App, Part, InvoluteGearFeature
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v4.FCStd")
o = []
for x in d.Objects:
    try:
        s = x.Shape
        if s.isNull() or s.Volume < 1: continue
        b = s.BoundBox
        par = [q.Name for q in x.InList][:3]
        o.append(f"{x.Name:24s} {x.TypeId.split('::')[-1]:14s} vol {s.Volume:9.0f} bb x {b.XMin:6.1f}..{b.XMax:6.1f} y {b.YMin:6.1f}..{b.YMax:6.1f} z {b.ZMin:6.1f}..{b.ZMax:6.1f} | {x.Label[:45]} | in {par}")
    except Exception as e:
        pass
P = d.getObject("Params")
for k in ("ring_x", "ring_width", "ring_pitch_radius", "ring_teeth", "gear_module", "inner_ball_radius", "rotation_gap", "side_holder_radius", "motor_length"):
    try: o.append(f"{k} = {P.getPropertyByName(k)}")
    except Exception: o.append(f"{k} missing")
open(ROOT + "_out.txt", "w").write("\n".join(o))
