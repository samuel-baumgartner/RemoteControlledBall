"""One extrude of the fixed internal ring. Confirms the face before the AWS recompute."""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import ballgen6 as bg

face = bg.internal_gear_face(105, 0.8, 0.0, 0.05, 3.2)
print("face", face.isValid(), round(face.Area, 1))
solid = face.extrude(bg.V(0, 3.2, 0))
print("solid", solid.isValid(), round(solid.Volume, 1), "solids", len(solid.Solids))
print("done")
