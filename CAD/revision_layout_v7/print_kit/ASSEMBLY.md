# V7: existing-mass balance, centered main motor, screw-free assembly

This kit repositions the existing main motor, battery and ESP board. It uses no
new fixed ballast coins, cassette or coin cover. The existing moving coins stay
in the two useful lower banks: 16 × 10 Rp on each side. The V2 printed shells,
selected 8 × 22 × 7.5 mm bearings, pole interfaces and gear ratios stay matched.
Use the matching native CAD and complete bed-oriented STL kit together.

The main motor body is centered in the CAD's X direction; its front face moves
from X30 to X19.5520684 mm. The real metal shaft remains 23.5 mm. The same printed
main pinion has a longer keyed hub, and its teeth remain in the original shell
ring plane. No purchased shaft extension, grub screw or separate coupler is
needed. The main key has a wider 2.8 mm axial bearing surface and matching guide.
The stock main motor is clocked a quarter turn so its connector faces the
open angled insertion mouth. Ordinary upper and lower
2.5 mm wall tongues replace the former thin transverse latch support. Their
hook datum X10 mm remains fully across the centered motor body. The broad
thrust key stays near fixed X40 on the longer hub, clear of the switch mounts.

1. Print the 28 supplied STLs in their supplied bed orientations. Reuse the existing matched V2 shell halves. The frame prints X-up. Its transverse
   motor/PCB supports and winding lips require supports; remove these with the
   motor bays, board openings and fixed battery mouth empty. The fixed sleeve
   opens from world −Z. The main pinion prints its outer gear face down, with
   the keyed bore through-open. Remove supports from both ends before fitting
   the stock shaft. The sun key prints flat on its broad face; its arms and finger loop form an open profile with no captive support. The new transverse stub neck/head require removable supports in the X-up frame, accessible from +Y before fitting sun/key. Output extensions print tip-down with the 1.6 mm split open
   at the bed; both head tips begin on the bed. Do not seal a support into any
   socket or narrow flexure gap.
2. Insert each bare side motor from above through its hatch. Slide its pinion
   axially onto the stock shaft from the outer pole. Fit the released side lids;
   their integral forks retain the pinion waists. Leave the main thrust key off.
   The larger frame supports must not be used as a lever while fitting a lid.
3. Bench-fit the main pinion on its stock motor shaft. Insert the pair toward
   its seat along world (0,+0.766,−0.643), with its connector facing the open angled entry, holding both wall tongues outward by 1.8 mm at their hook faces. The modeled release keeps the complete 2.5 mm tongue material joined to its fixed root. CNC must be off for this service step. Fit the main thrust key from +Y toward −Y after the motor
   is seated. Its open guide and exposed release leaf provide removal access;
   release the key and withdraw toward +Y before removing the main module.
4. On the bench, insert the WS pinion into the empty cradle from below (−Z).
   Align the shaft D flat and insert the bare WS motor axially from the rear
   (−Y), into the already located pinion. This sequence keeps the motor above
   the lower hooks and needs no large hook spreading. Load 16 existing 10 Rp
   coins into each lower bank and fit both broad covers. Hold the motor against
   its front seat while sliding the loaded cradle from +Y onto the fixed stub.
   Slide the fixed keyed sun from +Y through its open D bore. Fit the separate
   broad sun retainer from +Z, spreading each exposed tip 0.3 mm around the
   3.6 mm neck, then release. Its 13.2 mm arms remain joined to the fixed upper
   bridge and finger loop; the relaxed 3.2 mm mouth prevents escape. The solid
   4.8 mm head captures it axially. This replaces the old short split ridge.
   The fixed frame then forms the motor rear axial backstop through the whole swing.
   Insert switches from +Y with their keepers off, then fit their keepers with
   the exposed top leaves released. The WS pivot remains at X0; shifting the
   fixed battery does not move that pivot or its matching gear axis.
5. Fit ESP with its exposed side catch released +X0.9 mm: enter from −Y with a 2 mm lift, slide to its seat, then lower those 2 mm. For removal lift 2 mm and withdraw straight −Y; no pivot is required. Fit the
   stepdown from −X with CNC still off, releasing the long rail outward 1.2 mm
   (world −Y/+Z). Fit CNC last from −X while releasing its positive-Y catch
   outward 1.4 mm. For service, remove CNC before stepdown. Remove the main drive before lifting
   either side lid; unwind its cable before withdrawing the motor. Board and cable
   loads use the rigid frame rib and roots; the motor latch flexure remains
   separate from that load path.
6. Orient the battery with its short lead-exit face up. Lay its preconnected
   leads sideways through the broad rear −Y notch before seating the pack; no
   plug passes through a roof hole. Insert upward from −Z; the existing +X sleeve tongue retains it.
   Release that tongue +X1.2 mm for removal downward. Fit the fixed XT60 pair
   with its lower hanger off, then fit the hanger. Remove the hanger and unplug
   before removing the battery. Route the leads through the open rear notches with
   slack and a smooth arch; keep them clear of the latch and moving cradle.
   The checked route uses a conservative 6 mm outer envelope for two 3 mm leads, a smooth arch with more than 10.5 mm minimum individual centerline bend radius, and about 75 mm modeled path plus 10 mm service slack. Provide about 85 mm free length from the upper short-face exit to the XT60 cable entry. The stock free lead length has not been measured; verify the actual pack reaches without tension before assembly.
7. Before closing either shell, wind connected cables around the single-piece
   stadium bobbins. Lower a loose wrap around the outside lip and tighten below
   it. No connector passes through a printed hole, and there is no small loose
   winding strap. Keep all wires outside the measured moving-part envelopes.
8. Fit bearings/adapters, close the unchanged V2 seam, fit thrust spacers and
   fit the external arms last. Pinch each integral output head about 0.75 mm at
   its free tip (0.6 mm at the retaining shoulder), slide the keyed arm past the
   released 4.8 mm head through the 5.2 mm throat, and release. The relaxed 6 mm
   head captures the arm and passes the 8 mm bearing bore. No assembly screw,
   nut, glue, tapping or metal shaft modification is needed.
9. Restart FreeCAD once after updating its installed BallGen add-on. Open the
   matching native and use `CAD/macros/v7_v8_motion.FCMacro`. Component colors
   and real coupled motion remain enabled, including −90°…+90° weight shift.

The balance prediction includes both asymmetric V2 shell halves at their saved
centers, all existing hardware and printed parts, the 32 moving coins, and wire
mass estimates. It is a nominal static model; actual print infill, battery and
board masses and wire placement require bench calibration. Do not add coins to
compensate for a layout error. Physical fit, snap force, fatigue, motor torque
and powered running remain prototype checks; the CAD checks do not establish
material strength or fatigue life.

For WS service, open the shells, disconnect and unwind its lead, support the
motor against its cradle, spread both sun-key tips 0.3 mm and lift the key
toward +Z by its finger loop. Remove the fixed sun toward +Y. Withdraw the supported loaded cradle toward +Y before sliding the
motor rearward (−Y) out of its pinion. The motor is axially retained by the frame
when installed; keep holding it while the cradle is off the stub. Remove the main
drive and CNC before lifting a side motor or lid, and remove CNC before stepdown.
