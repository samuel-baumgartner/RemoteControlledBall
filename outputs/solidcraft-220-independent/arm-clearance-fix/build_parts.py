"""Build two local clearance tools from the pinned R4 arm geometry."""
from hashlib import sha256
import argparse
import json
from math import acos, sqrt
from pathlib import Path
from zipfile import ZipFile

import FreeCAD as App
import Part

from patch_model import PREVIEW_SHA, digest

V = App.Vector
X = V(1, 0, 0)
START_X = 94.65
POLE_RADIUS = 27.5
FLAT_X = 114.55


def one_solid(shape, name):
    if len(shape.Solids) != 1 or not shape.isClosed() or not shape.isValid():
        raise ValueError(f"Expected one closed solid for {name}")
    return shape.Solids[0]


def build_flat(shaft):
    outer = shaft.Faces[34]
    surface = outer.Surface
    center, axis = surface.Center, surface.Axis
    if abs(surface.Radius - 4) > 1e-7 or abs(center.x - 115.65) > 1e-7 or abs(axis.x) > 1e-8:
        raise ValueError("Unexpected shaft face")
    if abs(outer.Area - 2*3.141592653589793*4*74) > 30:
        raise ValueError("Unexpected shaft surface length")
    normal = X.cross(axis).normalize()

    def point(t, x):
        return center + axis*t - normal*9 + X*(x-center.x)

    def blend(lo, hi, start, end):
        curve = Part.BezierCurve()
        curve.setPoles([point(lo + (hi-lo)*i/5, start if i < 3 else end) for i in range(6)])
        return curve.toShape()

    exit_points = [point(59, 110.9), point(59, 108), point(16, 108), point(16, 110.9)]
    outline = Part.Wire([
        blend(16, 22, 110.9, FLAT_X),
        Part.makeLine(point(22, FLAT_X), point(52, FLAT_X)),
        blend(52, 59, FLAT_X, 110.9),
        *(Part.makeLine(a, b) for a, b in zip(exit_points, exit_points[1:])),
    ])
    cutter = Part.Face(outline).extrude(normal*18)
    part = one_solid(shaft.cut(cutter), "right forearm")
    edited = [i for i,f in enumerate(shaft.Faces, 1) if not any(f.isSame(g) for g in part.Faces)]
    if edited != [35]:
        raise ValueError(f"Cut changed more than the shaft cylinder: {edited}")
    offset = FLAT_X-center.x
    area = surface.Radius**2*acos(offset/surface.Radius) - offset*sqrt(surface.Radius**2-offset**2)
    return part, {"edited_source_faces": edited,
                  "shaft_station_mm": [16, 22, 52, 59],
                  "remaining_shaft_thickness_mm": center.x + surface.Radius - FLAT_X,
                  "remaining_cross_section_mm2": area,
                  "original_cross_section_mm2": 3.141592653589793*surface.Radius**2,
                  "removed_volume_mm3": shaft.Volume-part.Volume}


def build(preview, output, scratch):
    if digest(preview) != PREVIEW_SHA:
        raise ValueError("The R4 source preview digest changed")
    output.mkdir(parents=True, exist_ok=True)
    scratch.mkdir(parents=True, exist_ok=True)
    with ZipFile(preview) as archive:
        doc = json.loads(archive.read("document.json"))
        for number in (756,1251):
            feature, = [f for f in doc["features"] if f["id"] == number]
            (scratch/f"original-{number}.step").write_bytes(archive.read(feature["step_blob"]))
    original = one_solid(Part.read(str(scratch/"original-756.step")), "original forearm")
    forearm, shaft = build_flat(original)
    step = output / "RightForearm.step"
    forearm.exportStep(str(step))
    reopened = one_solid(Part.read(str(step)), "reopened forearm STEP")
    if abs(reopened.Volume-forearm.Volume) > 0.001 or len(reopened.Faces) != len(forearm.Faces):
        raise ValueError("Forearm STEP round-trip changed geometry")
    shaft["step_sha256"] = digest(step)
    shaft["step_roundtrip_volume_error_mm3"] = reopened.Volume-forearm.Volume
    # The archived whole shell has unrelated near-equator topology defects in OCCT.
    # Isolate the exact outer cap used by the earlier motion tests.
    clip = Part.makeBox(107, 240, 240, V(13.5, -120, -120))
    shell = one_solid(Part.read(str(scratch/"original-1251.step")).common(clip), "shell cap")
    tool = Part.makeCylinder(POLE_RADIUS, 8, V(START_X, 0, 0), X)
    relieved = one_solid(shell.cut(tool), "relieved shell cap")
    xmax = relieved.optimalBoundingBox(False, False).XMax
    if abs(xmax-START_X) > 1e-5:
        raise ValueError("Relief did not reach the intended axial plane")
    tool.exportStep(str(output/"RightPoleCutter.step"))
    one_solid(Part.read(str(output/"RightPoleCutter.step")), "pole cutter")
    shell.exportBrep(str(scratch/"original-cap.brep"))
    relieved.exportBrep(str(scratch/"relieved-cap.brep"))
    report = {"preview_sha256": PREVIEW_SHA, "right_forearm": shaft,
              "right_shell": {"bore_radius_mm": POLE_RADIUS, "start_x_mm": START_X,
                              "maximum_relieved_cap_x_mm": xmax,
                              "removed_volume_mm3": shell.Volume-relieved.Volume,
                              "cutter_step_sha256": digest(output/"RightPoleCutter.step")}}
    (output.parent/"construction.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path)
    parser.add_argument("parts", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    build(args.preview, args.parts, args.scratch)
