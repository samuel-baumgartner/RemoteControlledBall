"""Bind the actual guarded stock solids and the analytic lane start in space."""
from math import dist, pi
from context import BASE, FIXED, RECIPES, SOURCE, WORK, digest, read, write
from exact_left import Part, V, bounds, volume
from lane_family import Lane, endpoints, geometry_rows
from wire import PAD, route_solid
from integrate import MINI

def equivalence(actual, expected):
    assert actual.isValid() and actual.isClosed() and len(actual.Solids) == 1
    assert expected.isValid() and expected.isClosed()
    # A common check detects a displaced path even when its length,
    # bounding box, endpoints and volume happen to be equal.
    a, b = volume(actual), volume(expected)
    common = volume(actual.common(expected))
    residual = abs(a-common) + abs(b-common)
    bbox = max(abs(u-v) for p,q in zip(bounds(actual), bounds(expected), strict=True)
               for u,v in zip(p,q,strict=True))
    assert residual < 2e-5 and bbox < 5e-7, (a,b,common,residual,bbox)
    return {"symmetric_difference_mm3": residual, "bounds_delta_mm": bbox}

def cap(shape, center, axis, radius):
    matches = [face for face in shape.Faces if isinstance(face.Surface,Part.Plane)
               and dist(tuple(face.CenterOfMass),center)<5e-7]
    face, = matches
    assert abs(face.Area-pi*radius**2)<5e-7
    normal=face.Surface.Axis
    assert min((normal-V(*axis)).Length,(normal+V(*axis)).Length)<5e-7
    return list(center)

def actual(name):
    return Part.read(str(WORK/"handoff"/f"{name}.step"))

def main():
    native = read(WORK/"handoff-native.json")
    exact = read(BASE/"receipts/Mini560-lanes-exact.json")
    knots = read(RECIPES)
    assert knots[0]["translation_mm"] == [0,0,0]
    result = {}
    pad=read(MINI/"continuous-replay.json")["wire_route"]
    for side, info in geometry_rows(SOURCE):
        lane = Lane(SOURCE, side, info)
        rows = knots[0]["lanes"][side]["recipe"]
        start, _, initial, _ = endpoints(rows[0])
        _, end, _, final = endpoints(rows[-1])
        source_start, source_tangent, prefix_length = info["prefix"][3]
        assert dist(start,source_start) < 1e-8 and dist(initial,source_tangent) < 1e-8
        assert dist(end,info["seam"]) < 1e-8 and dist(final,(1,0,0)) < 1e-8
        pieces = [route_solid(x) for x in rows]
        if side == "B":
            pieces[6:12] = [Part.makeCompound(pieces[6:12])]
        assert len(pieces) == 13
        stock = [Part.read(str(WORK/"handoff"/f"Converter {side} section {i:02}.step"))
                 for i in range(3,16)]
        same = {f"{i:02}":equivalence(s,p) for i,(s,p) in enumerate(zip(stock,pieces,strict=True),3)}
        checkpoint = Part.read(str(BASE/"geometry"/f"Mini560-lanes-00-{side}.brep"))
        assert len(checkpoint.Solids) == len(rows)+5
        jackets = {}
        for i,s in enumerate(checkpoint.Solids[-5:],1):
            name = f"Mini560 {side} jacket {i:02}"
            jackets[name] = equivalence(Part.read(str(WORK/"handoff"/f"{name}.step")),s)
        caps = {f"section 02 end":cap(actual(f"Converter {side} section 02"),start,initial,PAD),
                f"jacket 01 start":cap(actual(f"Mini560 {side} jacket 01"),end,final,PAD),
                f"jacket 05 end":cap(actual(f"Mini560 {side} jacket 05"),info["target"],final,PAD),
                f"pad exit 01 start":cap(actual(f"Mini560 {side} pad exit 01"),info["target"],final,.25),
                f"pad exit 03 end":cap(actual(f"Mini560 {side} pad exit 03"),pad[side]["pad_mm"],
                                       pad[side]["end_tangent"],.25)}
        length = prefix_length+lane.budget+info["tray_jacket"]+info["formed"]
        result[side] = {"cut_mm":length, "land":"IN−" if side=="A" else "IN+",
                        "fixed_prefix_names":[n for n in FIXED if f" {side} " in n],
                        "fixed_prefix_mm":prefix_length,
                        "section_03_start_mm":list(start), "section_03_tangent":list(initial),
                        "jacket_01_seam_mm":list(end), "jacket_01_tangent":list(final),
                        "jacket_exit_mm":info["target"], "pad_terminal_tangent":info["pad_axis"],
                        "actual_native_terminal_caps_mm":caps,"flex_common_checks":same, "jacket_common_checks":jackets}
    assert exact["station_results"][0]["between_variable_lanes"]["min_gap_or_bound_mm"] > .001
    write(WORK/"handoff-exact.json", {"archive_sha256":digest(SOURCE),"recipe_sha256":digest(RECIPES),
          "native_readback_sha256":digest(WORK/"handoff-native.json"),
          "prepared_shell":native["prepared"]["InstalledPiece292"]["bbox"],
          "guarded_diameter_mm":3.7,"radius_mm":8,"lanes":result,
          "neutral_handoff":"The prepared analytic route occupies the installed route. The conversion at neutral is the identity in space. The tray guides stay assembled."})
    print("Padded neutral occupied solids match at both flex spans and all ten tray-side jackets.", flush=True)

if __name__ == "__main__":
    main()
