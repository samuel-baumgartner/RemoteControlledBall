"""Find the boxy lump on the right arm."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/arm_lumps.txt"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    lines = []
    doc = App.openDocument(PATH)
    for name in ("GArmR", "GArmLinkR", "GHandClipR", "GHandGateR", "GSideExtR", "GElbowR"):
        obj = doc.getObject(name)
        if obj is None:
            lines.append(f"missing {name}")
            continue
        shape = world(obj)
        lines.append(f"== {name} vol {shape.Volume:.0f} solids {len(shape.Solids)}")
        for index, solid in enumerate(shape.Solids):
            if solid.Volume < 5:
                continue
            box = solid.BoundBox
            box_vol = max(box.XLength * box.YLength * box.ZLength, 1)
            center = solid.CenterOfMass
            lines.append(
                f"  {index} vol {solid.Volume:.0f} fill {solid.Volume / box_vol:.2f} "
                f"{box.XLength:.1f}x{box.YLength:.1f}x{box.ZLength:.1f} "
                f"x {box.XMin:.1f}..{box.XMax:.1f} y {box.YMin:.1f}..{box.YMax:.1f} "
                f"z {box.ZMin:.1f}..{box.ZMax:.1f} c {center.x:.0f},{center.y:.0f},{center.z:.0f}"
            )
    text = "\n".join(lines) + "\n"
    open(OUT, "w").write(text)
    print(text, flush=True)


main()
