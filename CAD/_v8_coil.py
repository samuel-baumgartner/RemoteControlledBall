"""Move the side-stepper coils forward of the hatch and rebuild the frame."""
import sys

sys.path.insert(0, "/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App
import ballgen6 as bg

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd")
p = bg.P(d.getObject("Params"))
coils = bg.fuse([bg.top_winder(p, 1), bg.top_winder(p, -1)])
bb = coils.BoundBox
print(f"coils y {bb.YMin:.2f}..{bb.YMax:.2f} z {bb.ZMin:.2f}..{bb.ZMax:.2f} vol {coils.Volume:.0f}", flush=True)
cut = bg.arm_drive_cut(p)
hit = coils.common(cut)
print(f"coils x hatch {hit.Volume:.2f}", flush=True)
if hit.Volume > 0.05:
    hb = hit.BoundBox
    print(f"  hatch bite y {hb.YMin:.2f}..{hb.YMax:.2f} z {hb.ZMin:.2f}..{hb.ZMax:.2f}", flush=True)

ribs = bg.cable_ribs(p)
cnc = d.getObject("GBoard_cnc").Shape
overlap = ribs.common(cnc)
print(f"ribs x cnc {overlap.Volume:.1f}", flush=True)
if overlap.Volume > 0.05:
    b = overlap.BoundBox
    g = 0.8
    ribs = ribs.cut(bg.box(b.XMin - g, b.XMax + g, b.YMin - g, b.YMax + g, b.ZMin - g, b.ZMax + g))
    print(f"after notch {ribs.common(cnc).Volume:.2f}", flush=True)

obj = d.getObject("GCableRibs")
obj.Shape = ribs
d.getObject("GArmDriveCut").Shape = bg.arm_drive_cut(p)
for name in ("PendulumSolids", "PendulumFrameCut", "PendulumTrimmed", "PendulumFrame"):
    d.getObject(name).touch()
d.recompute()
frame = d.getObject("PendulumFrame").Shape
print(f"frame solids {len(frame.Solids)} valid {frame.isValid()}", flush=True)
# The coil that survives in the frame should be the whole winding, not a chopped post.
kept = frame.common(coils)
print(f"coil kept {kept.Volume:.0f} of {coils.Volume:.0f}", flush=True)
print(f"frame x cnc {frame.common(cnc).Volume:.2f}", flush=True)
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
print("invalid", bad, flush=True)
d.save()
print("saved", flush=True)
