"""Read actual keeper sockets and bound the stock 2 mm AF driver."""
import json
from math import cos, pi, sin, sqrt

from explore import WORK, STATOR, KEEPER, FASTENERS, Part, V, common, bounds, transformed
from sweep import Scene, leg, PARKED
from staging import PRE_SHOULDER
from support import cradle_parts

AF = 2.0
TIP_LENGTH=1.30


def bit(x,y,z):
    outer = AF/sqrt(3)
    vertices = [V(x+outer*cos(i*pi/3),y+outer*sin(i*pi/3),z) for i in range(6)]
    tip = Part.Face(Part.makePolygon([*vertices,vertices[0]])).extrude(V(0,0,TIP_LENGTH))
    stem = Part.makeCylinder(1.14,20,V(x,y,z-20),V(0,0,1))
    return tip.fuse(stem).removeSplitter()


def run():
    scene=Scene("motor")
    front,_=cradle_parts()
    results={}
    parked={} if scene.archive.stem.endswith("INBOARD") else PRE_SHOULDER
    for name in FASTENERS:
        screw=scene.placed(name)
        b=bounds(screw)
        x,y,z=(b[0]+b[1])/2,(b[2]+b[3])/2,b[4]
        tool=bit(x,y,z)
        wrong=tool.copy()
        wrong.rotate(V(x,y,z),V(0,0,1),18)
        seated=common(tool,screw)
        turned=common(wrong,screw)
        assert seated < 2e-6 and turned > .01,(name,seated,turned)
        assert common(tool,front)<2e-6
        stages=[
            leg(scene,"2.0 AF driver "+name,transformed(tool,(0,0,-15)),(0,0,15),set(),parked),
            leg(scene,"2.0 AF driver "+name,tool,(0,0,-18),{name},parked),
        ]
        assert all(r["guaranteed_complete"] for r in stages),name
        results[name]={"indexed_seat_common_mm3":seated,"wrong_18_deg_common_mm3":turned,
                       "socket_approach_and_withdrawal":stages}
        tool.exportStep(str(WORK/f"{name}-stock-driver.step"))
    (WORK/"stock-tools.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__=="__main__":
    run()
