import FreeCAD as App
import Part
V = App.Vector
src = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_armface8.FCStd"
out = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc = App.openDocument(src)

def world(obj):
    s = obj.Shape.copy()
    s.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * s.Placement
    return s

def add(name, shape, label):
    old = doc.getObject(name)
    if old:
        doc.removeObject(name)
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.Label = label
    return obj

board = world(doc.getObject("GBoard_cnc"))
solids = sorted(board.Solids, key=lambda s: s.CenterOfMass.y)
for i, solid in enumerate(solids):
    b = solid.BoundBox
    add(f"GCncShield{i+1}", solid, f"CNC shield {i+1}  {b.XLength:.0f} x {b.YLength:.0f} mm")
doc.getObject("GBoard_cnc").Visibility = False

names = ["PendulumFrame", "ShellRightJ", "ShellLeftJ", "SideMotorR", "SideMotorL",
         "GArmR", "GArmL", "GArmGearR", "GArmGearL", "MainMotor", "Battery"]
blockers = [(n, world(doc.getObject(n))) for n in names]

def report(tag, shape):
    worst = (0.0, "")
    for n, other in blockers:
        vol = shape.common(other).Volume
        if vol > worst[0]:
            worst = (vol, n)
    print(f"{tag} worst {worst[1]} {worst[0]:.2f} mm3", flush=True)
    return worst[0]

def right_elbow():
    # Clear of the paddle, which occupies x 99.5..110. Everything sits at x>=116.
    body = Part.makeBox(34, 42, 42, V(128, -21, -29))
    shaft = Part.makeCylinder(2.5, 16, V(112, 0, -8), V(1, 0, 0))
    motor_pulley = Part.makeCylinder(6.5, 5, V(116, 0, -8), V(1, 0, 0))
    elbow = Part.makeCylinder(16, 6, V(116, 0, -48), V(1, 0, 0))
    pin = Part.makeCylinder(3, 12, V(113, 0, -48), V(1, 0, 0))
    forearm = Part.makeBox(8, 14, 50, V(116, 4, -98))
    foot = Part.makeBox(12, 16, 6, V(114, 14, -104))
    belt = Part.makeBox(3, 14, 40, V(117.5, -7, -48))
    return Part.makeCompound([body, shaft, motor_pulley, elbow, pin, forearm, foot, belt])

right = right_elbow()
left = right.mirror(V(0, 0, 0), V(1, 0, 0))
report("RIGHT", right)
report("LEFT", left)
add("GElbowR", right, "Right elbow pulley drive, short NEMA 17")
add("GElbowL", left, "Left elbow pulley drive, short NEMA 17")
doc.saveAs(out)
print("SAVED", out, flush=True)
