import FreeCAD as App
doc=App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
P=doc.getObject("Params")
keys=["arm_gear_teeth","arm_pinion_teeth","arm_module","arm_gear_width","arm_internal","arm_motor_x","arm_axis_y","arm_axis_z","arm_shaft_end","outer_ball_radius","arm_gap","motor_length","arm_gear_gap"]
for k in keys:
    if k in P.PropertiesList:
        print(f"{k}={getattr(P,k)}", flush=True)
    else:
        print(k, "ABSENT", flush=True)
def world(n):
    o=doc.getObject(n)
    if not o: 
        print(n,"MISSING"); return None
    s=o.Shape.copy(); s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement
    b=s.BoundBox
    print(f"{n} X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f} vol {s.Volume:.0f}", flush=True)
    return s
for n in ["GArmR","GArmGearR","GArmPinionR","GSideExtR","GArmLidR","SideMotorR","GOutputSpacerR"]:
    world(n)
print("DONE", flush=True)
