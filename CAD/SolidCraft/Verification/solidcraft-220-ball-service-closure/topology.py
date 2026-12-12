"""Locate crossings of an actual-belt spanning disk by fixed ground solids."""
from math import hypot
from pathlib import Path
import sys

from exact_left import BELT, CARRIER, FRAME, LeftShapes, Part, V, bounds, localize
from integrate import WORK, digest, doc, write


def disk_section(model, geo):
    source = doc(model)
    [axis] = [r for r in source["features"] if r["type"]=="move"
              and "HandLPart009" in r["bodies"] and r["angle"] == "HandLInput * 1"]
    _, y, z = axis["origin"]
    length = hypot(y,z)
    assert abs(length-72.) < 2e-7
    x = sum(point[0] for point in bounds(geo[BELT])) / 2
    radius = 6.74
    u = V(0,y/length,z/length)
    w = V(0,-z/length,y/length)
    a = V(x,0,0)
    b = a + length*u
    perimeter = Part.Wire([
        Part.makeLine(a-radius*w,b-radius*w),
        Part.Arc(b-radius*w,b+radius*u,b+radius*w).toShape(),
        Part.makeLine(b+radius*w,a+radius*w),
        Part.Arc(a+radius*w,a-radius*u,a-radius*w).toShape()])
    assert perimeter.isClosed() and perimeter.isValid()
    core_length = geo[BELT].common(perimeter).Length
    assert abs(core_length-perimeter.Length) < 2e-5, (core_length,perimeter.Length)
    disk = Part.Face(perimeter)
    assert disk.isValid()
    result = {
        "archive_sha256":digest(model), "X_mm":x,"inner_centerline_radius_mm":radius,
        "spanning_disk_mm2":disk.Area, "perimeter_mm":perimeter.Length,
        "length_of_perimeter_inside_native_belt_mm":core_length,"parts":{}}
    for name in (FRAME,CARRIER):
        local = localize(geo[name],bounds(disk),pad=.06)
        section = local.common(disk)
        assert section.isNull() or section.isValid(), name
        contact = local.common(perimeter)
        row = {"span_cross_section_mm2":section.Area, "perimeter_common_mm":contact.Length,
               "cross_sections":[{"area_mm2":f.Area,"bounds_mm":bounds(f),
                                   "center_mm":tuple(f.CenterOfMass)} for f in section.Faces]}
        result["parts"][name] = row
        print("HandL spanning disk",name,row,flush=True)
    from frame_link import search
    result["fixed_frame_linking_curve"] = search(geo[FRAME],geo[BELT],x,u,w,WORK)
    result["interpretation"] = (
        "A positive disk crossing locates a possible linked chassis or carrier loop. An independent closed fixed curve with nonzero signed crossing count is required to certify linking. Zero disk common excludes a link to any closed curve in that solid at this datum.")
    if result["fixed_frame_linking_curve"].get("absolute_linking_number")==1:
        result["interpretation"] = "The exact connected-chassis section curve links the native closed belt once. Removing journal halves, front lip, and moving the belt or bending it with both loops intact cannot separate them. The fixed loop must open reversibly or the closed belt must be exchanged before that closure is assembled."
    return result


if __name__=="__main__":
    source, report = map(Path,sys.argv[1:])
    write(report,disk_section(source,LeftShapes(source)))
