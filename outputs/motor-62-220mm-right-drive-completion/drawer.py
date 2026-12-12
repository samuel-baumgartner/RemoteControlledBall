"""Locate an indexed withdrawal dogleg for the complete Main drawer."""
from pathlib import Path
import sys

from checkpoint import App, PRIOR, Part, V, X, Y, Z, bounds, box, hits, moved, read, read_stock, receipt, select, stage_shape
from combined import merge
from integration import transport
from main import BENCH_PEERS
from sweeps import intersects, local_scene, sweep_bounds


def continuous_face_bound(shape, travel, peers):
    """Cover straight sweeps using exact face prisms or enclosing boxes."""
    result = {"exact_faces":0,"fallback_cover_faces":0,"unresolved":[]}
    active = local_scene(sweep_bounds(bounds(shape),travel),peers)
    if h := hits(shape,active):
        result["unresolved"].append({"installed":h})
    for face in shape.Faces:
        raw = face.BoundBox
        exact = (raw.XMin,raw.XMax,raw.YMin,raw.YMax,raw.ZMin,raw.ZMax)
        cover_bounds = sweep_bounds(exact,travel)
        near = {n:s for n,s in active.items() if intersects(cover_bounds,bounds(s))}
        if not near:
            continue
        # Preserve the separating X46.15 plane. The exact OCCT box
        # bounds the whole face including its terminal plane tangency.
        keep_exact_x = abs(travel.x) > 1e-8
        padded = tuple(d+(-.00002 if i%2==0 else .00002)
                       if i//2!=0 or not keep_exact_x else d for i,d in enumerate(cover_bounds))
        possible = hits(box(*padded),near)
        if not possible:
            result["fallback_cover_faces"] += 1
            continue
        surf = face.Surface
        unit = travel/travel.Length
        if isinstance(surf,Part.Plane) and abs(surf.Axis.dot(unit)) < 1e-9:
            continue
        if isinstance(surf,Part.Cylinder) and abs(surf.Axis.dot(unit)) > 1.-1e-9:
            continue
        try:
            solid = face.extrude(travel)
            if solid.isValid():
                result["exact_faces"] += 1
                if h := hits(solid,near):
                    result["unresolved"].append({"positive_sweep":h})
                continue
        except Part.OCCError:
            pass
        result["unresolved"].append({"conservative_unresolved":possible,
                                     "operand_surface":str(type(surf).__name__),
                                     "face_bounds":bounds(face)})
    result["reverse_same_swept_set"] = not result["unresolved"]
    return result


def main(output):
    doc,stock = read_stock(set(BENCH_PEERS))
    App.closeDocument(doc.Name)
    ground,_ = merge()
    drawer = stage_shape("MainDrawerHandReliefTrial")
    bed,cap = (read(PRIOR/(n+".brep")) for n in ("OutputBed","OutputCap"))
    peers = select(stock,BENCH_PEERS) | {"frame":ground,"output bed":bed,"output cap":cap}
    poses = {}
    for name,unit in (("outboard_X",X),("inboard_X",-X),("outside_Y",Y),("inside_Y",-Y),
                      ("up_Z",Z),("down_Z",-Z)):
        poses[name] = {str(d):h for d in (.1,.5,1.,3.,6.,12.,30.,70.)
                       if (h:=hits(moved(drawer,d*unit),peers))}
        print(name, list(poses[name]), flush=True)
    paths = {}
    for label,steps in (
        ("up_then_seam", (3.*Z,-75.*X)),
        ("seam_then_up",(-3.*X,75.*Z)),
        ("outboard_then_up",(6.*X,75.*Z)),
        ("front_then_up",(6.*Y,75.*Z)),
        ("up_then_front",(6.*Z,75.*Y)),
        ("negative_Y_then_up",(-6.*Y,75.*Z)),
    ):
        p = V()
        for travel in steps:
            result = transport(moved(drawer,p),travel,peers)
            paths.setdefault(label,[]).append(result)
            if "stopped" in result:
                break
            p += travel
    proof = {"limit_poses_exact":poses,"tested_doglegs":paths}
    proof["candidate_continuous_straight_exit"] = {
        "inboard_X75":continuous_face_bound(drawer,-75.*X,peers),

    }
    receipt(output,"drawer",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
