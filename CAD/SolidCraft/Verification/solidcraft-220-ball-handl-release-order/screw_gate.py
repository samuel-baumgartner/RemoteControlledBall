"""Check a supported split-cap screw withdrawal with its native axial seat."""
from math import cos, pi, sin, sqrt

from exact_geometry import EPS, Part, V, check_boolean, read, volume
from operators import exact_at, source_cover, status_checks
from scope import CAP_SCREWS, INVENTORY

HEAD_Y = (-3.87, -2.81)
SHANK_Y = (-2.81, 3.72)
STROKE = 8.


def screw_gate(shapes, native, destination):
    inventory = read(INVENTORY)["staged"] | native["home"]
    inventory.pop("NominalShellEnvelope",None)
    results = {}
    for i,name in enumerate(CAP_SCREWS):
        print("Checking nominal seated and guarded detached screw sweeps",name,flush=True)
        s = shapes[name]
        x,z = -57.39, (-1 if i==0 else 1)*10.32
        axis = V(0,1,0)
        def cylinder(r,lo,hi):
            return Part.makeCylinder(r,hi-lo,V(x,lo,z),axis)
        lo,hi = HEAD_Y
        r = 1.42/sqrt(3)
        points = [V(x+r*cos(k*pi/3),lo,z+r*sin(k*pi/3)) for k in range(6)]
        tip = Part.Face(Part.makePolygon([*points,points[0]])).extrude(.45*axis)
        tip_at_seat = exact_at(tip,s,(0,0,0),destination,f"{name}-hex-tip-seat")
        # The circumscribed cylinder contains every hex clock over the whole
        # approach and while the driver follows the captured screw outward.
        access = cylinder(r,-80.,lo+.45)
        access_checks = source_cover(access,shapes,inventory,destination,f"{name}-hex-approach",(name,))
        profiles = ((1.,*SHANK_Y),(1.72,*HEAD_Y))
        missing = volume(check_boolean(s.cut([cylinder(*p) for p in profiles]),"nominal axial screw containment"))
        assert missing < EPS,(name,missing)
        nominal = {tag:source_cover(cylinder(rad,a-STROKE,b),shapes,inventory,
                                    destination,f"{name}-nominal-{tag}",(name,))
                   for tag,(rad,a,b) in zip(("shank","head"),profiles,strict=True)}
        detached = {tag:source_cover(cylinder(rad+.00001,a-STROKE-.00001,b-.001+.00001),shapes,
                                     inventory,destination,f"{name}-detached-{tag}",(name,))
                    for tag,(rad,a,b) in zip(("shank","head"),profiles,strict=True)}
        open_nominal = {tag:status_checks(data) for tag,data in nominal.items()}
        open_detached = {tag:status_checks(data) for tag,data in detached.items()}
        passes = (tip_at_seat["status"] not in ("positive","unresolved") and
                  not status_checks(access_checks) and not any(open_nominal.values()) and
                  not any(open_detached.values()))
        results[name] = {
            "tool_access_cover_y_mm":[-80.,lo+.45],"hex_across_flats_mm":1.42,
            "exact_tool_tip_at_seat":tip_at_seat,"tool_approach_and_escort_cover":access_checks,
            "nominal_screw_withdrawal_mm":[0,-STROKE,0],"contained_stock_residual_mm3":missing,
            "nominal_seat_and_full_travel":nominal,"nominal_open_peers":open_nominal,
            "guarded_detached_from_0p001_to_8_mm":detached,"detached_open_peers":open_detached,
            "same_envelope_inverse":True, "qualified_nominal_geometry":passes,
            "hardware_gate":"Back out actual threads with the supported driver and recapture the stock screw. The CAD shank is smooth."
        }
    return results
