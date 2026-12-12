import sys, time
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature, ballgen4 as bg
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v4.FCStd")
p = bg.P(d.getObject("Params"))
o = open(ROOT + "_out.txt", "w")
o.write(f"arm_geom {bg.arm_geom(p)}\nendstop {bg.endstop_geom(p)}\nmag {bg.mag_geom(p)}\nws {bg.ws_geom(p)}\n")
for k in ["SledBlock", "WebSled", "Rack", "CaseOuter", "CaseCavity", "CaseSnap", "SwitchHolderA", "SwitchA", "Striker", "Ballast", "Coins", "XT60", "WSBore", "WSHub", "CableRibs", "CableCuts", "ElectronicsTrays", "ArmSweep"]:
    t = time.time()
    try:
        s = bg.BUILDERS[k](p)
        o.write(f"{k}: {time.time()-t:.1f}s valid={s.isValid()} vol={s.Volume:.0f} bb={s.BoundBox}\n")
        if k == "ArmSweep":
            Part.show(s)
    except Exception as e:
        import traceback
        o.write(f"{k}: ERROR {e}\n{traceback.format_exc()}\n")
    o.flush()
o.close()
