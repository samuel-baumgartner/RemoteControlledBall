import os

import FreeCAD as App
import Part

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/ws_slide.txt"
V = App.Vector


def say(line):
    with open(OUT, "a") as handle:
        handle.write(line + "\n")
    print(line, flush=True)


def shown(obj):
    placed = obj.getGlobalPlacement()
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    if placed.Base.Length < 1e-7 and placed.Rotation.Angle < 1e-7:
        return raw
    return raw.transformGeometry(placed.toMatrix())


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def overlap(a, b):
    if a is None or b is None or a.isNull() or b.isNull():
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def main():
    open(OUT, "w").close()
    doc = App.openDocument(PATH)
    motor = shown(doc.getObject("WSMotor"))
    battery = shown(doc.getObject("Battery"))
    say("motor " + str(motor.BoundBox))
    say("battery " + str(battery.BoundBox))
    tooth = box(12.6, 21.0, 14.6, 19.05, -17.4, -12.1)
    join = box(18.2, 23.2, 14.6, 19.05, -17.4, -12.1)
    leg = box(21.9, 29.6, 14.6, 33.0, -18.6, -11.4)
    post = box(22.6, 28.8, 15.2, 25.5, -18.6, -7.4)
    strap = box(-29.0, 29.0, 16.2, 35.0, -11.05, -7.45)
    floor = box(-24.0, 24.0, 25.0, 53.0, -58.9, -54.9)
    ear = box(21.9, 29.2, 28.0, 52.0, -58.9, -46.0)
    parts = {
        "tooth": tooth, "join": join, "leg": leg, "post": post,
        "strap": strap, "floor": floor, "ear": ear,
        "toothL": tooth.mirror(V(0, 0, 0), V(1, 0, 0)),
        "joinL": join.mirror(V(0, 0, 0), V(1, 0, 0)),
        "legL": leg.mirror(V(0, 0, 0), V(1, 0, 0)),
        "postL": post.mirror(V(0, 0, 0), V(1, 0, 0)),
    }
    lifted = tooth.copy()
    lifted.translate(V(0, 0, 6.6))
    parts["tooth up"] = lifted
    lifted_j = join.copy()
    lifted_j.translate(V(0, 0, 6.6))
    parts["join up"] = lifted_j
    frame = shown(doc.getObject("PendulumFrame"))
    case = shown(doc.getObject("BatteryCase"))
    mouth = box(-22.2, 22.2, 6, 21.2, -55.2, -11.1)
    opened = case.cut(mouth)
    say(f"case {case.BoundBox} vol {case.Volume:.0f}")
    say(f"opened vol {opened.Volume:.0f} solids {len(opened.Solids)}")
    for name in ("PendulumFrame", "BatteryCase", "WSMotor", "MainMotor", "GArmLidR"):
        obj = doc.getObject(name)
        pl = obj.Placement
        say(f"place {name} base {pl.Base} angle {pl.Rotation.Angle:.4f}")
    for dist in (8,):
        moved = motor.copy()
        moved.translate(V(0, -float(dist), 0))
        hit = frame.common(moved)
        say(f"hit {dist} vol {hit.Volume:.0f} solids {len(hit.Solids)}")
        big = max(hit.Solids, key=lambda item: item.Volume)
        for y0 in range(-5, 30, 3):
            slab = big.common(box(-40, 40, y0, y0 + 3, -90, 20))
            if slab.Volume < 1:
                continue
            c = slab.Solids[0].CenterOfMass if slab.Solids else slab.CenterOfGravity
            say(f"  y {y0}..{y0+3} {slab.Volume:.0f} z {c.z:.1f}")


main()
