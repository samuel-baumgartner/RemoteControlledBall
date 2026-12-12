# Simplified V7: screw-free assembly and balanced left/right lean

This revision removes the three loose cable straps and both external arm C clips.
It restores single-piece stadium cable winders and uses integral pinch heads on
the two keyed output shafts. The new fixed balance cassette and its broad cover
replace lateral bias from the main drive and the asymmetric printed V2 shell.
There are 31 assembled printed parts, including the two reused V2 shell halves;
the complete new kit has 29 bed-oriented STLs. Use the matching native CAD and
kit together. Files retained from older `print_v7` / `print_screwfree_v7` revisions
are obsolete; use the kit matching the published native model hash.

The 32 moving coins remain the user's 10 Rp coins: two lower banks of16, with no
upper moving coins. The **fixed trim cassette takes26 Swiss20 Rp coins** (104g;
21.05×1.65mm each). Do not confuse these with the moving10 Rp banks. Dimensions
and mass follow the [Swiss National Bank](https://www.snb.ch/en/the-snb/mandates-goals/cash/coins).

1. Print the supplied bed-oriented STLs. The cassette's **closed+Y floor faces
   down and its coin mouth faces up**. The cover's front disk faces down and its
   two broad fingers grow upward. Output extensions print tip-down, with their
   two head tips touching the bed and their1.6mm split open at the tip. Clear
   every support before fitting hardware. Frame winders and the T rail need
   exposed supports; the cassette channel is open through both X ends. Never
   leave support material inside the coin bore, track or exposed leaf gap.
2. Insert each **bare side motor from above** through its open hatch. Then
   slide its input pinion axially onto the stock shaft from the corresponding
   outer pole. Fit the side lids before the CNC board: their integral forks
   retain the pinion waists. Keep the main thrust key off until both side motors
   and lids are seated. All stock motor shafts remain23.5mm.
3. Fit the main pinion to its motor on the bench. Insert that module from its
   angled front/top route, toward the seat along world(0,+0.766,−0.643). Once
   seated, fit its broad printed thrust key from+Y toward−Y. For removal, release
   the key's exposed upper leaf and withdraw the key toward+Y first.
4. Bench-fit the WS motor and its pinion in the separate cradle from below,
   spreading the retaining hooks. Load16×10 Rp coins in each lower cup and fit
   both covers. Slide that loaded cradle into the frame from+Y, then snap the
   fixed sun onto its keyed stub. Fit each stock switch from+Y with its keeper
   off; then slide the keeper from+Y toward−Y with its exposed top leaf lifted.
5. Fit the ESP from above with its exposed side catch released outward+X0.9mm.
   With the CNC board still off, fit the stepdown from−X along its tilted groove
   rails, releasing the long negative-v rail outward1.2mm (world−Y/+Z at45°
   tilt). Fit the CNC board **last**, from−X while releasing its positive-Y catch
   outward1.4mm. For board service, remove CNC before stepdown.
6. Insert the battery upward from−Z through its bottom opening. Its existing
   +X wall tongue retains the pack; release that tongue outward+X1.2mm for
   withdrawal toward−Z. Fit the unchanged XT60 assembly upward from−Z with its
   lower gate off, then fit the gate. Remove the gate and unplug before battery
   removal. Leave shells and external arms off throughout these operations.
7. Fill the **large fixed cassette on the bench** with26×20 Rp coins through its
   full21.65mm mouth. Spread the two large cover fingers outward0.8mm and slide
   the cover from−Y toward+Y until both hooks engage the exterior grooves.
   The disk closes the mouth with approximately0.4mm axial coin clearance. Put
   weight shift at neutral. Hold the cassette index paddle toward−Y1.6mm and
   slide the complete loaded cassette from−X onto the frame T track toward+X.
   Release the paddle at the **middle of its three2mm-spaced stations**. Its
   tooth blocks both X directions; the T shoulders retain Y and Z. The cassette
   stays fixed to the chassis while the separate lower10 Rp banks swing. For
   service, remove both external arms and shell halves first. Hook the exposed
   paddle from the open−X side with a1.3mm pick, pull toward−Y1.6mm and withdraw
   the entire cassette toward−X; remove its cover on the bench.
8. **Before closing either shell**, wind connected cables around the restored
   single-piece stadium bobbins. Lower a loose wrap around the outside lip, then
   tighten below the lip. The main bobbin stays outside the CNC board's top
   shadow. No removable winding strap or cable-end threading is required.
9. Fit the selected V2 bearings and pole adapters, close the unchanged V2 seam
   and fit the thrust spacers. Slide each keyed external arm over its extension
   while pinching the **integral exposed head** inward about0.75mm at each free tip (0.6mm at the retaining shoulder).
   The released head passes the5.2mm throat, then returns to6mm to retain the
   arm. It also passes the8mm bearing bore. No loose C clip, screw, nut, tapping
   or shaft machining is required. To remove, pinch the head and pull axially.
   The unchanged arms may be reused if already printed; matching STLs are also
   supplied broad-outer-face-down to avoid unnecessary reinforcement supports.
10. Restart FreeCAD once after the add-on update and use
    `CAD/macros/v7_v8_motion.FCMacro`. Saved proxies, real coupled motion and
    component colors remain enabled. `Motion.swing` retains−90°…+90° travel;
    fixed trim is a separate adjustment.

The nominal balance model includes the actual saved COM of both V2 shell halves
with the existing slicer estimates: right internal-ring half202.12g and left
half165.66g. Their net lateral moment is approximately+0.828kg·mm. It also includes
all current printed/hardware parts, the fixed20 Rp coins, the moving10 Rp coins
and the existing wire estimates. The final native model predicts **−38.348607°/+38.350542°**, a0.001935°
absolute mismatch, including both shell halves. The build report records the
part-by-part model; the parent independently checked7201swing samples. These are static estimates;
printed infill, actual motor/board mass and wire placement need bench calibration.

For physical fine trim, start at the middle station. Move the fixed cassette
one station farther from the axle for more counterweight moment, or inward for
less. Replacing a few fixed20 Rp coins with10 Rp coins gives1g mass steps without
additional plastic parts. The smaller coins remain inside the closed cassette;
a little extra axial clearance is possible. Make those changes only with the
cassette removed and its broad cap open. Keep the two moving16-coin10 Rp banks
unchanged.

The lower fixed mass reduces the common maximum lean compared with the earlier
asymmetric design. It preserves the full mechanical swing range and the useful
lower moving ballast. This revision prioritizes the same reachable ball tilt on
both sides with an accessible, buildable trim mechanism. Printed snap force,
strength, fatigue, wire behavior, motor torque and powered running still require
a physical prototype.
