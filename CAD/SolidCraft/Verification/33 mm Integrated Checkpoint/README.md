# Ø220 Ball integrated CAD checkpoint

The single native checkpoint is [Ø220-Ball.sc](internal/Ø220-Ball.sc), prepared on pop-os in SolidCraft 0.51.2. The default **Operating** row has one circulating Hand belt per side. **Service** selects the original indexed belts. **Service with tilted pack** selects the sealed −20° battery-wire geometry at the C→D transition for the same assembly. All three rows use the selected nominal **33 × 18 mm Mini560 Pro** envelope, original input datum, exact 33 mm pad route and four original converter screws. Both battery leads retain their 80 mm centerlines. The 29 mm source remains historical evidence. The actual PCB outline, key-hole and land dimensions, underside pin labels and polarity await measurement.

The eight signed controls remain ShellRoll, HandLInput, HandRInput, SideLInput, SideRInput, PitchLInput, PitchRInput and WS. Signed Hand samples include both mixed settings and ±1° input. The assembled and service rows retain the original screw inventory, the approximately 1.902 mm³ left frame relief, short anchor and Ø0.86 mm right jaw access. The full selected document opened in Operating and Service with 563 live bodies. It traversed the A–H and loaded-bay phase boundaries, reversed the eight intermediate snapshots exactly and returned to its default measurements. [Full traversal](receipts/whole-traversal-33-mm.json) · [Proof ledger](proof-ledger.json) · [Source map](source-map.json)

## Service sequence

Use the external supports at the source datums. The [A–H and bay receipts](receipts/) give native control names, cumulative positions and reverse readback. The A–F source sequence retains both shell doglegs, the 5 mm keyed XT60 pull, battery escort, the SideR −X8.2 mm pinion park and −X4 mm motor retraction followed by −Z55/−Y24/−Z65 mm, and the stocked Steck lift.

At **G**, park both original Mini560 mount screws as shown in the receipt. The native G lift, +Y2.2 mm dogleg and +Z80 mm terminal park require a real electrical release and independent support of both leads. Mini560ServiceSeparated is a CAD pose gate. The modeled plane denotes the two lead release locations and carries no connector or strain-relief hardware.

At **H**, show the parked WS fixture and both original fixture screws, bring the fork in at +Z5 mm, lower it onto the indexed pickup and insert the screws. Do this after G has cleared the tray. Seating it early reproduces 392.599 mm³ of overlap with the selected tray. [Positive control](receipts/selected-service-positive-controls.json) Back off the clamp +Y3.6 mm, park the driver +Y260 mm and escort the supported WS packet +Y110 mm. The right-bay sequence requires the keyed shoulder, stub, gear and CapR out before the bay moves. Index the stock platform +X8 mm, seat the stock handle with its two original screws through the supported dogleg, and carry the bay’s 108-member sealed set +X16/−Z100/−Y180 mm. Reverse the same ordered steps. With the stock +0.27 mm screw backoff applied, the cumulative position agrees with the swept-clearance proof’s +0.27 mm start. The [bay receipt](receipts/service-bay.json) records the native placements.

## Open gates

| Gate | Smallest reproduced blocker |
| --- | --- |
| HandL teardown | The lower journal at −Y2 mm shares 51.021 mm³ with the relieved frame and 32.609 mm³ with the indexed belt. Alternate axial and transverse split-journal probes also intersect. The shortened anchor meets the belt by 0.006583 mm³ at +Y0.5 mm while the thread still constrains its axis. [Journal probes](receipts/left-hand-occt.json) · [Anchor probes](receipts/left-anchor-escort.json) |
| Connected Mini560 at G | The full +Z80 mm park with the male fixed is short by 30.085 mm and 37.039 mm, even after granting unrestricted bends. The 20 mm keyed withdrawal and −Z6 mm housing continuation worsen that bound. Further keyed withdrawal and the tested raised parked housing still leave a chord shortfall, before R8, obstacles, wire support or actual electrical limits. [Connected repark](receipts/mini560-connected-repark.json) |
| WS switch function | The continuous strike law preserves ±90° and 0.39 mm travel. Exact endpoint sections and bounded intervening arcs clear each cradle-to-plunger stroke to nominal endpoint contact. The installed stock switch housings share 3.335669 mm³ each with their plungers at full travel. An unlanded Ø3.34 mm guide-pocket trial clears the model with about 0.020 mm gap while preserving the modeled keeper gap. The parent source check identifies the stock housing as a generic external envelope. Internal guide dimensions, actual switch identity, switch function and load remain open. [Native controls and positive witnesses](receipts/native-switch.json) · [Continuous bounds](receipts/ws-continuous-strike.json) · [Housing trial](receipts/ws-housing-pocket-trial.json) |
| Installed mixed motion and fixed overlaps | The previous V6 census leaves 4,012 moving envelope crossings and 1,014 invariant pairs without a successful exact result. Eleven fixed solid overlaps were reproduced, including one short-anchor shank with a ground-thread and underhead witness. The other ten retain open interface classification. [Exact fixed witnesses](receipts/native-fixed.json) · [Scope and rebind](proof-ledger.json) |

The checkpoint remains internal. Physical XT60 continuity loss and full contact disengagement at 5 mm, Steck and Mini560 downstream wiring, a current-rated two-lead release, strain relief, PCB and print fit, reaction forces, running loads and unqualified combined CAD motions remain open.

## Verify and replay on pop-os

    ./run.sh --verify
    ./run.sh --replay

Verification checks the delivery and pinned input manifests. Replay uses the selected saved native bytes, runs one complete assembly kernel at a time, and keeps the exact scope probes in private scratch. The ledger distinguishes direct fresh-byte tests from prior 33 mm results rebound by exact geometry, placed recipe and control parity. The installed peer audit’s staged replays matched. Its combined baseline rerun stopped during the invariant phase.
