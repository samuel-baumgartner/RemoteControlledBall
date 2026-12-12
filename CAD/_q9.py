import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part
import ballgen6 as bg
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v6.FCStd")
p = bg.P(d.getObject("Params"))
V = App.Vector
out = open(ROOT + "_out_q9.txt", "w")
g = bg.ws_geom(p)
parts = {"motor": bg.motor_model0(p), "pinion": bg.pinion_env0(p),
         "cradle": bg.box(-g["ho"], g["ho"], g["y0"], g["yf"], -g["d"] - 21.15, -g["d"] + 21.15 + 3),
         "plate": bg.box(-g["ho"], g["ho"], g["yf"], g["yf"] + g["tp"], -g["d"] - 21.15, -g["d"] + 21.15 + 3)}
obs = {n: d.getObject(n).Shape for n in ("CapR", "SideMotorR", "GBoard_cnc", "GBoard_stepdown", "GFree_stepdown", "GFree_cnc")}
obs["ball"] = Part.makeSphere(200).cut(Part.makeSphere(93.5 - 0.6))
for X in (28, 30, 32, 34, 36, 38):
    row = []
    for Z in range(-16, 13, 4):
        hits = []
        for pn, ps in parts.items():
            m = ps.copy(); m.translate(V(X, 0, Z + g["d"]))
            for n, s in obs.items():
                if m.BoundBox.intersect(s.BoundBox) and m.common(s).Volume > 0.05:
                    hits.append(f"{pn}x{n[:5]}")
        row.append(f"{Z:+d}:{'ok' if not hits else ','.join(hits)}")
    out.write(f"x {X:+3d}  " + "  ".join(row) + "\n"); out.flush()
out.close()
