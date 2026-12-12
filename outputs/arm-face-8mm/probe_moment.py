"""Current balance, and what a hand motor or no arms would do to it."""
import math
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector
DENS = 0.85e-6
MOTOR_KG = 0.22
Y_M, Z_M = 22.0, 3.0
F0 = [0.004287932313769741, -22.400881429099528, -9.368433052247847]
A = [0.0, 17.452387645065482, -13.421791320105669]
OLD_ARM_M = 0.003610235320677436
OLD_ARM_Z = -11.666043103472523


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def com(shape):
    solids = list(shape.Solids) or [shape]
    vol = sum(s.Volume for s in solids)
    center = sum((s.CenterOfMass * s.Volume for s in solids), V()) * (1.0 / vol)
    return center, vol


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


def main():
    doc = App.openDocument(PATH)
    arm = world(doc.getObject("GArmR"))
    elbow = world(doc.getObject("GElbowR"))
    ac, av = com(arm)
    arm_y = av * DENS * ac.y
    arm_z = av * DENS * ac.z - OLD_ARM_M * OLD_ARM_Z
    ey = ez = 0.0
    motor = None
    for solid in elbow.Solids:
        c, vol = com(solid)
        if vol > 20000:
            motor = (c.y, c.z, vol)
            continue
        ey += vol * DENS * c.y
        ez += vol * DENS * c.z
    add_y = 2 * MOTOR_KG * Y_M + 2 * (ey + arm_y)
    add_z = 2 * MOTOR_KG * Z_M + 2 * (ez + arm_z)
    print(f"arm yz {arm_y:.3f} {arm_z:.3f}  plastic {ey:.3f} {ez:.3f}  motor {motor}", flush=True)
    print("WITH", ["%.2f" % v for v in lean_of(add_y, add_z)], flush=True)
    # remove arm and every elbow solid that is outboard of x=80 (the limb)
    ey2 = ez2 = 0.0
    for solid in elbow.Solids:
        if solid.Volume > 20000 or solid.BoundBox.XMin > 80:
            continue
        c, vol = com(solid)
        ey2 += vol * DENS * c.y
        ez2 += vol * DENS * c.z
    bare_y = 2 * MOTOR_KG * Y_M + 2 * ey2 - 2 * OLD_ARM_M * 0
    bare_z = 2 * MOTOR_KG * Z_M + 2 * ez2 - 2 * OLD_ARM_M * OLD_ARM_Z
    print(f"BARE add {bare_y:.3f} {bare_z:.3f}", flush=True)
    print(f"WITH add {add_y:.3f} {add_z:.3f}", flush=True)
    print("ARMS OFF", ["%.2f" % v for v in lean_of(bare_y, bare_z)], flush=True)
    for y, z in ((-30, 24), (-40, 30), (12, 8), (0, 40), (36, 36)):
        span, lo, hi = lean_of(bare_y + 2 * MOTOR_KG * y, bare_z + 2 * MOTOR_KG * z)
        print(f"  motor ({y:.0f},{z:.0f})  S {span:.2f}  {lo:+.1f}/{hi:+.1f}", flush=True)
    App.closeDocument(doc.Name)


main()
