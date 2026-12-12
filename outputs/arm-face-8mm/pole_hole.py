import FreeCAD as App
import Part
V=App.Vector
doc=App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
def world(n):
    o=doc.getObject(n); s=o.Shape.copy()
    s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement
    return s
shell=world("ShellRightJ")
print("probing pole opening", flush=True)
for r in (4,8,12,16,20,25,30):
    c=Part.makeCylinder(r, 30, V(85,0,0), V(1,0,0))
    vol=shell.common(c).Volume
    print(f"r{r:2} shell {vol:.0f}", flush=True)
gear=world("GArmGearR")
for r in (6,10,15,20,30):
    c=Part.makeCylinder(r, 20, V(70,0,0), V(1,0,0))
    print(f"gear r{r} {gear.common(c).Volume:.0f}", flush=True)
print("DONE", flush=True)
