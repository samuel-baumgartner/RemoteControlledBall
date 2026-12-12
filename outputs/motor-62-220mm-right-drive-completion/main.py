"""Install the removable Main sleeves into the v116 backbone."""
from math import cos, pi, sin, sqrt
from pathlib import Path
import sys

from checkpoint import App, Part, PRIOR, V, X, Y, Z, bounds, cyl, hits, moved, read, read_stock, receipt, rotate, save, select, sweep
from opening import STATIONS, remove_locators, side_feed
from probe import BOLTS, CAP, KEEPER, MAIN_MOTOR, PINION
from routes import main_pinion_translation
from sections import direct_belt
from side_port import area_probe, native_seats

BENCH_PEERS = ("InstalledPiece218", "InstalledPiece221", "InstalledPiece222", "SwitchPlunger")
MAIN_PARTS = ("AxialRightBayFrame", "MainDrawer", *BOLTS, *CAP, *KEEPER, *MAIN_MOTOR, *PINION)


def read_socket(bolt,y,z):
    head = bolt.BoundBox.XMax
    pivot = V(0.,y,z)
    rows = {}
    for af in (2.45,2.25,1.95,1.45):
        r = af/sqrt(3.)
        base = [V(head-.65,y+r*cos(i*pi/3),z+r*sin(i*pi/3)) for i in range(6)]
        bit = Part.Face(Part.makePolygon([*base,base[0]])).extrude(2.*X)
        phases={str(d):hits(rotate(bit,pivot,d),{"stock fastener":bolt}) for d in (0.,5.,10.,15.,20.,25.,30.)}
        rows[str(af)]=phases
        if any(not h for h in phases.values()) and any(bool(h) for h in phases.values()):
            break
    return rows


def main(output):
    doc, stock = read_stock(set(BENCH_PEERS + MAIN_PARTS))
    App.closeDocument(doc.Name)
    ground, sleeves = remove_locators(read(PRIOR / "Backbone.brep"))
    bed, cap = (read(PRIOR / (name + ".brep")) for name in ("OutputBed", "OutputCap"))
    solids = {"RightBackboneOpenMain": ground} | {
        "MainLocator" + str(i): sleeves[name] for i, name in enumerate(BOLTS, 1)}
    belt = direct_belt(22.)
    peer = select(stock, BENCH_PEERS) | {"backbone": ground, "output bed": bed, "output cap": cap}
    cases = {}
    for name, y, z in STATIONS:
        sleeve = sleeves[name]
        bolt = stock[name]
        limit = bolt.BoundBox.XMin
        # The original shoulder bolt uses the same indexed X line after
        # clearance of the sleeve into the receiver. Leave the socket and
        # full-width bolt head as separate continuous entry covers.
        head_start = bolt.BoundBox.XMax - 2.31
        head = cyl(head_start, 120., 3.06, y, z)
        driver = cyl(bolt.BoundBox.XMax, 120., 1.45, y, z)
        clean = peer | {"padded belt": belt, "MainDrawer": stock["MainDrawer"]}
        cases[name] = {
            "sleeve_at_seat": hits(sleeve, clean | {name: bolt}),
            "sleeve_axial_install": sweep(sleeve, 32.*X, clean),
            "native_bolt_axial_install": sweep(bolt, 32.*X, clean | {"sleeve": sleeve}),
            "head_and_driver_from_plus_X": {"head": hits(head, clean), "driver": hits(driver, clean)},
            "head_crown_preload_at_0p02_mm": hits(moved(bolt, -.02*X), {"sleeve": sleeve}),
            "receiver_shoulder_press_at_0p02_mm": hits(moved(sleeve, -.02*X), {"backbone": ground}),
            "native_bolt_X_min_mm": limit,
            "native_head_actual_socket_clocks":read_socket(bolt,y,z),
        }
    paths = {}
    for label, names, d in (
        ("rear_screws", KEEPER[1:], -24.*X),
        ("rear_keeper", KEEPER[:1], -26.*X),
        ("stator_and_rotor", MAIN_MOTOR, -68.*X),
        ("upper_cap_screws", CAP[1:], 22.*Z),
        ("upper_cap", CAP[:1], 65.*Z),
        ("pinion_packet", PINION[1:], 65.*Z),
    ):
        paths[label] = {name: sweep(stock[name], d, peer | sleeves) for name in names}
    paths["pinion_packet"][PINION[0]] = main_pinion_translation(
        stock[PINION[0]], Part.makeCompound([ground, *sleeves.values()]))
    old_faces = native_seats(stock["AxialRightBayFrame"], *[stock[n] for n in BOLTS])
    seats = area_probe(Part.makeCompound(list(sleeves.values())), old_faces)
    assert all(s["bore_face_common_mm2"] == 78.314878
               and s["0_001_mm_thrust_slice_common_mm2"] == 16.47 for s in seats.values()), seats
    receipt(output, "main", {
        "reopened": save(output, solids),
        "indexed_stock_seats_mm2": seats,
        "indexed_pinion_thrust_at_negative_X_0p10": hits(
            moved(stock["MainPinion"], -.10*X), {"spine": ground}),
        "locator_native_bolt_and_tool_routes": cases,
        "continuous_padded_loop_plus_Y_with_sleeves_and_drives_removed": hits(side_feed(), peer),
        "v97_paths_with_locator_pair_and_terminal_against_named_supports": paths,
    })


if __name__ == "__main__":
    main(Path(sys.argv[1]))
