# Ø220 right drive completion candidate

The named delta uses the sealed v113 FreeCAD assembly as the sole assembly CAD source. It carries forward the three valid v116 support solids and replaces the integral Main pilots with two removable sleeves. The map gives each neutral world BREP, SHA-256 and source object ID. It distinguishes the independently checked checkpoint geometry from the whole right-drive trial.

[Named delta](delta-map.json) · [Proof ledger](proof-ledger.json) · [Pinned inputs](inputs.sha256) · [Delivery hashes](SHA256SUMS)

## Main and output terminal

- The Main sleeves return from +X with CapR off. The installed native bolts trap the 0.02 mm crowns. Both sleeves retain **78.314878 mm²** of pilot bore area and **16.470 mm²** of thrust land. The native 1.95 mm AF indexed bit fits both stock sockets. The indexed Main pinion gives a **2.609022 mm³** thrust witness at −X0.10 mm. The v97 rear keeper, motor and split-bearing packet paths are checked with the new supports. [Main](main.json) · [Merged checks](combined.json)
- The v116 bed and cap retain the two split bronze Ø17.50 mm Hand seats, native Pitch stop, two docking pilots and +Y72 mm route. The pull fixture uses the existing two anchor passages and has measured opposed bearing reactions. The fixture’s expanding grip and the loaded support require hardware trials. [Terminal and fixture](hand_stack.json) · [Independent bench and bay checks](integration.json)

## Hand

The original stock motor sits at +30° clock and a 72 mm center distance, 22° from +Z. A captured slide provides **3.25 mm** of radial motion, equivalent to **6.50 mm** of free belt path at unchanged pulley wrap. The shoulder screw and machined end of the slot locate the installed maximum. Front pilot, opposed case pads and the removable rear keeper react the motor loads. Main drawer relief retains its original X<0 stock.

- Bench-stage the exact **184 mm 92T** loop over the two half-journals. The original Ø13.82 mm inboard output flange returns as a separately indexed ring before fitting the 39T on the +X3 mm bench stroke. The original captive lock, external output phase, split planes and bronze lands remain indexed. Close the nested bronze and terminal housing after the thrust stack is seated.
- Carry the supported terminal and loop along +Y with both Main sleeves out. Return the sleeves and shoulder bolts at the indexed station. Bring the supported Hand motor and inboard flange in from the seam while the input rim, outer flange and collar are off. Seat the indexed 20T, then the outside flange and collar, from +X. The indexed parts use the same swept volumes in reverse. The slide provides working release without using the frame as a pry point. Relief, rigid feed and geometric flank contacts are covered in the receipts. Closed-loop tension, detent repeatability, flange wear and working belt walk need hardware checks.

[Slide](hand.json) · [Motor and service tools](hand_service.json) · [Exact belt and journal order](hand_stack.json) · [Drive contacts](load_contacts.json)

## Pitch

The relay sits at Y−40.87/Z0. The stock motor and measured 39.293370 mm first center distance give **module 1.309779**. The generated 18T/42T and native 83T/39T profiles clear the modeled **±0.025 mm** center-distance checks. The native 83T is clocked **+0.578313°** on the relocated relay. The first pair has a **2.65 mm** working face to preserve the v95 SideR park. The D-profile spacers support that change axially. The tooth paths and native Motion retain **+83/91** inboard and **−42/47** applied relative to the shoulder.

The supported bare bench order is 42T, 83T and the detachable indexed journal on the common shaft, then seat the bronze and carry the indexed relay in from −Y before the Pitch motor and Main return. The split caps and four indexed M1.6 fasteners close the straddle. The 18T mounts on the stock motor D shaft. The motor holder reacts pilot load, opposing case rotation and axial load at both ends. Seat the 39T and relay at their recorded phase before fitting the input gear. The physical gates include meshed backlash, running fits, loaded journal deflection and the reduced first-stage face capacity.

[Actual tooth profiles](pitch.json) · [Mount, journal and transport](pitch_stands.json) · [Drive contacts](load_contacts.json)

## Battery, converter and integrated checks

- The right saddle stays at X33.90/Y18.13/Z−50.80. The offset M2.5 clamp engages a keyed steel nut over **2.90 mm** nominal thread length. The receiver, nut and shorter head pass the continuous ±90° WS check. The reproduced full coaxial collar contact is **11.905553 mm³** at WS −33.75°. Hardware pullout and printed clamp fit remain open. [Battery](battery.json)
- Remove the converter board and its two root screws before escorting the separate tray **+Z6, +Y2.2, +Z74 mm**. The slim **Ø1.80 mm** tool shaft and original screw lift envelope clear the trial mounts. Actual recess fit and wire handling remain hardware checks. [Merged converter check](combined.json)
- The indexed right bay check uses the supported **+X16, −Z100, −Y180 mm** order and the actual V2 shell parks at **+X133/−X120.85 mm**. The complete drive trial receipt records the merged shell keepout, continuous WS, v95 shoulder and newly moved v96 operands. The eight signed Motion laws are read from the pinned v113 assembly. The loaded hardware and harness consolidation share interfaces with sibling work. [Loaded transfer](combined.json) · [Partly staged transfer](integration.json)

## Remaining rigid bench transition

The first interdependent strip remains open. The Main drawer travels −X75 mm in the cleared bench state, while the installed Hand case catches the first −X2 mm of the drawer stroke. Releasing the Hand motor first catches the original drawer toe at X−0.92 to +1.991 mm. The alternate full-stroke relief clears both motors and removes **46.468 mm³** from the upper Main register zone, including **2.195 mm³** inside the Ø3.04 mm thread-wall probe. The mapped drawer preserves the original register and X<0 toe. The combined trial therefore establishes the assembled geometry, indexed v95 shoulder and loaded v96 transfer within the checked peer set. The complete bare-to-assembled order and reverse still need a datum-preserving release at this shared interface. [Ordered bench trials](order.json) · [Hand-first contact](hand_service.json) · [Alternate relief measurements](drawer_candidate.json)

## Replay on pop-os

```sh
outputs/motor-62-220mm-right-drive-completion/run.sh --verify
outputs/motor-62-220mm-right-drive-completion/run.sh --replay
```

Pass a phase as a second argument to replay only its receipt. The runner uses the pinned FreeCAD 1.1.4 and OCCT 7.8.1 runtime. Each phase runs with the rest of the checkout read-only.
