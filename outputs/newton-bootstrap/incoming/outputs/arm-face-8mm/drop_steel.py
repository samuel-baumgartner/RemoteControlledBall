"""Remove the steel hand-motor balancers and recompute the lean without them."""
import math
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "no_steel.FCStd")
REPORT = os.path.join(OUT, "no_steel.txt")

DENS = 0.85e-6
STEEL = 7.85e-6
MOTOR_KG = 0.22
F0 = [0.004287932313769741, -22.400881429099528, -9.368433052247847]
A = [0.0, 17.452387645065482, -13.421791320105669]
OLD_ARM_M = 0.003610235320677436
OLD_ARM_Z = -11.666043103472523
BASE_MASS = 1.6922248220704919 + 0.4187797482814708


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def moment(shape, density):
    ey = ez = mass = 0.0
    solids = list(shape.Solids) or [shape]
    for solid in solids:
        mass += solid.Volume * density
        ey += solid.Volume * density * solid.CenterOfMass.y
        ez += solid.Volume * density * solid.CenterOfMass.z
    return mass, ey, ez


def lean_of(add_y, add_z):
    fixed = [F0[0], F0[1] + add_y, F0[2] + add_z]

    def lean(deg):
        t = math.radians(deg)
        x = fixed[0] + A[0] * math.cos(t) - A[2] * math.sin(t)
        zz = fixed[2] + A[0] * math.sin(t) + A[2] * math.cos(t)
        return math.degrees(math.atan2(x, math.hypot(fixed[1] + A[1], zz)))

    vals = [lean(-90 + i * 0.5) for i in range(361)]
    span = math.hypot(fixed[1] + A[1], fixed[2] + A[2])
    return span, min(vals), max(vals)


def performance(mass, span_mm, radius_m, gear):
    span = span_mm / 1000.0
    shell = 0.368
    meff = mass + 2.0 * shell / 3.0 + 54e-7 * gear * gear / (radius_m * radius_m)
    resist0 = 0.25 * radius_m
    best = 0.0
    for i in range(0, 1801, 2):
        th = math.radians(i / 10.0)
        acc = (9.81 * span * math.sin(th) - resist0) / (meff * radius_m + span * math.cos(th))
        if acc > best:
            best = acc
    resistance = 2.25
    disc = (11.1 ** 2)
    current = math.sqrt(disc) / resistance
    torque = 0.43 * min(current, 0.7071 * 1.5) / 1.7
    amotor = (0.8 * gear * torque - resist0) / (meff * radius_m)
    atrac = 0.5 * 9.81 - 0.25 / max(mass, 0.1)
    return max(0.0, min(best, amotor, atrac)), best, amotor


def frame(view):
    view.setCameraType("Orthographic")
    Gui.updateGui()
    view.fitAll()
    Gui.updateGui()
    camera = view.getCamera()
    camera = re.sub(r"(?m)^(\s*nearDistance)\s+[^\n]+", r"\g<1> 0.1", camera)
    camera = re.sub(r"(?m)^(\s*farDistance)\s+[^\n]+", r"\g<1> 5000", camera)
    view.setCamera(camera)
    view.redraw()
    Gui.updateGui()
    time.sleep(0.4)


def main():
    os.makedirs(OUT, exist_ok=True)
    doc = App.openDocument(PATH)
    lines = []
    for name in ("GHandMassR", "GHandMassL"):
        obj = doc.getObject(name)
        if obj is None:
            raise SystemExit(f"missing {name}")
        lines.append(f"{name} {obj.Label}")

    mass_s, sy, sz = moment(world(doc.getObject("GHandMassR")), STEEL)
    arm_m, arm_y, arm_z = moment(world(doc.getObject("GArmR")), DENS)
    arm_z -= OLD_ARM_M * OLD_ARM_Z
    link_m = link_y = link_z = 0.0
    for name in ("GArmLinkR", "GHandClipR", "GHandGateR"):
        part_m, part_y, part_z = moment(world(doc.getObject(name)), DENS)
        link_m += part_m
        link_y += part_y
        link_z += part_z
    elbow = world(doc.getObject("GElbowR"))
    motors = []
    ey = ez = 0.0
    for solid in elbow.Solids:
        if solid.Volume > 20000:
            motors.append((solid.CenterOfMass.y, solid.CenterOfMass.z, solid.Volume))
            continue
        ey += solid.Volume * DENS * solid.CenterOfMass.y
        ez += solid.Volume * DENS * solid.CenterOfMass.z
    if len(motors) != 2:
        raise SystemExit(f"expected two motors in the elbow, found {len(motors)}")
    motor_y = MOTOR_KG * sum(item[0] for item in motors)
    motor_z = MOTOR_KG * sum(item[1] for item in motors)

    def adds(include_arms, include_steel):
        add_y = 2 * motor_y + 2 * ey
        add_z = 2 * motor_z + 2 * ez
        if include_arms:
            add_y += 2 * (arm_y + link_y)
            add_z += 2 * (arm_z + link_z)
        else:
            add_y += 2 * (-OLD_ARM_M * 0.0)
            add_z += 2 * (-OLD_ARM_M * OLD_ARM_Z)
        if include_steel:
            add_y += 2 * sy
            add_z += 2 * sz
        return add_y, add_z

    params = doc.getObject("Params")
    radius = float(params.outer_ball_radius) / 1000.0
    gear = float(params.ring_teeth) / float(params.pinion_teeth)
    mass_on = BASE_MASS - 2 * OLD_ARM_M + 2 * arm_m + 2 * link_m + 4 * MOTOR_KG
    mass_off = BASE_MASS - 2 * OLD_ARM_M + 4 * MOTOR_KG
    for label, arms, steel, mass in (
        ("arms on, with steel", True, True, mass_on + 2 * mass_s),
        ("arms on, no steel", True, False, mass_on),
        ("arms off, with steel", False, True, mass_off + 2 * mass_s),
        ("arms off, no steel", False, False, mass_off),
    ):
        span, lo, hi = lean_of(*adds(arms, steel))
        accel, pitch, motor = performance(mass, span, radius, gear)
        lines.append(
            f"{label}: S {span:.2f} lean {lo:+.1f}/{hi:+.1f} "
            f"mass {mass:.2f} kg accel {accel:.2f} (pitch {pitch:.2f}, motor {motor:.2f})"
        )
    lines.append(f"one steel balancer {mass_s:.3f} kg at y {sy / mass_s:.1f} z {sz / mass_s:.1f}")

    for name in ("GHandMassR", "GHandMassL"):
        obj = doc.getObject(name)
        for parent in list(obj.InList):
            if hasattr(parent, "removeObject"):
                parent.removeObject(obj)
        doc.removeObject(name)
    if doc.getObject("GHandMassR") or doc.getObject("GHandMassL"):
        raise SystemExit("steel balancer is still in the file")

    open(REPORT, "w").write("\n".join(lines) + "\n")
    view = Gui.activeDocument().activeView()
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "no_steel.png"), 1200, 900, "White")
    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    open(REPORT, "a").write("saved\n")
    os._exit(0)


main()
