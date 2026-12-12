"""Try face constructions until the internal ring is a valid solid."""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import Part
import ballgen6 as bg

face = bg.internal_gear_face(105, 0.8, 0.0, 0.05, 3.2)
outer, inner = face.Wires
print("as built", face.isValid(), round(face.Area, 1))

def report(label, f):
    print(label, "valid", f.isValid(), "area", round(f.Area, 1), "null", f.isNull())

rev = Part.Wire(list(reversed(inner.Edges)))
# reversed edges may not chain; rebuild by reversing vertex order
pts = [v.Point for v in inner.OrderedVertexes]
revw = Part.Wire(Part.makePolygon(list(reversed(pts))))
try:
    report("outer+rev", Part.Face([outer, revw]))
except Exception as e:
    print("outer+rev ERR", e)
try:
    disc = Part.Face(outer)
    hole = Part.Face(inner)
    report("disc", disc)
    report("holeface", hole)
    report("disc-hole", disc.cut(hole))
except Exception as e:
    print("cut ERR", e)
try:
    disc = Part.Face(outer)
    hole = Part.Face(revw)
    report("disc-rev", disc.cut(hole))
except Exception as e:
    print("disc-rev ERR", e)
print("done")
