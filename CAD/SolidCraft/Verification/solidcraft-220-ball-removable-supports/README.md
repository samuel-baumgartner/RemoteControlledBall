# Ø220 Ball removable-supports checkpoint

Open [Ø220-Ball.sc](internal/Ø220-Ball.sc) with SolidCraft 0.51.2 on pop-os. The saved change is a Ø5.06 mm head on the existing inboard HandL M3 anchor. It clears the fixed carrier by 0.010 mm at nominal dimensions. The stock head shared 0.017038 mm³ with the carrier. The full shank and the Y8.01 mm underhead datum are preserved. The modeled underhead annulus decreases from 14.497 to 13.040 mm². The anchor's separate shaft intersection with the frame, thread fit and clamp load remain open. [Native readback](receipts/native-anchor.json) · [Installed witnesses](receipts/installed-witnesses.json)

The assembly has **Operating**, **Service**, and **Service with tilted pack** rows. It retains 563 live bodies in the complete default assembly, one indexed or circulating Hand belt per side, the eight signed drives, the screwless shells, one 33 × 18 mm Mini560 board, both 80 mm pack leads and the installed R8 converter routes. The generic 6 mm switches retain the 0.39 mm stroke, 0.020 mm nominal guarded guide gap and 0.25 mm keeper gap. [Proof ledger](proof-ledger.json) · [Source map](source-map.json) · [Feature map](feature-map.json)

## HandL

The release trial holds the indexed 92T belt fixed and grants all four guarded frame crossings open. The journal halves are moved individually along ±X for 16 mm, with a guarded subdivision over the full travel. The upper half shares 33.697 mm³ with the belt at +X8 and 1.151 mm³ at −X2. The lower half shares 54.701 and 1.917 mm³ at those positions. The same poses obstruct the reverse. The local outboard shoe travels with the upper journal in a separate trial. The shoe leaves fixed-peer obstructions in both directions, and its isolated outboard region showed zero reaction at the ±0.03 mm test displacements. The lower shoe section captures the measured lower journal reaction land. The keyed attachment, full seat and bearing wall, complementary reactions and supported tool/extraction sequence remain open. [HandL exact travel and support witnesses](receipts/HandL-axial-release.json)

The next supported trial should carry the indexed belt and lower timing seat together on the existing bench datum. Capture the true lower reaction strip before lifting the fixed web, and keep the shoe connection outside the belt envelope. Use the exact obstructed stations to reject fixed-belt axial extraction before cutting frame material. Qualify the keyed axial and radial reactions and the complete inverse path before incorporating the split in the native assembly.

## Mini560

The scratch guide leaf separates the two original open-top cable channels together with a 0.10 mm split. It travels −Z6 mm with the two padded Ø3.7 mm jackets in their source poses. All checked neighboring pairs have a positive interval lower bound. Returning the leaf along the same pose set gives the inverse. A +Z trial hits both first jackets by 36.555 mm³ each at +Z3. The split leaves a 3.95 mm axial leaf dimension. A captive locator, installed retention and minimum wall around any new fitting still need design and load checks. [Guide path and obstruction witnesses](receipts/Mini560-short-park.json)

The receiver trial sits at +Y2.2 mm and +Z10 mm. It has two 1.2 mm pads, a 1.3 mm bridge and a lateral stop with 0.25 mm nominal clearance and positive reaction after +X0.30 mm. It clears the 32 checked H tool sweeps with a minimum reported interval bound of 0.100 mm. The fixture still needs a grounded attachment and a clear insertion approach. The current native G/H sequence retains its conditional electrical-separation gate. [Receiver and wire trials](receipts/Mini560-short-park.json) · [Conditional G](receipts/service-G.json) · [Stage H](receipts/service-H.json)

At the short park, a pair of R8 routes retaining all five jackets at the tray end was found at the installed 161.999 mm A and 161.832 mm B lengths. The same lengths with the released-guide family still produce lead A contact with the tray at the park and original first lift. With the guides retained at the first lift, the tested A route crosses the upstream B branch. The ±2 mm length trials are discrete options for a future cut-length choice. The motion from the installed stow shape to these stations and back remains open. A continuation is to keep the existing endpoints and first use the short supported park with all five distal jacket sections, reroute the first-lift flex around the exact upstream B obstruction and connect the stations with a single guarded R8 family at fixed cut lengths. The removable leaf is available if the short park path needs local clearance. Any new cut length needs its own signed WS and both-shell stow check.

## Installed witness audit

All 13 archived witness records are rebound by native feature and component ID, placed-recipe hash and saved control pose. The two signed switch contacts clear at the named poses under the inherited stroke law. The new inboard anchor head clears the carrier. The ten other positive intersections are in modeled shaft envelopes. They remain open. The receipts separate head and shaft material, section the mating bodies at the shaft axes, and report the underhead bearing plane. Frame material enters the small coaxial probe for BatteryMountScrew and CNCShield2MountScrew. The smooth proxies lack thread starts or flank geometry, so neither the plain-shank length nor the threaded occupancy can be accepted from those volumes. The pending moving and invariant pair census keeps its original status. [Witness ledger](receipts/installed-witnesses.json)

## Verification and hardware gates

Run on pop-os.

```sh
./run.sh --verify
./run.sh --replay
```

Replay rebuilds the single delivered archive byte-for-byte from the pinned dual-path model. It opens the complete default assembly, exercises both mixed signed control settings on the three saved rows through a native projection, restores the anchor and both G/H stages, and regenerates the new exact witnesses in private scratch. A contact with no qualified clearance, a kernel failure or a time limit cannot qualify a path.

PCB fit and polarity, real keyed connector release, the soldered exits and strain relief, printable fits, fastener interfaces, actuator alignment, bench fixtures, preload, deflection and load remain physical gates.
