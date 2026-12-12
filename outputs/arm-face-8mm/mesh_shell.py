"""Tessellate the saved shells and write a compact mesh plus a ray check."""
import os
import struct

import FreeCAD as App
import MeshPart

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
os.makedirs(OUT, exist_ok=True)

NAMES = (
    "ShellRightJ", "ShellLeftJ",
    "GArmR", "GArmL", "GArmLinkR", "GArmLinkL",
    "GElbowR", "GElbowL",
)


def dump(name, shape):
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.6, AngularDeflection=0.4)
    pts = mesh.Points
    facets = mesh.Facets
    path = os.path.join(OUT, name + ".mesh")
    with open(path, "wb") as handle:
        handle.write(struct.pack("<II", len(pts), len(facets)))
        for point in pts:
            v = point.Vector
            handle.write(struct.pack("<fff", v.x, v.y, v.z))
        for facet in facets:
            handle.write(struct.pack("<III", *facet.PointIndices))
    radii = []
    for point in pts:
        v = point.Vector
        radii.append((v.x * v.x + v.y * v.y + v.z * v.z) ** 0.5)
    radii.sort()
    print(
        name,
        "pts", len(pts),
        "tris", len(facets),
        "r", round(radii[0], 2), round(radii[len(radii) // 2], 2), round(radii[-1], 2),
        flush=True,
    )


def rays(shape, label):
    import Part
    misses = 0
    far = 0
    samples = 0
    for i in range(80):
        y = 1 - (i / 79)
        theta = 3.883222 * i
        r = (1 - y * y) ** 0.5
        direction = App.Vector(r * __import__("math").cos(theta), y, r * __import__("math").sin(theta))
        edge = Part.makeLine(direction * 130, App.Vector(0, 0, 0))
        section = shape.section(edge)
        samples += 1
        count = len(section.Vertexes)
        if count == 0:
            misses += 1
        for vertex in section.Vertexes:
            if vertex.Point.Length > 99.5:
                far += 1
    print(label, "rays", samples, "misses", misses, "vertices beyond 99.5", far, flush=True)


def main():
    doc = App.openDocument(PATH)
    right = doc.getObject("ShellRightJ").Shape
    left = doc.getObject("ShellLeftJ").Shape
    both = right.fuse(left)
    dump("shell_both", both)
    rays(both, "both")
    for name in NAMES[2:]:
        obj = doc.getObject(name)
        if obj is None:
            print("missing", name, flush=True)
            continue
        dump(name, obj.Shape)
    print("done", flush=True)


main()
