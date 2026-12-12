# V7 screwfree assembly

The validated screwfree revision is **promoted** to `Ball_v7.FCStd`
(SHA256 `8a5d56eb5d3840f063b9a0bd367bc223c593f4b579c45d13396b8011afd66a48`).
All final CAD, small-hardware, access, GUI and print checks passed. Use the
published `print_screwfree_v7` kit and its matching ZIP. Historical `print_v7`
exports belong to older revisions.

The model contains 34 individually printable parts and the 14 original
hardware models. The complete kit is in `print_screwfree_v7`:
32 bed-oriented STLs, their manifest, and a print-kit report. Reuse the two
already printed V2 shell halves. Seven unchanged parts are marked as optional
reuse if you already have them: the arms, spacers, pole adapters and fixed sun.
No added screws, grub screws or tapping are required.

Colors remain visible with the transparent shells. The saved motion controls
couple each gear, shaft, arm and keeper; the coin banks, covers and WS motor
follow the same cradle. Independent fresh GUI testing of this exact candidate passed all 88 proxies,
saved source revisions/caches, actual coupled controls, coins, colors and camera.
The document stayed free of Invalid/Error states through Apply and Cancel.
Restart FreeCAD once after updating the generator, then use
`macros/v7_v8_motion.FCMacro` for the motion panel.

The coin arrangement now has two lower banks of 16 existing 10 Rp coins at
X ±33, Z −33 mm. The old 66 coins included 24 at Z −26, 24 at zero and 18 at
Z +24 mm. The upper bank cancelled 69.23% of the lower bank's useful moment.
The new layout reduces coin mass from 198 g to 96 g while increasing net first
moment from −192 to −1056 coin·mm: **5.5 times the useful moment**. Coin COM
moves from Z −2.9091 to Z −33 mm. At zero swing both layouts have zero torque;
the coin torque coefficients are 0.00564863 and 0.0310675 N·m, multiplied by
sin(swing). These are coin-only figures, not the complete ball's equilibrium.
The [Swiss National Bank](https://www.snb.ch/de/the-snb/mandates-goals/cash/coins)
specifies 3.00 g per 10 Rp coin.

1. Print the terminal parts in the kit's orientations. Remove every support
   before fitting hardware. The frame, caps, lids, cradle and external extension
   shoulders require supports; they are not advertised as support-free. The
   exact layer findings and removal routes are in
   `validation_v7_screwfree/access_v5/support_access_review.json`, including all
   17 frame islands and the open CNC support channels. The flat main key, arm keepers and cable straps have no
   islands or overhangs in the independent layer check.
2. Leave shells, caps, output gears, lids, main module and main key off. Lower
   each **bare side motor from above** through its open hatch. Then slide its
   input pinion axially onto the stock shaft from the corresponding outside
   pole. The complete motor-plus-pinion assembly does not use the top route.
3. Press the two long lid leaves inward and lower each lid vertically. The
   right leaves release toward +Y; the left leaves release toward −Y. Their
   localized barbs catch beneath real frame counterfaces. The lid feet retain
   the motor, and its integral fork captures the side pinion's hub waist.
4. Fit the main pinion onto its motor outside the frame. Insert this module
   **from angled front/top**, world direction (0, −0.766, +0.643), moving toward
   its seat along (0, +0.766, −0.643). Spread only the two motor retaining lips.
   The main thrust key must remain off during side-motor/lid installation.
5. After the main motor seats, press the exposed upper leaf on the flat main
   key and slide the key **from +Y toward −Y** into its open receiver channels.
   Its shoulder stops inward movement; its barb prevents withdrawal; its
   U-fork captures the pinion waist. A 1.3 mm probe reaches the release window
   from above. Release the leaf and withdraw +Y before removing the main
   motor. The fixed receivers sit outside the entire side-motor/lid approach.
6. Insert each side output gear and shaft axially, then fit its cap. The two
   opposing cap catches at 90°/270° are released from outside with the shell
   off. The internal side-gear plane moves 1 mm, while bearing outer faces
   stay at ±94 mm and arm inner faces at ±100.5 mm.
7. Outside the frame, insert the WS motor with its pinion into the cradle from
   below, spreading only its retaining hooks. Hold the motor against its front
   plate until the cradle is seated; the fixed frame supplies the rear axial
   stop. Load 16 coins into each full
   rear bore and snap on the two covers. The closed floors lie beyond the
   actual final coins, with 0.2 mm clearance. The 19.75 mm bores remain open
   through the cradle back; a measured 19 mm corridor allows coin loading and
   floor-support extraction before hardware is fitted. Slide the loaded
   cradle into the frame from +Y, then fit the fixed sun to its keyed stub
   until its existing split snap engages.
8. Fit each unchanged stock switch from +Y through its open floor channel;
   no extra plunger travel is required for insertion. Slide its separate front
   keeper from +Y toward -Y with the long top leaf lifted. The side toes enter
   keyed grooves, then the top barb clicks into its groove. Its exposed rear
   paddle releases toward +Z; use the open central bay, with electronics removed
   for service. The switches now meet intact cradle wall at local Z -27 mm,
   6 mm above the original coin-bore opening.
9. Fit the CNC board from -X while releasing the positive-Y rail leaf outward
   1.4 mm. Fit the ESP from above along its board rails while holding its exposed
   side leaf outward +X by 0.9 mm, then release the top-edge catch. The rear spine
   carries this leaf outside the side-motor insertion column. The CNC opening
   leaves 1.6 mm print gaps and straight 1.3 mm support-pick access from above;
   an additional 2.6 mm integral bridge bypasses the old left PCB-support crossing.
   Fit the step-down board in its existing rail mount and snap the battery home.
10. Slide the unchanged XT60 assembly up from below (-Z), with its lower gate
   off. Fit the removable lower hanger
   gate. It supports the modeled connector's existing 12 x 6 mm tail shoulder.
   Before unplugging either half, spread both bottom jaws 0.3 mm, slide the gate
   -Y by 10 mm and lower it clear. The gate's exposed upper hooks need local
   supports in the supplied bottom-face-down print orientation.
11. Fit the current V2 bearings and pole
   adapters to the shell halves, slide the shells over the headless extension
   tips, and close the unchanged seam. Fit thrust spacers, keyed arms and the
   separately printed C keepers. The 4.8 mm maximum extension tip passes the
   5.2 mm arm throat and 8 mm bearing bore; the keepers install and release
   radially. Nominal total spacer end play is 0.2 mm.
12. With each strap removed, lay the existing cable down onto its open pegs
   from above, wind slack in a figure eight, then fit the removable open strap
   for inversion retention. There is no permanent enclosing roof. Checked
   top-entry corridors are 1.9 mm for 1.3 mm motor cable and 2.6 mm for the
   configured 2 mm main cable. Remove straps sideways before rerouting.

The switch keeper has a 15.3 x 0.7 mm exposed leaf with about 1.35 mm
free-paddle travel (about 0.6% estimated surface strain). Its 0.4 mm barb
projection needs a calibrated short bridge or a tiny support, removed while
the keeper is loose; there is no closed support pocket.

The long side-lid leaves are 12 × 0.8 mm with 1.3 mm tip release; the simple
cantilever surface-strain estimate is about 1.1%. The main key's 17 × 1.4 mm
leaf has about 1.33 mm free-tip travel and a similar estimate of about 1.0%.
These are design estimates, not material or fatigue test results. Printed fit,
support breakaway, repeated flexing, motor torque, wiring and real operation
still require physical testing. All four stators have positive capture in six
translation directions and against ±1° body twist. Side and main motors block
within the 0.5 mm test displacement; the WS rear plane has nominal 0.5 mm
clearance and blocks at the 1 mm test displacement in all 11 sampled swing
poses. Other WS directions block at 0.5 mm. Keep the ball at neutral WS swing for assembly
and disassembly.

All stock motor shafts remain 23.5 mm. The current V2 bearing interface is
8 × 22 × 7.5 mm; the already printed 24 × 5 mm pole seats and both shell halves
remain unchanged. Drive ratios stay 75:15 (5:1) for the arms, 60:20 (3:1) for the
main drive and 51:15 for weight shift. Controller calibration must use those
ratios; this CAD revision does not flash firmware.

The production generator is `generator/ballgen7_screwfree.py`, SHA256
`36c7447e82ded57d1b687a2443c3efcb2f52b35b30a93049d877ab3a56b5a40b`.
Rebuild through the shared runner:

```sh
~/.local/bin/remote-work --project /home/cybersaemi/projects/RemoteControlledBall cad-gui CAD/_v7_screwfree.py
```

The command saves a private candidate and reports under `REMOTE_OUTPUT_DIR`.
It does not overwrite the canonical CAD. Exact source revisions, input hashes,
assembly contacts, all collision results and fresh GUI evidence accompany the
final candidate; rejected prototypes remain marked as history.
