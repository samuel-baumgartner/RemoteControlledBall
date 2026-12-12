"""Geometric support models for the intact case and the outboard pinion."""
import json
from math import pi
from pathlib import Path

from explore import WORK, STATOR, ROTOR, PINION, RIGHT, LID, KEEPER, V, Part, read, bounds, common, transformed
from web import box, record, AXIS_Y, AXIS_Z

CASE_X0, CASE_X1 = 6.0, 45.5
FLAT_Z = AXIS_Z - 21.15
FLAT_Y0, FLAT_Y1 = AXIS_Y - 16.65, AXIS_Y + 16.65
APPROACH = -18
PINION_OUT = 20


def prism_yz(x0, x1, points):
    loop = [V(x0, y, z) for y, z in points]
    return Part.Face(Part.makePolygon([*loop, loop[0]])).extrude(V(x1-x0, 0, 0))


def cradle_parts():
    cells = []
    for y0,y1 in ((FLAT_Y0+.26, FLAT_Y0+5.2), (FLAT_Y1-5.2, FLAT_Y1-.26)):
        cells.extend([
            box((4.2,y0,FLAT_Z-4),(47.3,y1,FLAT_Z)),
            box((4.2,y0,FLAT_Z-.3),(6.,y1,FLAT_Z+3.1)),
            box((45.5,y0,FLAT_Z-.3),(47.3,y1,FLAT_Z+3.1)),
        ])
    cells.append(box((19,FLAT_Y0+.5,FLAT_Z-4),(36,FLAT_Y1-.5,FLAT_Z-2)))
    for side in (-1,1):
        y = FLAT_Y0 if side < 0 else FLAT_Y1
        cells.append(prism_yz(18,39,((y-side*.5,FLAT_Z-3),
                                    (y+side*5,FLAT_Z-3),
                                    (y+side*5,FLAT_Z+3.5),
                                    (y+side*3.5,FLAT_Z+3.5),
                                    (y,FLAT_Z),
                                    (y-side*.5,FLAT_Z))))
    s = cells[0].fuse(cells[1:]).removeSplitter()
    assert s.isValid() and len(s.Solids) == 1
    front = s.common(box((7.2,-48,FLAT_Z-8),(48,0,FLAT_Z+5))).removeSplitter()
    rear = s.common(box((4,-48,FLAT_Z-8),(7.2,0,FLAT_Z+5))).removeSplitter()
    rear_bridge = box((4.2,FLAT_Y0+.26,FLAT_Z-10.7),(7.2,FLAT_Y1-.26,FLAT_Z-8.4))
    ribs = [box((4.2,a,FLAT_Z-9.0),(7.2,b,FLAT_Z-3.5)) for a,b in (
        (FLAT_Y0+.26,FLAT_Y0+5.2),(FLAT_Y1-5.2,FLAT_Y1-.26))]
    rear = rear.fuse([rear_bridge,*ribs]).removeSplitter()
    assert rear.isValid() and front.isValid() and len(rear.Solids)==len(front.Solids)==1
    return front, rear


def cradle():
    front, rear = cradle_parts()
    return Part.makeCompound([front,rear])


def fork():
    # X-thickness fits within the stock 1.80 mm wide neck.
    # The two side cheeks enter upward from below the pinion.
    lo, hi = 63.15, 64.65
    depth, radius = 17, 5.80
    outline = box((lo,AXIS_Y-8.0,AXIS_Z-depth),(hi,AXIS_Y+8.0,AXIS_Z+2))
    open_slot = box((lo-.1, AXIS_Y-radius, AXIS_Z),(hi+.1,AXIS_Y+radius,AXIS_Z+3))
    rounded_end = Part.makeCylinder(radius, hi-lo+.2, V(lo-.1,AXIS_Y,AXIS_Z), V(1,0,0))
    result = outline.cut([open_slot,rounded_end]).removeSplitter()
    assert result.isValid() and len(result.Solids) == 1
    return result


def mandrel():
    # The stock mandrel has the same section over its entire length.
    # Reposition without a flip to preserve the index of its D flat.
    src = read("installed","FixtureMandrel")
    return transformed(src,(69.5-bounds(src)[0],0,0))


def support():
    front,rear=cradle_parts()
    shapes = {"cradle":cradle(), "cradle-front":front, "cradle-rear":rear,
              "fork":fork(), "mandrel":mandrel()}
    peers = {n:read("installed",n) for n in (STATOR,ROTOR,PINION,LID,KEEPER)}
    peers[RIGHT] = Part.read(str(WORK / "upper-frame.brep"))
    receipt = {}
    for name, shape in shapes.items():
        other = STATOR if name.startswith("cradle") else PINION
        press = {
            "vertical": (0,0,.02),
            "axial_return": (.02,0,0),
            "axial_pull": (-.02,0,0),
            "side_y_plus": (0,.02,0),
            "side_y_minus": (0,-.02,0),
        } if name.startswith("cradle") else {
            "positive_thrust_at_groove_end": (.20,0,0),
            "negative_thrust_at_groove_end": (-.20,0,0),
            "vertical_reaction": (0,0,.02),
        } if name=="fork" else {
            "press_down": (0,0,-.5),
        }
        seat = {n:common(shape,s) for n,s in peers.items()}
        receipt[name] = {"shape":record(shape),"seat_common_mm3":seat,
                         "reactions":{r:{"shift_mm":d,"common_mm3":common(transformed(shape,d),peers[other])}
                                      for r,d in press.items()}}
        shape.exportStep(str(WORK / f"SideR-{name}.step"))
        print(name,receipt[name],flush=True)
    for name, peer, point, angles in (
        ("cradle", STATOR, V(24,AXIS_Y,AXIS_Z), (-.25,.25)),
        ("mandrel", PINION, V(69.5,AXIS_Y,AXIS_Z), (-30,30)),
    ):
        reactions={}
        for angle in angles:
            sample=shapes[name].copy()
            sample.rotate(point,V(1,0,0),angle)
            reactions[str(angle)]=common(sample,peers[peer])
        assert min(reactions.values())>2e-6,(name,reactions)
        receipt[name]["wrong_clock_common_mm3"]=reactions
    (WORK / "tool-reactions.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__ == "__main__":
    support()
