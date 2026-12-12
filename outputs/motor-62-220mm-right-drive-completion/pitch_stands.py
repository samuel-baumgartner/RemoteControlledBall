"""Ground the right relay and stock Pitch motor on separated supports."""
from math import cos, pi, sin, sqrt
from pathlib import Path
import sys

from checkpoint import App, Part, PRIOR, V, X, Y, Z, bounds, box, cyl, fuses, hits, moved, read, read_stock, receipt, rotate, save, seal_keepout, select, single, stage_shape, sweep
from integration import transport
from main import BENCH_PEERS, MAIN_PARTS
from pitch import M, Q, Q0, PITCH_DRIVE, disk
from routes import minus_y_round_cover, y_cylinder
from hand import hex_x

CAP_AXES = ((46.82, -5.75), (46.82, 5.75), (56.04,-5.75), (56.04,5.75))
BED_AXIAL_BANDS = ((45.15,48.5),(54.55,57.45))


def hex_y(x,z,lo,hi,af):
    r = af/sqrt(3.)
    points=[V(x+r*cos(i*pi/3),lo,z+r*sin(i*pi/3)) for i in range(6)]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude((hi-lo)*Y)


def cap_screw(x,z):
    blank = fuses([y_cylinder(-45.00,-43.70,1.35,x,z),
                   y_cylinder(-43.70,-40.87,.80,x,z),
                   y_cylinder(-40.87,-37.25,.625,x,z)])
    return single(blank.cut(hex_y(x,z,-45.01,-44.12,1.20)), "Pitch relay cap screw")


def straddle(frame):
    rails = fuses([
        box(48.045,48.73,-40.86,-34.7,-35.,-2.85),
        box(54.55,57.55,-40.86,-34.7,-35.,-2.85),
        box(48.045,57.55,-41.1,6.75,-36.3,-30.1)])
    beds, caps, screws = [], {}, {}
    for i,(lo,hi) in enumerate(BED_AXIAL_BANDS,1):
        ring = disk(lo,hi,5.06)
        ears = [box(max(lo,45.525),hi,-43.70,-36.9,z-1.85,z+1.85)
                for z in (-5.75,5.75)]
        half = fuses([ring,*ears])
        bore = disk(lo-.015,hi+.015,4.035)
        axes = CAP_AXES[2*(i-1):2*i]
        bed = half.common(box(lo,hi,Q.y,-35.,-8.,8.)).cut(bore)
        cap = half.common(box(lo,hi,-49.,Q.y,-8.,8.)).cut(bore)
        cap = cap.cut([y_cylinder(-43.72,-40.86,.84,x,z) for x,z in axes])
        beds.append(bed)
        caps[f"PitchSplitRelayCap{i}"] = single(cap.removeSplitter(),"relieved relay cap")
        for j,(x,z) in enumerate(axes,1):
            screws[f"PitchRelayCapM2_{i}{j}"]=cap_screw(x,z)
    # Preserve the v95 −X8.20 park and its keyed +X bench exit.
    side_pinion_corridor = cyl(53.65,70.,7.58,-24.0887018289189,-26.7532137171862)
    joins = rails.fuse(beds).cut(
        [disk(lo-.015,hi+.015,4.035) for lo,hi in BED_AXIAL_BANDS] + [side_pinion_corridor])
    stem = single(joins.cut([y_cylinder(-40.89,-37.23,.635,x,z) for x,z in CAP_AXES]
                            + [disk(44.9,45.13,3.27)]).removeSplitter(),"relay support")
    return single(frame.fuse(stem).removeSplitter(),"grounded Pitch straddle"),stem,caps,screws


def motor_holder(ground):
    pilot_plate = disk(37.,40.,18.35,M)
    seat = fuses([
        pilot_plate,
        box(37.,40.4,-86.0,-73.0,23.5,41.5),
        box(39.,45.9,-78.5,-73.0,11.5,32.),
        box(43.2,48.73,-78.5,-72.5,8.5,16.5),
        box(48.045,48.73,-77.,-36.8,-32.2,-28.3),
        box(42.82,44.20,-77.,-72.5,-30.,12.8),
        box(42.82,48.73,-77.,-72.5,-31.4,-28.9),
        # Two pads on the native −Y flat give opposed clock stops.
        box(34.95,37.09,-85.9,-83.50,22.35,25.15),
        box(34.95,37.09,-85.9,-83.50,40.30,43.10),
        box(2.0,37.12,-86.0,-83.55,30.3,35.7),
        box(2.0,5.,-87.25,-85.9,29.65,36.35),
    ]).cut([disk(36.99,40.42,11.29,M),
            cyl(1.58,5.02,.84,-85.95,33.)]).removeSplitter()
    keep_entry = box(1.1,2.0,-86.95,-77.2,29.7,36.3)
    retainer = single(keep_entry.cut(cyl(1.08,2.04,1.06,-85.95,33.)).removeSplitter(),
                      "Pitch rear keeper")
    nut_screw = single(fuses([cyl(.97,4.87,.825,-85.95,33.),
                              cyl(.29,.98,1.88,-85.95,33.)]).cut(
                                  hex_x(V(0,-85.95,33.),.27,.80,1.50)),
                       "Pitch rear M2 screw")
    return single(ground.fuse(seat).removeSplitter(),"grounded Pitch motor holder"),seat,retainer,nut_screw


def main(output):
    names = set(BENCH_PEERS + MAIN_PARTS + PITCH_DRIVE) | {
        "CNCShield1Stock","CNCShield1OpenTray","InstalledV79V78BatterySaddle",
        "SideRStator","SideRRotor","InstalledPiece226","InstalledPiece220","PitchRPart024"}
    doc,stock = read_stock(names)
    App.closeDocument(doc.Name)
    ground = stage_shape("RightBackboneBatteryReceiver")
    fixed_backbone = ground
    bed,cap = (read(PRIOR / (n+".brep")) for n in ("OutputBed","OutputCap"))
    sleeve,bush_rotor = (stage_shape(n) for n in ("PitchRRelayIndexJournal","PitchRRelayShaft"))
    a,b0,c = (stage_shape(n) for n in ("PitchRGenerated18T","PitchRGenerated42T","PitchRIndexed83T"))
    # Keep the tooth forms and full center distances, but reserve X53.80+
    # for the parked SideR pinion. The low radius D spacer restores thrust.
    tire = box(51.04,53.70,-99.,-9.,-35.,54.)
    b = single(b0.common(tire).removeSplitter(), "short-face relay 42T")
    a = single(a.common(box(51.04,53.70,-99.,-9.,0.,66.)).removeSplitter(), "short-face motor 18T")
    def Dspacer(wheel,center,outer,limit):
        section = min(wheel.slice(X,53.69),key=lambda w:w.Length)
        ring = disk(53.69,53.7,outer,center).slice(X,53.69+.005)[0]
        plate = Part.Face([moved(ring,-.005*X),section])
        return single(moved(plate,.010*X).extrude((limit-53.70)*X),"indexed axial spacer")
    input_spacer = Dspacer(a,M,4.16,54.325)
    relay_spacer = Dspacer(b,Q,3.54,54.51)
    relay_spacer = single(relay_spacer.cut(disk(54.315,54.52,2.52)).removeSplitter(),
                          "stepped relay face spacer")

    # Recess the retainer past the v113 lid lip and open only the
    # obstructing shaft surfaces along the aligned 42T and 83T feeds.
    journal_screw = single(fuses([disk(44.82,47.42,.625),
                                   disk(44.55,44.82,1.29)]).cut(
        hex_x(Q,44.54,44.765,.9)), "recessed relay screw")
    ext = disk(44.61,44.87,1.33)
    sleeve = single(sleeve.cut(ext).removeSplitter(),"journal with recessed lock")
    reliefs = []
    for wheel,start,end in ((b,48.64,51.049),(c,48.64,48.799)):
        x = wheel.BoundBox.XMin+.001
        wires = sorted(wheel.slice(X,x),key=lambda w:w.Length)
        rim = Part.Wire(disk(x,x+.001,3.1).slice(X,x+.0005)[0].Edges)
        rim = moved(rim,(-.0005)*X)
        face = Part.Face([rim,wires[0]])
        reliefs.append(moved(face,(start-x)*X).extrude((end-start)*X))
    bush_rotor = single(bush_rotor.cut(reliefs).removeSplitter(),"lead-relieved relay shaft")
    ground,root,caps,screws = straddle(ground)
    ground,holder,keeper,keeper_screw = motor_holder(ground)
    hardware = caps | screws | {"PitchStockMotorKeeper":keeper,"PitchStockMotorKeeperM2":keeper_screw}
    journal = {"shaft":bush_rotor,"journal":sleeve,"journal lock":journal_screw}
    wheels = {"42T":b,"83T":c}
    bushes = {n:moved(stock[n],Q-Q0) for n in ("PitchRPart016","PitchRPart017")}
    motor = select(stock,PITCH_DRIVE[:6])
    operating = select(stock, BENCH_PEERS + ("CNCShield1Stock","CNCShield1OpenTray","InstalledV79V78BatterySaddle",
                 "SideRStator","SideRRotor","InstalledPiece226","MainDrawer","MainPinion","MainStator",
                 "PitchRPart012","PitchRPart013","PitchRPart014","PitchRPart015")) | {
                     "terminal bed":bed,"terminal cap":cap} | motor
    peers = operating | journal | wheels | bushes | {"18T":a}
    bench = select(stock,BENCH_PEERS) | {"terminal bed":bed,"terminal cap":cap,"right frame":ground}
    print("Checking grounded receivers, cap fasteners and motor removal",flush=True)
    cap_paths = {}
    for i,(x,z) in enumerate(CAP_AXES):
        label = f"PitchRelayCapM2_{i//2+1}{i%2+1}"
        fast = screws[label]
        bit = hex_y(x,z,-52.,-44.20,1.16)
        turned_bit = bit.rotated(V(x,0,z),Y,30.)
        cap_paths[label] = {
            "shaft_tool_corridor":hits(y_cylinder(-78.,-45.0,.71,x,z),bench|caps|journal|wheels),
            "fastener_retraction":transport(fast,-24.*Y,bench|caps|journal|wheels),
            "cap_underhead_press":hits(moved(fast,.015*Y),caps),
            "driver_index_and_30deg": [hits(bit,{label:fast}),hits(turned_bit,{label:fast})],
            "M1p6_thread_nominal_length_mm":3.55,
        }
    out = {}
    for name,part in (journal|bushes).items():
        bands = {
            "shaft": [(44.83,57.92,2.491)],
            "journal": [(44.62,45.10,3.231),(45.10,48.68,2.491)],
            "journal lock": [(44.55,44.82,1.291),(44.84,47.42,.626)],
            "PitchRPart016": [(45.15,48.5,4.001)],
            "PitchRPart017": [(54.55,57.45,4.001)],
        }[name]
        out[name] = []
        for lo,hi,r in bands:
            cover = minus_y_round_cover(lo,hi,r,Q.y,Q.z,65.)
            source = part.common(box(lo,hi,-70.,-10.,-30.,30.))
            out[name].append({"axial_band_mm":[lo,hi],
                 "stock_covered":source.cut(cover).Volume < 1e-6,
                 "cover_common":hits(cover,bench)})
    for name,r,lo,hi in (("83T",28.48,48.799,50.751),("42T",28.816,51.049,53.701)):
        cover = minus_y_round_cover(lo,hi,r,Q.y,Q.z,65.)
        out[name] = {"phase_cover_common":hits(cover,bench)}
    motor_stroke = {n:transport(s,-64.*X,{
        "pitch mount":holder,"relay ground":root,"backbone":fixed_backbone,
        **select(stock,BENCH_PEERS)}) for n,s in motor.items()}
    ring_axes = {
        "pilot_shift_at_0p06":{
            str(tuple(d)):hits(moved(stock["PitchRPart004"],d),{"holder":holder})
            for d in (-.06*Y,.06*Y,-.06*Z,.06*Z)},
        "motor_clock_stops":{
            str(d):hits(rotate(stock["PitchRPart"],M,d),{"holder":holder})
            for d in (-1.,0.,1.)},
        "front_face_axial_seat":hits(moved(stock["PitchRPart"],.01*X),{"holder":holder}),
        "rear_keeper_axial_seat":hits(moved(stock["PitchRPart002"],-.025*X),{"keeper":keeper}),
    }
    wheel_assembly = {}
    for n,w in wheels.items():
        bore_band = w.common(disk(w.BoundBox.XMin-.001,w.BoundBox.XMax+.001,5.10))
        wheel_assembly[n] = transport(bore_band,-8.5*X,{"shaft":bush_rotor})
    shaft_pinion = stock["InstalledPiece220"]
    parked_pinion = moved(shaft_pinion,-8.20*X)
    proof = {
        "v95_park_retained_after_lane_relief": {
            "native_pinion":bounds(shaft_pinion),
            "park_common":hits(parked_pinion,{"new frame":ground,"42T":b,"relay spacer":relay_spacer}),
            "park_and_reverse":transport(shaft_pinion,-8.20*X,{"new frame":ground,"42T":b,"relay spacer":relay_spacer}),
            "bench_exit_and_reverse":transport(parked_pinion,35.*X,{"new frame":ground,"42T":b,"relay spacer":relay_spacer}),
            "working_face_width_mm":2.65,
            "physical_gate":"Check 2.65 mm first-stage tooth loads at assembled torque and wear.",
        },
        "spacer_key_and_axial_stop":{
            "input":hits(input_spacer,{"input wheel":a,"rotor":stock["PitchRPart005"],"collar":stock["PitchRPart014"]}),
            "relay":hits(relay_spacer,{"relay 42T":b,"relay shaft":bush_rotor,**bushes}),
            "input_axial_witness":hits(moved(input_spacer,-.025*X),{"input wheel":a}),
            "relay_axial_witness":hits(moved(relay_spacer,-.025*X),{"relay 42T":b}),
        },
        "opposed_D_contacts_after_lead_relief": {
            n:{str(d):hits(rotate(s,Q,d),{"spindle":bush_rotor}) for d in (-5.,0.,5.)}
            for n,s in (wheels|{"detachable journal":sleeve}).items()},
        "installed_added_root_and_hardware_contacts":{
            n:h for n,s in ({"relay root":root,"motor holder":holder}|hardware).items()
            if (h:=hits(s,peers))},
        "moving_drive_against_new_ground":{n:h for n,s in (journal|wheels|bushes|{"18T":a}).items()
                    if (h:=hits(s,{"ground":ground,**hardware}))},
        "exact_V2_operating_keepout_common":{n:h for n,s in
                  ({"relay root":root,"motor holder":holder}|hardware|journal|wheels|bushes|{"18T":a}).items()
                  if (h:=hits(s,seal_keepout()))},
        "mount_support_reactions":ring_axes,
        "grounded_relay_axes_mm":list(Q),
        "cap_fastener_reinsert":cap_paths,
        "split_relay_caps_clear_negative_Y":{
            n:transport(s,-25.*Y,bench|journal|wheels|bushes) for n,s in caps.items()},
        "bench_strip_and_install_the_relay_minus_Y_with_cap_and_drive_motor_out":out,
        "stock_motor_negative_X_and_return_with_Main_removed":motor_stroke,
        "wheel_inboard_axial_D_bore_feed":wheel_assembly,
        "sleeve_and_retaining_screw_inboard_feed":{
            n:transport(s,-12.*X,{"main shaft":bush_rotor})
            for n,s in (("indexed journal",sleeve),("journal lock",journal_screw))},
    }
    proof["reopened_trial_geometry"] = save(output, {
        "PitchGroundedStraddleTrial":ground,"PitchRLeadRelievedRelayShaft":bush_rotor,
        "PitchRRecessedIndexJournal":sleeve,"PitchRRecessedM1p6Retainer":journal_screw,
        "PitchRWorking18T":a,"PitchRWorking42T":b,"PitchRInputFaceSpacer":input_spacer,
        "PitchRRelayFaceSpacer":relay_spacer,
        **hardware})
    receipt(output,"pitch_stands",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
