"""Design and check a removable reduced-head M3 HandL anchor."""
from math import cos, pi, sin, sqrt
from pathlib import Path
import sys

from exact_left import (ANCHOR, ANCHOR_SOURCE, BELT, CARRIER, FRAME, LeftShapes,
                        Part, V, bounds, box, check, localize, moved, summary, volume)
from exact_mini import StageGeometry
from integrate import WORK, digest, doc, read, write

X, Z = -56.75, 36.
RADIUS = 2.48
SCREW_TRAVEL = 30.
SOCKET_AF = 2.
SOCKET_FLOOR = 8.98
FACE = 10.
SEAT = 8.01
SHANK_RADIUS = 1.5
AXIS = V(0.,1.,0.)


def cylinder(radius, start, end):
    return Part.makeCylinder(radius,end-start,V(X,start,Z),AXIS)


def hex_socket():
    radius = SOCKET_AF / sqrt(3.)
    vertices = [V(X+radius*cos(i*pi/3),SOCKET_FLOOR,Z+radius*sin(i*pi/3)) for i in range(6)]
    return Part.Face(Part.makePolygon(vertices+[vertices[0]])).extrude(V(0,FACE + .06 - SOCKET_FLOOR,0))


def design(model, output):
    local = LeftShapes(model)
    stage = StageGeometry(model)
    old = local[ANCHOR]
    radius_tool = cylinder(RADIUS,-1.2,10.06)
    socket = hex_socket()
    revised = old.common(radius_tool).cut(socket).removeSplitter()
    shank = lambda solid: solid.common(cylinder(2.,-1.2,SEAT))
    assert revised.isValid() and len(revised.Solids) == 1
    assert volume(revised.cut(old)) < 2e-7
    assert abs(volume(shank(old)) - volume(shank(revised))) < 2e-7
    assert abs(bounds(revised)[1][1]-FACE) < 1e-7
    geo = {n: stage.shape(n) for n in stage.transfers["anchor_peers"]
           if n not in (ANCHOR, FRAME)}
    geo.update({n:local[n] for n in (FRAME,BELT)})
    # The head cover starts at the bearing face. The small tolerance slab is
    # evaluated separately, with the original bearing interface retained.
    head = cylinder(RADIUS,SEAT+.001,FACE+SCREW_TRAVEL)
    bearing_departure = revised.common(box((-59.5,SEAT,33.25),(-54.,SEAT+.001,38.75)))
    pilot = cylinder(SHANK_RADIUS,-1.12,SEAT+SCREW_TRAVEL)
    drive = cylinder(SOCKET_AF/sqrt(3.)+.025,FACE,68.)
    row = {"archive_sha256":digest(model), "feature_id":543, "source_short_head":digest(ANCHOR_SOURCE),
           "head_diameter_mm":2*RADIUS,"face_Y_mm":FACE,"bearing_Y_mm":SEAT,
           "socket_AF_mm":SOCKET_AF,"socket_depth_mm":FACE-SOCKET_FLOOR,
           "minimum_floor_to_underhead_mm":SOCKET_FLOOR-SEAT,
           "service_axis":"positive Y", "withdrawal_mm":SCREW_TRAVEL,
           "source_stock_at_Y_plus_0p5_against_belt":check(moved(old,(0,.5,0)),geo[BELT]),
           "stock":summary(old), "trial":summary(revised), "peers":{}, "stage":"post-F indexed service"}
    assert .00657 < row["source_stock_at_Y_plus_0p5_against_belt"]["overlap_mm3"] < .00660
    for name, shape in sorted(geo.items()):
        reachable = localize(shape,((X-RADIUS,-1.2,Z-RADIUS),(X+RADIUS,68.,Z+RADIUS)),pad=.08)
        if reachable.isNull() or not reachable.Solids:
            continue
        witness = {label:check(probe,reachable) for label,probe in (
            ("head_sweep",head),("drive_line",drive),("pilot_sweep",pilot),
            ("initial_bearing_departure",bearing_departure))}
        if name == FRAME:
            actual_at_home = shank(old).common(reachable)
            witness["stock_thread_common_mm3"] = volume(actual_at_home)
            witness["pilot_common_outside_original_thread_volume_mm3"] = volume(
                pilot.common(reachable).cut(actual_at_home))
        if name == CARRIER:
            seat = [f for f in revised.Faces if isinstance(f.Surface, Part.Plane)
                    and abs(f.CenterOfMass.y-SEAT) < 1e-7]
            [underhead] = seat
            assert underhead.Area > 10.
            press = moved(underhead,(0,-.01,0)).common(local[CARRIER]).Area
            assert press > 8., press
            witness["bearing_annulus_mm2"]=underhead.Area
            witness["trial_carrier_reaction_mm2_at_0p01_mm"]=press
        row["peers"][name] = witness
        print("HandL anchor", name, witness, flush=True)
    assert set(row["peers"]) >= {FRAME,BELT,CARRIER}, row["peers"]
    row["minimum_guarded_head_corridor_mm"] = min([.08] + [
        w["head_sweep"].get("gap_mm",w["head_sweep"].get("gap_lower_mm",0.))-.001
        for w in row["peers"].values()])
    row["head_and_driver_clear"] = not any(
        w[probe].get("overlap_mm3",0) > 2e-7
        for w in row["peers"].values()
        for probe in ("head_sweep","drive_line","initial_bearing_departure"))
    row["pilot_clear_except_stock_ground_thread"] = (
        row["peers"][FRAME]["pilot_common_outside_original_thread_volume_mm3"] < 2e-7
        and not any(w["pilot_sweep"].get("overlap_mm3",0)>2e-7
                    for n,w in row["peers"].items() if n!=FRAME))
    row["reversible_local_release_pass"] = (
        row["head_and_driver_clear"] and row["pilot_clear_except_stock_ground_thread"])
    revised.exportStep(str(WORK / "HandLAnchorReducedSocket.step"))
    socket.exportStep(str(WORK / "HandLAnchorSocketTool.step"))
    write(output,row)


if __name__ == "__main__":
    design(*(Path(s) for s in sys.argv[1:]))
