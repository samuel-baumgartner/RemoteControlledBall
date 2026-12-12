open("/tmp/fc_color_check.txt","w").write("start\n")
import os, traceback
try:
    import FreeCAD as App
    import FreeCADGui as Gui
    p = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
    doc = App.openDocument(p)
    lines = []
    for n in ["PendulumFrame","ShellRightJ","GArmR","GArmGearR","SideMotorR","GCncShield1","GElbowR","GElbowL"]:
        o = doc.getObject(n)
        vo = getattr(o, "ViewObject", None) if o else None
        if vo is None:
            lines.append(f"{n} NO VIEW")
            continue
        app = vo.ShapeAppearance
        dif = tuple(round(float(c), 3) for c in app[0].DiffuseColor[:3])
        lines.append(f"{n}: vis={vo.Visibility} trans={vo.Transparency} mats={len(app)} diffuse={dif}")
    open("/tmp/fc_color_check.txt","w").write("\n".join(lines)+"\nDONE\n")
except Exception:
    open("/tmp/fc_color_check.txt","w").write(traceback.format_exc())
os._exit(0)
