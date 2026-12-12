"""Box-cutter trial for the WS motor sweep. Does not edit the assembly.

The 1.6 mm padded boxes clear the sampled angles, but they split the saddle
into five solids and take 29 mm³ from each screw. The later motor-face sweep
in sweep-relief.json is the relief that leaves the frame, saddle and both
screws as one solid each. Do not apply this box cutter.
"""
import json
from pathlib import Path

import FreeCAD as App
import Part

BASE = Path("/tmp/ws-sweep")
OUT = Path("/home/cybersaemi/projects/RemoteControlledBall/outputs/motor-62-220mm-ws-sweep-clearance")
ORIGIN = App.Vector(0, 0, 0)
AXIS = App.Vector(0, 1, 0)
PAD = 1.6  # 0.4 mm clearance plus half of a 2.5 degree step at the hit radius

motor = Part.read(str(BASE / "InstalledPiece325.Shape.brp"))
peers = {
    "frame": Part.read(str(BASE / "ConnectedTrialFrame.Shape.brp")),
    "saddle": Part.read(str(BASE / "InstalledV79V78BatterySaddle.Shape.brp")),
    "screw": Part.read(str(BASE / "BatteryMountScrew.Shape.brp")),
    "screw001": Part.read(str(BASE / "BatteryMountScrew001.Shape.brp")),
}
windows = {
    "frame": (0.0, 57.5),
    "saddle": None,  # both signs
    "screw": (22.5, 45.0),
    "screw001": (-45.0, -22.5),
}


def rotate(shape, angle):
    copy = shape.copy()
    copy.rotate(ORIGIN, AXIS, angle)
    return copy


def common_volume(shape, peer):
    common = shape.common(peer)
    if not common.Solids:
        return 0.0, None
    box = common.BoundBox
    return common.Volume, [box.XMin, box.XMax, box.YMin, box.YMax, box.ZMin, box.ZMax]


def samples(low, high, step):
    values = []
    angle = low
    while angle <= high + 1e-9:
        values.append(round(angle, 4))
        angle += step
    return values


def angles_for(name):
    if name == "saddle":
        return samples(22.5, 45.0, 2.5) + samples(-45.0, -22.5, 2.5)
    low, high = windows[name]
    return samples(low, high, 2.5)


def box_from(limits):
    x0, x1, y0, y1, z0, z1 = limits
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


receipt = {"pad_mm": PAD, "peers": {}}
for name, peer in peers.items():
    hits = []
    boxes = []
    for angle in angles_for(name):
        volume, limits = common_volume(rotate(motor, angle), peer)
        if volume <= 1e-6:
            continue
        padded = [limits[0] - PAD, limits[1] + PAD, limits[2] - PAD, limits[3] + PAD,
                  limits[4] - PAD, limits[5] + PAD]
        hits.append({"angle_deg": angle, "common_mm3": round(volume, 6), "bounds": [round(v, 4) for v in limits]})
        boxes.append(box_from(padded))
        print(name, angle, round(volume, 3), [round(v, 2) for v in limits], flush=True)
    cutter = boxes[0]
    for extra in boxes[1:]:
        cutter = cutter.fuse(extra)
    cut = peer.cut(cutter)
    solids = sorted(cut.Solids, key=lambda solid: solid.Volume, reverse=True)
    leftover = []
    for angle in angles_for(name):
        volume, _ = common_volume(rotate(motor, angle), cut)
        if volume > 1e-6:
            leftover.append({"angle_deg": angle, "common_mm3": round(volume, 6)})
    mids = []
    if name == "saddle":
        mids = samples(23.75, 43.75, 2.5) + samples(-43.75, -23.75, 2.5)
    else:
        low, high = windows[name]
        mids = samples(low + 1.25, high, 2.5)
    mid_hits = []
    for angle in mids:
        volume, _ = common_volume(rotate(motor, angle), cut)
        if volume > 1e-6:
            mid_hits.append({"angle_deg": angle, "common_mm3": round(volume, 6)})
    receipt["peers"][name] = {
        "hits": hits,
        "removed_mm3": round(peer.Volume - sum(solid.Volume for solid in solids), 6),
        "solid_volumes_mm3": [round(solid.Volume, 4) for solid in solids[:6]],
        "solid_count": len(solids),
        "grid_remaining": leftover,
        "midpoint_remaining": mid_hits,
        "cutter_bounds": [round(v, 4) for v in (
            cutter.BoundBox.XMin, cutter.BoundBox.XMax, cutter.BoundBox.YMin,
            cutter.BoundBox.YMax, cutter.BoundBox.ZMin, cutter.BoundBox.ZMax)],
    }
    print("RESULT", name, receipt["peers"][name]["removed_mm3"],
          "solids", len(solids), "left", leftover, "mids", mid_hits, flush=True)

(OUT / "relief.json").write_text(json.dumps(receipt, indent=1))
print("WROTE", OUT / "relief.json")
