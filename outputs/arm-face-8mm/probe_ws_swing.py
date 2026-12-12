import FreeCAD as App
import Part

PATH = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/elbow_dof.FCStd"
V = App.Vector


def shown(obj):
    placed = obj.getGlobalPlacement()
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    if placed.Base.Length < 1e-7 and placed.Rotation.Angle < 1e-7:
        return raw
    return raw.transformGeometry(placed.toMatrix())


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def main():
    doc = App.openDocument(PATH)
    frame = shown(doc.getObject("PendulumFrame"))
    battery = shown(doc.getObject("Battery"))
    motor = shown(doc.getObject("WSMotor"))
    lip = box(-16.0, 16.0, 17.5, 19.2, -17.6, -12.3)
    tall = box(-21.9, -18.7, 14.8, 19.25, -36.0, -12.2)
    parts = {"lip": lip, "tall": tall}
    moved = motor.copy()
    moved.translate(V(0, -2, 0))
    for name, part in parts.items():
        print(f"{name} hold {part.common(moved).Volume:.0f}", flush=True)
    for name, part in parts.items():
        print(f"{name} battery {part.common(battery).Volume:.0f} motor {part.common(motor).Volume:.0f}", flush=True)
    for angle in (30, 60, 90, -30, -60, -90):
        for name, part in parts.items():
            spun = part.copy()
            spun.rotate(V(0, 0, 0), V(0, 1, 0), angle)
            hit = spun.common(frame)
            where = ""
            if hit.Volume > 1 and hit.Solids:
                c = max(hit.Solids, key=lambda item: item.Volume).CenterOfMass
                where = f" at {c.x:.0f} {c.y:.0f} {c.z:.0f}"
            print(f"  {angle} {name} {hit.Volume:.0f}{where}", flush=True)


main()
