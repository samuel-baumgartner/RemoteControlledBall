"""Local sections to size detachable brackets before any full assembly replay."""
from pathlib import Path
import sys

from checkpoint import App, Part, PRIOR, V, X, Y, Z, bounds, box, cyl, hits, moved, read, read_stock, receipt, select
from atlas import surfaces
from sections import short_hand, direct_belt
from continuity import around_y


def main(output):
    names = {"AxialRightBayFrame", "MainDrawer", "MainPinion", "MainStator",
             "InstalledPiece218", "InstalledPiece221", "InstalledPiece222", "SwitchPlunger",
             "ConnectedTrialFrame", "CNCShield1OpenTray", "CNCShield1Stock",
             "InstalledV79V78BatterySaddle", "BatteryStock", "BatteryMountScrew001",
             "InstalledPiece325", "WSBenchMotorKeeper", "PitchRPart024", "StepdownOpenTray"}
    names |= {"HandRPart", "PitchRPart"}
    names |= {f"HandRPart{i:03}" for i in [*range(1, 7), 9, *range(10, 28)]}
    names |= {f"PitchRPart{i:03}" for i in range(1, 24)}
    doc, stock = read_stock(names)
    App.closeDocument(doc.Name)
    ground = read(PRIOR / "Backbone.brep")
    motor, pulleys, axis = short_hand(stock)
    hand = motor | pulleys
    peers = select(stock, ("MainDrawer", "MainPinion", "MainStator", "InstalledPiece218",
                           "InstalledPiece221", "InstalledPiece222", "SwitchPlunger",
                           "ConnectedTrialFrame", "StepdownOpenTray", "CNCShield1OpenTray",
                           "CNCShield1Stock", "InstalledV79V78BatterySaddle"))
    peers["frame"] = ground
    u = V(0, axis.y/72., axis.z/72.)
    release = {d: {n: h for n,s in hand.items() if (h := hits(moved(s,-d*u),peers))}
               for d in (.5, 1., 1.5, 2., 2.5, 3., 4., 5.)}
    collar = Part.makeCylinder(3.04, 3.2, V(33.90,18.13,-50.80), Z)
    screws = {"stock screw":stock["BatteryMountScrew001"]}
    for cut in (18.95,19.1,19.2,19.3,19.4,19.5):
        screws[str(cut)] = collar.common(box(30.,38.,13.,cut,-50.81,-47.59))
    poses = {}
    for phi in (-90.,-60.,-47.,-40.,-37.5,-35.,-33.75,-32.5,-30.,-27.5,-23.,0.,30.,60.,90.):
        ws = stock["InstalledPiece325"].copy()
        ws.Placement = around_y(phi,False).multiply(ws.Placement)
        if found := hits(ws,screws):
            poses[phi] = found
    window_bounds = ((36.90,40.2,-19,55,-20,105),(40.2,46.2,-19,55,-20,105),
                     (44.,57.5,-75,-4,-34,8),(30.,42.,-86,-34,-21,43))
    windows = {}
    for a in window_bounds:
        window = box(*a)
        items = peers | hand | {n:stock[n] for n in ("PitchRPart", "PitchRPart004", "PitchRPart005",
                                                       "PitchRPart024", "InstalledPiece325")}
        windows[str(a)] = {n:bounds(p) for n,s in items.items()
                           if s.BoundBox.intersect(window.BoundBox)
                           and (p:=s.common(window)).Solids}
    receipt(output, "screen", {
        "sections": {n: surfaces(s,Part.Cylinder) for n,s in stock.items()
                     if n in ("HandRPart","HandRPart004","PitchRPart","PitchRPart004",
                              "PitchRPart009","PitchRPart010","PitchRPart011","PitchRPart012",
                              "PitchRPart016","PitchRPart017","PitchRPart018","PitchRPart019",
                              "PitchRPart020","BatteryMountScrew001","InstalledV79V78BatterySaddle",
                              "HandRPart018","HandRPart019","HandRPart009","HandRPart012",
                              "HandRPart013","MainShoulderBolt1")},
        "hand_release": release, "battery_WS_exact_clocks": poses, "local_windows": windows,
        "native_belt_end_length_mm":stock["HandRPart010"].BoundBox.XLength,
    })


if __name__ == "__main__":
    main(Path(sys.argv[1]))
