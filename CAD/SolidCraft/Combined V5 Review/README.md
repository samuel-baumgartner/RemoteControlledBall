# Ø220 Combined V5 wired and WS integration

The installed SolidCraft 0.51.2 archive contains the full WS clearance stack, retained XT60 dock and corrected native wiring. Its 546 live bodies reopen as closed, positive solids in bounded native scopes. The eight signed drive controls and V4 review appearance carry through. Stage E still stops at **−X6.4 mm** on the original SideR course. Both later service poses require an independently staged condition.

| Archive | Saved condition |
| --- | --- |
| [Installed review](Ø220-Combined-V5-REVIEW.sc) | V4 cutaway defaults with the complete WS geometry. Set `WS` to −90° or +90° in Parameters. |
| [Exterior escort](Ø220-Combined-V5-EXTERIOR.sc) | Shells parked, Shield 2 stowed, female tilted −20°, supported pack at −Z65 mm. Change `PackEscort` from 65 to 0 mm for the rigid return of the disconnected route. |
| [Conditional Stage H](Ø220-Combined-V5-STAGED-H.sc) | Independently staged E terminal, Steck and converter moved aside, WS indexed at 0°, clamp backed off 3.6 mm and packet withdrawn 110 mm. The bench fork stays assembled. |
| [Early integrated checkpoint](Ø220-Combined-V5-EARLY.sc) | The first standalone landed merge, saved before the assembly proof runs. |

## Geometry and operating evidence

- Frame **753** keeps the **329.599 mm³** battery exit relief. The WS stack cuts **77.366 mm³** at the motor rear corner, joins the guarded anchor boss and former pilot fill, then cuts the relocated blind pilot. The left screw uses the original stock, offset −Y0.71 mm and −Z1.26 mm at the coaxial seat. The saddle lip cuts, seat pad, head access and boss pocket are native features, as are the cradle cheek cuts. The right screw and captive offset nut retain their V4 geometry. [Stable operations](source-id-merge-map.json) · [Frame stack](receipts/frame-stack.json) · [Native battery interfaces](receipts/battery-native-interfaces.json)
- SolidCraft's full-frame Boolean rejected three pre-existing coincident-edge findings in the V4 operand. The full frame transfer therefore uses OCCT's exact ordered cut/join recipe and embeds the result at native feature **290**, component **288**. Native and OCCT agree on the frame volume change within **0.001 mm³**. The replay can apply the same portable recipe to the current full frame BREP as a downstream edit. [Native frame readback](receipts/frame-binding.json) · [Frame operation map](source-id-merge-map.json)
- Seven positive native witnesses reproduce on sealed V4, including **55.090 mm³** of motor/frame overlap at +33.75° and the cradle/plate overlaps at both endpoints. V5 clears every counterpart and restores the native neutral measurements. The ±90° WS intervals cover the named rigid peers, **504 padded harness pairs**, **99 retained-dock pairs**, exact cradle thrust contact and both actual shell halves through independent 360° shell roll. The 15T/51T certificate binds **3,840** cells to the same tooth operands and +3.4 relative planet law. All **3,840** cells replayed against the V5 export. [Native V4](receipts/operating-V4.json) · [Native V5](receipts/operating-V5.json) · [Continuous WS](receipts/continuous-WS.json) · [Gear binding](receipts/ws-certificate-binding.json) · [Native WS animation](WS-native-sweep.gif)
- The four sealed Pitch meshes **L1, L2, R1 and R2** retain their eight exact operand/phase chains in V4 and V5. All four reproduce the native mixed angle witnesses. Their certified all-phase tip envelopes clear the changed WS packet and new support material. Indexed Pitch service uses the supports and clock schedules of the individual mesh receipts. Arbitrary simultaneous movement of all eight drives remains open. [Pitch fingerprint and poses](receipts/pitch-binding.json) · [Changed WS and support peers](receipts/pitch-changed-peers.json)

## Service scope and remaining gates

| Stage | Verified scope and remaining conditions |
| --- | --- |
| A | Both original shell paths replay through the named stations with the V2 supports and original indexing. |
| B | Shield 2 lowers 42 mm and stows another 90 mm. Its stowed envelope clears the entire rigid pack payload stroke by at least 40.071 mm on a separating axis. Return the pack first. |
| C | Both 80 mm pack leads retain their tangents, padded flex envelope and all 24 corrected native bends across the wiring sets. Twenty changed-peer flex spans replay against V5. Confirm both poles have lost continuity and fully released at the physical 5 mm datum before tilting the female. |
| D | The disconnected pack, saddle, female, holder and native lead sections travel together through −Z65 mm and reverse. Remove both loosened support screws to the service tray before escort. The −Z25 mm model backoff alone leaves the screw bodies in the saddle path, where the exact witnesses are 9.144 and 5.026 mm³. |
| E | Last sampled clear X is −5.4 mm. At −X6.4 mm, the stator shares **201.771 mm³** with `AxialRightBayFrame`. The independently posed −X8/−Z3 mm state gives **45.340 mm³** of rotor overlap. The original support and keeper geometry are preserved for the separate Stage E work. |
| F | The stocked Steck assembly replays +Z55 mm and reverse from the separately staged E terminal. Support the assembly and handle its leads. |
| G | The board slides +Y60 mm under support. The tray path is +Z6 mm, +Y2.2 mm, then +Z74 mm. Native forward and reverse restore the staged measurements. The terminal guide needs release and wire handling. The padded guide contacts remain unresolved with the wire envelopes left in place. Two small screw/plate overlaps at final reseating are recorded in the native receipt. |
| H | The indexed clamp backs off +Y3.6 mm and the supported 15-body packet withdraws +Y110 mm and returns from the separately staged condition. The continuous corridor includes both parked shells, battery stock, retained wiring and frame contact sweeps. The separate +Z12/+Y48 bench fork controls remain available. At +Z6 with both screws still in place, each screw intersects the cradle by 13.124 mm³, so bench separation needs a verified screw-release sequence. |

[Shield stow](receipts/shield2-continuous-stow.json) · [Pack escort](receipts/D-affected-escort.json) · [Stage E witness](receipts/stage-e-native.json) · [Stage G](receipts/G-continuous.json) · [Stage H](receipts/H-continuous.json) · [Proof ledger](proof-ledger.json)

The reached service sequence ends before the Stage E stop. F through H and their reverse were replayed from independently posed prerequisites. Mechanical load, support stiffness, printing, measured fit and fatigue, physical electrical release, and the converter guide-to-pad path remain open.

## Replay and downstream stacking

```bash
./run.sh --verify
./run.sh --replay
./run.sh --replay rebuild
./run.sh --replay native
./run.sh --replay operating
./run.sh --replay service
./run.sh --replay gear
./run.sh --replay flex
./run.sh --replay animation
./run.sh --frame-stack CURRENT_753.brep NEXT_753.brep
```

The replay modes use private scratch on pop-os. `--verify` checks the delivery, the three V4 manifests, exact inputs and the pinned SolidCraft CLI. The main replay rebuilds the archives, checks native poses and closure, and reruns the continuous operating and staged service proofs. It reruns representative gear sectors and binds every remaining sector to the identical signed tooth operands. The gear and flex modes rerun all delivered sectors or changed-peer spans. The native animation uses SolidCraft's headless CPU rasterizer.

Start the SideR patch from this installed V5 archive and apply its own explicitly identified stable-ID edits. The [portable merge map](source-id-merge-map.json) lists the four changed bodies, the 542 unchanged installed bodies, donor and landed feature IDs, original embedded V4 operands and the ordered frame tools. The full exact landed frame is available as [frame 753 BREP](frame-753-wired-ws.brep) for any later operation that touches 753. Rebind F–H staging on any later E solution. [Input hashes](inputs.sha256) · [Delivery hashes](SHA256SUMS)
