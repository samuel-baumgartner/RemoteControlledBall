"""Measure the shell and flag anything that would look broken."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    print("objects", len(doc.Objects), flush=True)
    for name in ("ShellRightJ", "ShellLeftJ", "ShellRight", "ShellLeft", "Shell"):
        obj = doc.getObject(name)
        if obj is None:
            print(name, "MISSING", flush=True)
            continue
        shape = world(obj)
        box = shape.BoundBox
        print(
            f"{name} valid {shape.isValid()} solids {len(shape.Solids)} faces {len(shape.Faces)} "
            f"vol {shape.Volume:.0f}  "
            f"box {box.XMin:.1f}..{box.XMax:.1f} {box.YMin:.1f}..{box.YMax:.1f} {box.ZMin:.1f}..{box.ZMax:.1f}",
            flush=True,
        )
        far = 0
        worst = 0.0
        # Sample face centers. A cursed shell has points far outside the ball.
        for face in shape.Faces:
            center = face.CenterOfMass
            radius = center.Length
            if radius > worst:
                worst = radius
            if radius > 120:
                far += 1
        print(f"  face centers beyond 120 mm: {far}  farthest {worst:.1f}", flush=True)
    App.closeDocument(doc.Name)


main()
