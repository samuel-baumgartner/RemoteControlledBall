"""The arm still has to catch the lip after the finger is gone."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
BREP = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/arm_nofinger.brep"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    arm = Part.Shape()
    arm.read(BREP)
    stub = world(doc.getObject("GSideExtR"))
    shell = world(doc.getObject("ShellRightJ"))
    link = world(doc.getObject("GArmLinkR"))
    tugged = arm.copy()
    tugged.translate(V(1.6, 0, 0))
    print(f"pull {tugged.common(stub).Volume:.1f}", flush=True)
    print(f"shell {arm.common(shell).Volume:.1f}", flush=True)
    print(f"link {arm.common(link).Volume:.1f}", flush=True)
    spun = arm.copy()
    spun.rotate(V(0, 0, 0), V(1, 0, 0), -40)
    print(f"entry pose shell {spun.common(shell).Volume:.1f}", flush=True)


main()
