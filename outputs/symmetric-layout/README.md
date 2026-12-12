# Ø220 layout with 30 side-mounted coins

Open `O220-Symmetric-Layout-30-Side-Coins.cached.sc` and change `CarrierAngle` to exercise the assembled carriage. The CAD clamps travel to −90° to +90°. At neutral the weight-shift motor, holders, and coins sit below the Y pivot. The model shows packaging envelopes for hardware.

## Changes

- The weight-shift motor is 20.45 mm lower at Z = −50.95 mm. The two holders now sit alongside it at X = ±36.8 mm and Z = −55.9 mm. Each takes 15 of the modeled Ø19.15 × 1.45 mm, 3 g coins. The **30 coins weigh 90 g**.
- Both rear motor pairs sit lower. The pitch pair moved down 15.25 mm to Z = −4.5 mm and the hand pair moved down 1.0 mm to Z = −48.5 mm. The main motor moved upward and forward to clear the lower steering shaft. The shoulder drives and pivot supports were repositioned around its sweep.
- The two driver boards stay above the carriage. The smaller controller and regulator sit lower in the front bay. The overhead frame mounts and crossbars clear the raised side holders at the ends of travel.

## Predicted performance

The model gives **±54.9° peak static side lean** at the carrier endpoints and **0.793 m/s² peak forward acceleration**. The 54-coin layout gave ±52.4° and 0.799 m/s² using the same assumptions. The estimated neutral centre of mass is 10.24 mm below and 2.74 mm aft of the roll axis. Forward acceleration uses centred steering, 90° pitch, a 3:1 drive with 80% efficiency and 0.25 N of rolling resistance. The estimated steering gravity torque is 0.201 N·m at the pivot. The balance uses estimated hardware masses and a symmetric shell mass distribution.

## Local CAD checks

- **Carrier sweep.** The minimum conservative clearance to unrelated fixed hardware is **3.05 mm**, at a shoulder motor beside the moving carriage. The closest board gap is **3.74 mm** and the closest rigid holder-to-motor gap is **3.60 mm**. The ±90° analysis covers every angle using 0.5° intervals padded for motion from the midpoint to either end.
- **Rolling shell.** The modeled interior clears the rolling shell by at least **3.00 mm in space**. The check clips the R6 shell mesh triangles to axial slabs, then expands their radial bounds into neighbouring slabs to account for clearance in all directions. Both shell halves, the seam and interior features are included over every roll angle. The check allows 0.12 mm for tessellation. The tightest shell witness is the right shoulder shaft.
- **Intended fits.** The coin holders have 0.175 mm nominal radial fit clearance and 0.45 mm total axial stack clearance between the end walls. The barrels use 1.45 mm nominal walls. The moving hub and fixed axle form an intended bearing interface. The pack withdrawal envelope retains 1.25 mm with the shell removed, the connector unplugged and the carrier parked.
- **Saved CAD.** The embedded cache checksum matched. The model reopened with zero recomputes and all 52 closed bodies. Body bounds and holder bore volumes matched the layout at the checked poses, including the clamped extremes and neutral reset.

## Remaining work

The hardware inventory follows the R6 Operating cache and `../motor-hardware-selection/selection.json`. The packaging assumes loading and capping the coin holders before installing the carrier. Coin fit, cap fastening, carrier attachment, harness routing, the main drive connection at its new position, gear or coupling fit, physical stops, switch actuation, service access, assembly order, structural sections, elbow travel and powered performance remain open. The clearance results cover the modeled bodies and intended contacts.

`layout.py` regenerates the clearance and balance JSON, `build_review.py` emits the SolidCraft build commands, and `verify_native.py` checks the saved file locally.
