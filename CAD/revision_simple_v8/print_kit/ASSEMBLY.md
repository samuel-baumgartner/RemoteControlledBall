# V8: larger connections and balanced lean

This revision has 33 printed assembly parts (31 STLs plus the two reused V2
shells), compared with 43 in the previous screw-free model. Four cap keys,
six cable flanges and both little arm C keys are eliminated. The fixed-sun
retainer has a broad finger loop. Keep the current V2 bearings, shell joint,
23.5 mm stock shafts and all drive ratios.

The two lower moving banks still contain 16 existing 10 Rp coins each. A
separate fixed balance pod carries 38 additional 10 Rp coins (114 g nominal)
at Z +45 mm. The entire pod slides on a broad T rail, with an exposed one-piece
index pawl. Its position balances the complete assembly, including the offset
main motor. It stays attached to the frame while the cradle swings.

## Printing and preparation

Print only the matching kit. The frame and cap leaves need accessible external
supports. The pod's T interface opens through both X ends; the large U-shaped
coin tray is open from above. Its cover-hook windows open directly to the
outside through approximately 1.5 mm of wall, with a 1.6 mm opening accepting
a 1.3 mm support pick. Remove supports before fitting any hardware or coins.
Print the pod X-up and the broad cover outside-roof-down. The cover's two
12.4 mm leaves grow from the roof; local supports are reachable from the
outside. Print the side extensions tip-down so their split starts on the bed;
use the kit orientation rather than the previous extension orientation.

## Assembly order

1. Keep both shells, caps, CNC/stepdown boards, switch keeper B, balance pod
   and fixed WS sun off. Remove every support and clear all exposed snap
   gaps before fitting hardware. Use PETG for the frame and flexing parts.
2. Fit each side pinion onto its stock motor shaft outside the frame and
   hold its axial station. Lower **motor and pinion together from +Z** through
   the top hatch so the waist enters its open frame fork. Fit each large motor
   lid; its two exposed leaf tips release inward about 1.3 mm for removal.
3. Fit the main pinion and motor module using its angled front/top approach.
   Fit the broad sliding thrust fork from +Y after both side motors/lids.
   Its exposed barb releases downward about 1.1 mm (about 1.35 mm at the free
   tip), then the key withdraws toward +Y. For service, remove obstructing
   boards and switch keeper A before this key and the main motor; the main
   motor/key must be out before opening the right motor lid.
4. Fit the internal side gears and extensions. Install each cap axially,
   gently lifting its two integral exposed leaves until their hooks enter
   the outward-open frame notches. There are no separate cap keys. Release
   the free leaf ends approximately 1.4 mm outward before removing a cap.
5. Slide the **empty WS cradle** onto its journal from +Y. Seat the fixed sun
   and fit its printed retainer with the broad finger loop **before fitting
   the WS motor**. Fit the WS motor and pinion together from below, aligning
   its waist with the cradle fork and its teeth with the sun. Fit the broad
   lower saddle last; both hooks must engage. Load 16 existing 10 Rp coins
   in each moving cup and fit both covers. At zero swing, release their three
   fingers about 0.8 mm, pull a cover 10 mm toward -Y, then lower it clear.
6. With CNC, keeper B and shells absent, hold the pod by its **two linked
   broad pads** and lower it from above onto its T rail. At the middle of each
   pad (world Z about 32 mm), move the front pad about **1.56 mm toward -Y**
   and the rear about **1.15 mm toward +Y**, then release after seating.
   These are the checked pad positions: the maximum free-leaf movements
   are 1.9 mm front and 1.4 mm rear, remaining forward of the PCB bridge.
   Each broad pad operates its pair of leaves together. Load the 38 fixed
   coins into the open tray from above.
7. Fit the broad pod cover. Its exposed side jaws flex outwards about 0.8 mm
   at their free bottom ends and catch the externally open tray shoulders.
   The cover retains coins vertically; lower end walls retain their axes.
8. Fit both original unpressed switches from +Y through their open entries.
   Slide each front keeper from +Y until its exposed leaf catches. Do not
   force extra button travel. For removal, first take out obstructing boards,
   reach the keeper paddle from the open central bay with a 1.3 mm tool,
   lift the paddle and withdraw the keeper and switch toward +Y. The keeper
   release parameter 0.6 corresponds to about 1.35 mm at its free paddle.
9. Fit electronics **ESP, stepdown, CNC**. The ESP uses its existing lip:
   for removal, first take out CNC and stepdown; rotate ESP +5 degrees about
   world X at pivot (-35, -56.4, -20.45) mm, lift +Z by 3 mm, then withdraw
   60 mm toward -Y. Reverse that path for insertion; its mount stays rigid.
   Slide stepdown from -X while releasing its negative-edge rail 1.2 mm
   outward in its sloping plane, diagonally toward -Y and -Z (1.2 mm total,
   approximately 0.849 mm along each axis). CNC must be absent. Retain the
   exposed CNC-stand corner relief, which allows that rail to flex.
   Fit CNC last from -X while releasing its positive-Y catch outward +Y by
   **1.05 mm**; release the catch once seated. Reverse those motions to remove.
10. Install the battery from below (+Z) while pressing the actual +X-wall
    tongue outward +X by 1.2 mm through its open lower mouth; release the
    catch after seating. The mated original XT60 pair slides from -Y into
    its stepped frame track. Fit the lower gate around its existing wire
    tail. To remove that gate, spread its bottom jaws 0.3 mm each, move it
    +X by 10 mm, then lower it 40 mm; install by reversing this path.
    **Remove the gate before unplugging either XT60 half.** For battery
    service, unplug first, release the same wall tongue outward +X by 1.2 mm,
    and withdraw the pack downward (-Z), allowing its full 100 mm path.
    Shells, external arms and thrust spacers must be absent for this service.
11. With shells still off, connect and route the actual cables. Wind slack
    in oval turns around the broad integral stadium winders. Their centres
    are open from above between the rounded end lips: lay the connected
    cable into this middle and wrap around the accessible sides. No cable
    end is threaded through a wall; there are no detachable winding clips.
    Finish winding and check free hand motion before closing the shells.
12. Fit bearings/adapters in the unchanged V2 seats and pass the extensions
    through their bearings. Close the original shell twist joint. Fit the
    OD10.5/ID8.2 x 6.3 mm thrust spacers and keyed arms. Pinch the two exposed
    extension free tips inward about **0.75 mm each** (about 0.6 mm at their
    shoulders), then pass the arm over its keyed head and release. The head
    expands behind the arm; pinch the same tips before removing it.

## Real balance calibration

The nominal CAD estimate is approximately **59.94° to either side**. The
calculation includes both saved V2 shell centres of mass and their sliced
masses (right 202.12 g, left 165.66 g), all declared parts and estimated
wiring. The CAD pod position is chosen from this complete BOM. Printed density, actual motor mass and cable routing change
that result. The pod therefore has an exposed 1 mm rack with **three latching positions**
for physical calibration. Unused teeth were removed, so it cannot latch at
the previously colliding +2/+3 mm positions. With the shells open and motion neutral, move the rear linked
pad about 0.5 mm toward +Y to release its index pawl, slide the retained pod to one of the **three approved indexes -1, 0, +1 mm**
relative to its saved nominal position (X = -28.702 mm), and release it.
Mark these three positions on the pod/frame before closing the shells.
Only this ±1 mm range was clear with the loaded pod, cover, 38 coins,
installed stock and resting cables, including 0.25 mm intermediate samples.
The integral end stops prevent escape; do not use them as the adjustment
range. Positions beyond +1 mm contacted the frame and are not approved. The front hooks
remain captured on the T rail during adjustment.

Compare the measured left and right maximum equilibrium lean at the same
WS end-stop positions. Move the pod toward the side with the smaller lean,
then repeat. Route and secure the actual cables before this calibration.
The pod is fixed ballast; its position does not follow the swing cradle.

For pod service, remove the CNC and obstructing board(s), then keeper B.
Remove the cover and coins first if a lighter pod is easier to handle.
Spread both broad pads and lift the pod from above. To service the switches,
remove the boards first; no surrounding part needs to be broken or unscrewed.

CAD checks establish geometry and bounded assembly/release paths. PETG fit,
clip force and fatigue, printed strength and powered robot behaviour still
need a physical prototype. The mass-based lean values are estimates, with
physical trim provided for the real build.
