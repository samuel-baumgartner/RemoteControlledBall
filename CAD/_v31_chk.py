import sys, math
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature, ballgen31 as bg
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v3_1.FCStd"); P = d.getObject("Params"); g = d.getObject
o = open(ROOT + "_v31_out.txt", "w")
def w(s): o.write(str(s) + "\n"); o.flush()
def rec():
    for ob in d.Objects:
        if hasattr(ob, "Kind"): ob.touch()
    d.recompute()
for k, v in [a.split("=") for a in (globals().get("SETS") or [])]:
    setattr(P, k, float(v))
loose = ["BatteryCase", "WSMotor", "GXT60", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GFree_cnc", "GFree_steck",
         "GFree_stepdown", "MainMotor", "SideMotorR", "SideMotorL", "CapR", "CapL", "MainGear", "WSGearPrint", "GCoins",
         "GBattery", "GBallast", "GSwitchA", "GSwitchB", "GArmR", "GArmL", "GSideExtR", "GSideExtL", "GSwitchHolderA", "GSwitchHolderB"]
expected = {("GBoard_steck", "GFree_steck"), ("GArmR", "GSideExtR"), ("GArmL", "GSideExtL")}
def ov(a, b):
    try: return a.common(b).Volume if a.BoundBox.intersect(b.BoundBox) else 0.0
    except Exception: return -1
rec()
fr = g("PendulumFrame").Shape
w("frame solids: " + "; ".join(f"vol {s.Volume:.0f} bb x {s.BoundBox.XMin:.1f}..{s.BoundBox.XMax:.1f} y {s.BoundBox.YMin:.1f}..{s.BoundBox.YMax:.1f} "
                               f"z {s.BoundBox.ZMin:.1f}..{s.BoundBox.ZMax:.1f}" for s in fr.Solids))
w("trays solids: " + "; ".join(f"vol {s.Volume:.0f} c {s.CenterOfMass}" for s in g("GElectronicsTrays").Shape.Solids))
smax = P.shift_max.Value
for s in (-smax, -smax / 2, 0, smax / 2, smax):
    P.shift = s; rec()
    sh = {n: g(n).Shape for n in ["PendulumFrame"] + loose}
    bad = [n for n, x in sh.items() if x.isNull() or not x.isValid()]
    names = list(sh); r = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = ov(sh[a], sh[b])
            if abs(v) > 0.01 and (a, b) not in expected: r[(a, b)] = round(v, 2)
    rack = g("GRack").Shape
    w(f"shift {s}: invalid {bad}; carriage solids {len(sh['BatteryCase'].Solids)}; gear-rack overlap {ov(sh['WSGearPrint'], rack):.3f} "
      f"dist {sh['WSGearPrint'].distToShape(rack)[0]:.3f}; motor-frame {sh['WSMotor'].distToShape(sh['PendulumFrame'])[0]:.2f}; "
      f"carriage-frame {sh['BatteryCase'].distToShape(sh['PendulumFrame'])[0]:.2f}; coins-frame {sh['GCoins'].distToShape(sh['PendulumFrame'])[0]:.2f}; "
      f"carriage-holders {min(sh['BatteryCase'].distToShape(sh[h])[0] for h in ('GSwitchHolderA', 'GSwitchHolderB')):.2f}; "
      f"unexpected overlaps {r}")
P.shift = 0; rec()
o.close()
